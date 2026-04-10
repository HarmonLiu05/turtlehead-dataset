import json
from collections import defaultdict
from datetime import datetime

# 读取annotations.json
with open(r'E:\fuchuang\turtlehead-dataset\archive\annotations.json', encoding='utf-8') as f:
    data = json.load(f)

# 统计个体信息
individuals = defaultdict(list)

for img in data['images']:
    individual_id = img['path'].split('/')[1]
    date_str = img['date'].split()[0] if img['date'] else None
    if date_str and date_str != 'XX:XX:XXXX':
        # 解析日期格式 YYYY:MM:DD
        try:
            date = datetime.strptime(date_str, '%Y:%m:%d')
            individuals[individual_id].append(date)
        except:
            pass

print("=== 个体时间跨度统计 ===\n")

spans = []
for ind_id in sorted(individuals.keys()):
    dates = individuals[ind_id]
    if len(dates) > 0:
        min_date = min(dates)
        max_date = max(dates)
        span_days = (max_date - min_date).days
        span_years = span_days / 365.25
        img_count = len(dates)
        spans.append({
            'id': ind_id,
            'img_count': img_count,
            'span_years': span_years,
            'span_days': span_days,
            'min_date': min_date.strftime('%Y-%m-%d'),
            'max_date': max_date.strftime('%Y-%m-%d')
        })

# 按时间跨度排序
spans.sort(key=lambda x: x['span_years'], reverse=True)

print(f"有有效日期的个体总数: {len(spans)}")
print(f"\n时间跨度 >= 3年的个体:")
spans_3plus = [s for s in spans if s['span_years'] >= 3]
print(f"  数量: {len(spans_3plus)}")

print(f"\n时间跨度 >= 5年的个体:")
spans_5plus = [s for s in spans if s['span_years'] >= 5]
print(f"  数量: {len(spans_5plus)}")

print(f"\n时间跨度 >= 7年的个体:")
spans_7plus = [s for s in spans if s['span_years'] >= 7]
print(f"  数量: {len(spans_7plus)}")

print(f"\n=== 时间跨度最长的前20个个体 ===")
for i, s in enumerate(spans[:20], 1):
    print(f"  {i}. {s['id']}: {s['img_count']}张图片, 跨度 {s['span_years']:.2f}年 ({s['min_date']} ~ {s['max_date']})")

# 统计时间跨度分布
print(f"\n=== 时间跨度分布 ===")
ranges = [
    (0, 1, '< 1年'),
    (1, 2, '1-2年'),
    (2, 3, '2-3年'),
    (3, 4, '3-4年'),
    (4, 5, '4-5年'),
    (5, 6, '5-6年'),
    (6, 7, '6-7年'),
    (7, 8, '7-8年'),
    (8, 9, '8-9年'),
    (9, 10, '9-10年'),
    (10, 100, '>= 10年')
]

for min_y, max_y, label in ranges:
    count = len([s for s in spans if min_y <= s['span_years'] < max_y])
    if count > 0:
        print(f"  {label}: {count}个个体")
