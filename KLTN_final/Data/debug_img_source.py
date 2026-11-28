import json, sys, re
sys.stdout.reconfigure(encoding='utf-8')

# Kiểm tra URL gốc Phong Vu cua GPU
with open('Data/categories/gpu.json', encoding='utf-8') as f:
    items = json.load(f)

print("=== GPU source URLs ===")
for item in items[:5]:
    print('  name:', item.get('clean_name', '')[:60])
    print('  url:', item.get('url'))
    print()

# Kiểm tra laptop có ảnh thật để biết định dạng URL ảnh Phong Vu
with open('Data/categories/laptop.json', encoding='utf-8') as f:
    laptops = json.load(f)

print("=== LAPTOPS WITH REAL IMAGES (first 5 with non-placeholder) ===")
count = 0
for item in laptops:
    imgs = item.get('images', [])
    real_imgs = [u for u in imgs if u and 'placeholder' not in u.lower() and 'via_placeholder' not in u.lower()]
    if real_imgs:
        print('  name:', item.get('clean_name', '')[:60])
        print('  source_url:', item.get('url'))
        print('  images[0]:', real_imgs[0][:120])
        print()
        count += 1
        if count >= 5:
            break

# Xem file phongvu_products_normalized.json có ảnh không
print("=== PHONGVU NORMALIZED - GPU IMAGES ===")
with open('Data/phongvu_products_normalized.json', encoding='utf-8') as f:
    norm = json.load(f)

gpu_norm = [p for p in norm if 'gpu' in str(p.get('category', '')).lower() or 'card' in str(p.get('name', '')).lower()]
print(f'GPU products in normalized: {len(gpu_norm)}')
for p in gpu_norm[:3]:
    print('  name:', str(p.get('name', ''))[:60])
    imgs = p.get('images', p.get('image_url', p.get('image', [])))
    print('  images:', imgs if isinstance(imgs, list) else [imgs])
    print()
