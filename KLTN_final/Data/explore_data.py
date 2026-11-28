"""Script khám phá cấu trúc dữ liệu trong categories và spec_data"""
import json, sys, os
sys.stdout.reconfigure(encoding='utf-8')

BASE = os.path.dirname(__file__)

# Đọc các file categories
categories = ['laptop', 'cpu', 'gpu', 'ram', 'mainboard', 'storage', 'psu', 'case', 'cooler', 'desktop_pc', 'monitor', 'keyboard', 'mouse', 'audio', 'networking', 'software']
print("=" * 60)
print("CATEGORIES DATA SUMMARY")
print("=" * 60)
for cat in categories:
    path = os.path.join(BASE, 'categories', f'{cat}.json')
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
        print(f"\n[{cat.upper()}] - {len(data)} sản phẩm")
        if data:
            item = data[0]
            print(f"  Keys: {list(item.keys())}")
            print(f"  name: {item.get('name', item.get('clean_name', '?'))[:80]}")
            print(f"  price: {item.get('price')}")
            print(f"  brand: {item.get('brand')}")
            print(f"  stock: {item.get('stock_status')}")
            spec_keys = list(item.get('normalized_specifications', {}).keys())[:8]
            print(f"  normalized_spec keys: {spec_keys}")

print("\n" + "=" * 60)
print("SPEC_DATA / NORMALIZED_OUTPUT SUMMARY")
print("=" * 60)
spec_dir = os.path.join(BASE, 'spec_data', 'normalized_output')
spec_files = ['normalized_cpu.json', 'normalized_gpu.json', 'normalized_ram.json', 'normalized_mainboard.json', 'normalized_psu.json', 'normalized_storage.json', 'normalized_case.json', 'normalized_cpu_cooler.json']
for fname in spec_files:
    path = os.path.join(spec_dir, fname)
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
        print(f"\n[{fname}] - {len(data)} items")
        if data:
            item = data[0]
            print(f"  Keys: {list(item.keys())[:12]}")
            print(f"  Sample name: {str(item.get('product_name', item.get('name', '?')))[:80]}")
