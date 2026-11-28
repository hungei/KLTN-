import json, sys
sys.stdout.reconfigure(encoding='utf-8')

# Kiểm tra GPU
with open('Data/categories/gpu.json', encoding='utf-8') as f:
    items = json.load(f)

print("=== GPU IMAGES ===")
for item in items[:5]:
    print('Name:', item.get('name', '')[:60])
    imgs = item.get('images', [])
    print('Image count:', len(imgs))
    for img in imgs[:3]:
        print('  URL:', str(img)[:120])
    print()

# Kiểm tra phong vũ có image field khác không
print("\n=== GPU FULL KEYS ===")
print(list(items[0].keys()))

# Kiểm tra xem có phải trong json là link tốt không
print("\n=== SAMPLE GPU ITEM 0 full ===")
item = items[0]
print(json.dumps({
    'name': item.get('name'),
    'images': item.get('images'),
    'metadata': item.get('metadata'),
}, ensure_ascii=False, indent=2))
