"""Đọc chi tiết mẫu 1 sản phẩm từ từng category để hiểu cấu trúc đầy đủ"""
import json, sys, os
sys.stdout.reconfigure(encoding='utf-8')

BASE = os.path.join(os.path.dirname(__file__))

# Đọc 1 laptop mẫu chi tiết
print("=" * 70)
print("LAPTOP SAMPLE (1st item)")
with open(os.path.join(BASE, 'categories', 'laptop.json'), encoding='utf-8') as f:
    laptops = json.load(f)
item = laptops[3]  # lấy item thứ 4 (không phải hết hàng)
print(json.dumps({
    'name': item.get('name'),
    'clean_name': item.get('clean_name'),
    'price': item.get('price'),
    'original_price': item.get('original_price'),
    'brand': item.get('brand'),
    'sku': item.get('sku'),
    'stock_status': item.get('stock_status'),
    'category': item.get('category'),
    'warranty': item.get('warranty'),
    'rating': item.get('rating'),
    'review_count': item.get('review_count'),
    'images_count': len(item.get('images', [])),
    'images': item.get('images', [])[:3],
    'normalized_specifications': item.get('normalized_specifications'),
}, ensure_ascii=False, indent=2))

# Đọc 1 CPU từ spec data
print("\n" + "=" * 70)
print("CPU NORMALIZED SPEC SAMPLE (1st item)")
with open(os.path.join(BASE, 'spec_data', 'normalized_output', 'normalized_cpu.json'), encoding='utf-8') as f:
    cpus = json.load(f)
print(json.dumps(cpus[0], ensure_ascii=False, indent=2))

# Đọc 1 GPU
print("\n" + "=" * 70)
print("GPU NORMALIZED SPEC SAMPLE (1st item)")
with open(os.path.join(BASE, 'spec_data', 'normalized_output', 'normalized_gpu.json'), encoding='utf-8') as f:
    gpus = json.load(f)
print(json.dumps(gpus[0], ensure_ascii=False, indent=2))

# Đọc 1 CPU từ categories
print("\n" + "=" * 70)
print("CPU CATEGORY SAMPLE (1st item)")
with open(os.path.join(BASE, 'categories', 'cpu.json'), encoding='utf-8') as f:
    cat_cpus = json.load(f)
item = cat_cpus[0]
print(json.dumps({
    'name': item.get('name'),
    'sku': item.get('sku'),
    'price': item.get('price'),
    'brand': item.get('brand'),
    'stock_status': item.get('stock_status'),
    'normalized_specifications': item.get('normalized_specifications'),
    'images': item.get('images', [])[:2],
}, ensure_ascii=False, indent=2))
