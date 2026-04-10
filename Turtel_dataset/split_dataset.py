"""
龟类数据集时间序列划分脚本

功能：
1. 按时间跨度筛选个体（≥3年、≥5年、≥7年）
2. 按70%/30%时间比例划分训练集和测试集
3. 输出COCO格式的JSON文件
"""

import json
import os
from datetime import datetime, timedelta
from collections import defaultdict
from copy import deepcopy


def parse_date(date_str):
    """解析日期字符串，返回datetime对象或None"""
    if not date_str or date_str == 'XX:XX:XXXX':
        return None
    try:
        return datetime.strptime(date_str, '%Y:%m:%d %H:%M:%S')
    except ValueError:
        try:
            return datetime.strptime(date_str, '%Y:%m:%d')
        except ValueError:
            return None


def load_annotations(filepath):
    """加载COCO格式的annotations文件"""
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)


def group_images_by_individual(images):
    """按个体ID分组图片"""
    individuals = defaultdict(list)
    for img in images:
        # 从path中提取个体ID: images/t001/xxx.JPG -> t001
        individual_id = img['path'].split('/')[1]
        individuals[individual_id].append(img)
    return individuals


def calculate_time_span(dates):
    """计算时间跨度（年）"""
    if len(dates) < 2:
        return 0
    min_date = min(dates)
    max_date = max(dates)
    span_days = (max_date - min_date).days
    return span_days / 365.25


def filter_individuals_by_span(individuals, min_years):
    """筛选时间跨度 >= min_years 的个体"""
    filtered = {}
    for ind_id, images in individuals.items():
        # 解析所有有效日期
        dates = []
        for img in images:
            date = parse_date(img.get('date', ''))
            if date:
                dates.append(date)
        
        if len(dates) < 2:
            continue
            
        span_years = calculate_time_span(dates)
        if span_years >= min_years:
            filtered[ind_id] = {
                'images': images,
                'dates': dates,
                'span_years': span_years,
                'min_date': min(dates),
                'max_date': max(dates)
            }
    
    return filtered


def split_by_time(individual_data, train_ratio=0.7):
    """
    按时间比例划分训练集和测试集
    
    返回:
        train_images: 训练集图片列表
        test_images: 测试集图片列表
        split_date: 划分时间点
    """
    dates = individual_data['dates']
    min_date = individual_data['min_date']
    max_date = individual_data['max_date']
    
    # 计算划分点
    span = max_date - min_date
    split_date = min_date + span * train_ratio
    
    train_images = []
    test_images = []
    
    for img in individual_data['images']:
        date = parse_date(img.get('date', ''))
        if date:
            if date <= split_date:
                train_images.append(img)
            else:
                test_images.append(img)
        else:
            # 无效日期的图片放入训练集
            train_images.append(img)
    
    # 如果某一边没有图片，调整划分点
    if not train_images:
        train_images = individual_data['images'][:1]
        test_images = individual_data['images'][1:]
    elif not test_images:
        test_images = individual_data['images'][-1:]
        train_images = individual_data['images'][:-1]
    
    return train_images, test_images, split_date


def split_by_count_with_time_order(individual_data, train_ratio=0.7):
    """
    按图片数量7:3划分，但保持时间顺序（旧图片在前=训练集，新图片在后=测试集）
    
    返回:
        train_images: 训练集图片列表（前70%的旧图片）
        test_images: 测试集图片列表（后30%的新图片）
        split_date: 划分时间点（训练集最后一张图片的日期）
    """
    # 按日期排序图片（从旧到新）
    images_with_dates = []
    for img in individual_data['images']:
        date = parse_date(img.get('date', ''))
        if date:
            images_with_dates.append((img, date))
        else:
            # 无效日期的图片放在最前面（视为最早）
            images_with_dates.append((img, individual_data['min_date']))
    
    # 按日期排序
    images_with_dates.sort(key=lambda x: x[1])
    
    sorted_images = [img for img, date in images_with_dates]
    total_count = len(sorted_images)
    
    # 计算划分点（前70%）
    split_idx = int(total_count * train_ratio)
    
    # 确保至少有1张图片在训练集和测试集
    if split_idx == 0:
        split_idx = 1
    elif split_idx >= total_count:
        split_idx = total_count - 1
    
    train_images = sorted_images[:split_idx]
    test_images = sorted_images[split_idx:]
    
    # 划分点为训练集最后一张图片的日期
    split_date = parse_date(train_images[-1].get('date', ''))
    if not split_date:
        split_date = individual_data['min_date']
    
    return train_images, test_images, split_date


def create_split_annotations(original_data, train_images, test_images):
    """创建划分后的COCO格式数据"""
    # 收集有效的image IDs
    train_image_ids = {img['id'] for img in train_images}
    test_image_ids = {img['id'] for img in test_images}
    
    # 划分images
    train_data = {
        'info': original_data['info'],
        'categories': original_data['categories'],
        'images': train_images,
        'annotations': []
    }
    
    test_data = {
        'info': original_data['info'],
        'categories': original_data['categories'],
        'images': test_images,
        'annotations': []
    }
    
    # 如果有annotations字段，也需要划分
    if 'annotations' in original_data:
        for ann in original_data['annotations']:
            if ann['image_id'] in train_image_ids:
                train_data['annotations'].append(ann)
            elif ann['image_id'] in test_image_ids:
                test_data['annotations'].append(ann)
    
    return train_data, test_data


def save_annotations(data, filepath):
    """保存annotations到JSON文件"""
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def main():
    # 配置
    input_file = r'E:\fuchuang\turtlehead-dataset\archive\annotations.json'
    output_base = r'E:\fuchuang\turtlehead-dataset\archive\dataset_splits'
    
    # 加载原始数据
    print("加载原始annotations...")
    original_data = load_annotations(input_file)
    print(f"  总图片数: {len(original_data['images'])}")
    
    # 按个体分组
    print("\n按个体分组图片...")
    individuals = group_images_by_individual(original_data['images'])
    print(f"  个体总数: {len(individuals)}")
    
    # 定义数据集配置
    datasets_config = [
        {'name': 'dataset_A_ge3years', 'min_years': 3, 'label': '≥3年', 'split_method': 'time'},
        {'name': 'dataset_B_ge5years', 'min_years': 5, 'label': '≥5年', 'split_method': 'time'},
        {'name': 'dataset_C_ge7years', 'min_years': 7, 'label': '≥7年', 'split_method': 'time'},
        # 新版本：按数量7:3划分，保持时间顺序
        {'name': 'dataset_D_ge3years_count', 'min_years': 3, 'label': '≥3年(数量7:3)', 'split_method': 'count'},
        {'name': 'dataset_E_ge5years_count', 'min_years': 5, 'label': '≥5年(数量7:3)', 'split_method': 'count'},
        {'name': 'dataset_F_ge7years_count', 'min_years': 7, 'label': '≥7年(数量7:3)', 'split_method': 'count'},
    ]
    
    statistics = {}
    
    for config in datasets_config:
        print(f"\n{'='*60}")
        print(f"处理数据集: {config['name']} ({config['label']})")
        print(f"{'='*60}")
        
        # 筛选个体
        filtered = filter_individuals_by_span(individuals, config['min_years'])
        print(f"  筛选后个体数: {len(filtered)}")
        
        if not filtered:
            print(f"  警告: 没有符合条件的个体，跳过")
            continue
        
        # 划分每个个体
        all_train_images = []
        all_test_images = []
        individual_stats = []
        
        for ind_id, data in sorted(filtered.items()):
            # 根据配置选择划分方法
            if config['split_method'] == 'count':
                train_imgs, test_imgs, split_date = split_by_count_with_time_order(data, 0.7)
            else:
                train_imgs, test_imgs, split_date = split_by_time(data, 0.7)
            
            all_train_images.extend(train_imgs)
            all_test_images.extend(test_imgs)
            
            individual_stats.append({
                'individual_id': ind_id,
                'total_images': len(data['images']),
                'train_images': len(train_imgs),
                'test_images': len(test_imgs),
                'span_years': round(data['span_years'], 2),
                'min_date': data['min_date'].strftime('%Y-%m-%d'),
                'max_date': data['max_date'].strftime('%Y-%m-%d'),
                'split_date': split_date.strftime('%Y-%m-%d') if split_date else 'N/A'
            })
        
        # 创建COCO格式数据
        print(f"\n  创建划分数据...")
        train_data, test_data = create_split_annotations(original_data, all_train_images, all_test_images)
        
        # 保存文件
        output_dir = os.path.join(output_base, config['name'])
        train_file = os.path.join(output_dir, 'train.json')
        test_file = os.path.join(output_dir, 'test.json')
        
        print(f"  保存训练集: {train_file}")
        save_annotations(train_data, train_file)
        print(f"  保存测试集: {test_file}")
        save_annotations(test_data, test_file)
        
        # 统计信息
        stats = {
            'config': config,
            'individual_count': len(filtered),
            'total_train_images': len(all_train_images),
            'total_test_images': len(all_test_images),
            'individual_details': individual_stats
        }
        statistics[config['name']] = stats
        
        print(f"\n  统计:")
        print(f"    个体数: {len(filtered)}")
        print(f"    训练集图片数: {len(all_train_images)}")
        print(f"    测试集图片数: {len(all_test_images)}")
        
        # 验证每个个体都在训练集和测试集中
        train_individuals = set(img['path'].split('/')[1] for img in all_train_images)
        test_individuals = set(img['path'].split('/')[1] for img in all_test_images)
        all_individuals = set(filtered.keys())
        
        missing_in_train = all_individuals - train_individuals
        missing_in_test = all_individuals - test_individuals
        
        if missing_in_train:
            print(f"    警告: 训练集缺少个体: {missing_in_train}")
        if missing_in_test:
            print(f"    警告: 测试集缺少个体: {missing_in_test}")
        if not missing_in_train and not missing_in_test:
            print(f"    ✓ 所有个体都在训练集和测试集中")
    
    # 保存总体统计
    stats_file = os.path.join(output_base, 'split_statistics.json')
    with open(stats_file, 'w', encoding='utf-8') as f:
        json.dump(statistics, f, ensure_ascii=False, indent=2)
    
    print(f"\n{'='*60}")
    print("完成!")
    print(f"总体统计已保存到: {stats_file}")
    print(f"{'='*60}")


if __name__ == '__main__':
    main()
