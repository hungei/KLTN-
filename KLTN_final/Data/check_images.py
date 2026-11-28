"""Kiểm tra tình trạng image URLs trong categories data"""
import json, sys, os, re
sys.stdout.reconfigure(encoding='utf-8')

BASE = os.path.dirname(__file__)
cats = ['laptop', 'cpu', 'gpu', 'mainboard', 'storage', 'monitor', 'case', 'cooler']

for cat in cats:
    path = os.path.join(BASE, 'categories', f'{cat}.json')
    with open(path, encoding='utf-8') as f:
        items = json.load(f)
    
    has_img = 0
    no_img = 0
    placeholder = 0
    sample_urls = []
    
    for item in items:
        imgs = item.get('images') or []
        if not imgs:
            no_img += 1
        elif any('placeholder' in str(u).lower() for u in imgs):
            placeholder += 1
            if not any('placeholder' in u.lower() for u in sample_urls[:3]):
                sample_urls.append(imgs[0])
        else:
            has_img += 1
            if len(sample_urls) < 3:
                sample_urls.append(imgs[0])
    
    print(f"\n[{cat.upper()}] {len(items)} sản phẩm:")
    print(f"  Có ảnh thật:     {has_img}")
    print(f"  Ảnh placeholder: {placeholder}")
    print(f"  Không có ảnh:    {no_img}")
    if sample_urls:
        print(f"  Mẫu URL ảnh:")
        for u in sample_urls[:3]:
            print(f"    - {u[:120]}")
