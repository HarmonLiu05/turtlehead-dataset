import json
from collections import defaultdict

# 读取annotations.json
with open(r'E:\fuchuang\turtlehead-dataset\archive\annotations.json', encoding='utf-8') as f:
    data = json.load(f)

# 统计个体信息
individuals = defaultdict(list)

for img in data['images']:
    # 提取个体ID (从path中如 images/t281/xxx.JPG -> t281)
    individual_id = img['path'].split('/')[1]
    # 提取日期
    date = img['date'].split()[0] if img['date'] else 'Unknown'
    individuals[individual_id].append(date)

print(f"总图片数: {len(data['images'])}")
print(f"个体数量: {len(individuals)}")
print(f"\n个体列表及其时间跨度:")

all_dates = []
for ind_id in sorted(individuals.keys()):
    dates = [d for d in individuals[ind_id] if d != 'XX:XX:XXXX' and d != 'Unknown']
    if dates:
        min_date = min(dates)
        max_date = max(dates)
        img_count = len(individuals[ind_id])
        print(f"  {ind_id}: {img_count}张图片, 时间跨度 {min_date} ~ {max_date}")
        all_dates.extend(dates)
    else:
        print(f"  {ind_id}: {len(individuals[ind_id])}张图片, 无有效日期")

if all_dates:
    print(f"\n总体时间跨度: {min(all_dates)} ~ {max(all_dates)}")
    
    # 按年份统计
    year_counts = defaultdict(int)
    for date in all_dates:
        year = date.split(':')[2]  # 格式: DD:MM:YYYY
        year_counts[year] += 1
    
    print(f"\n按年份统计图片数量:")
    for year in sorted(year_counts.keys()):
        print(f"  {year}年: {year_counts[year]}张图片")
