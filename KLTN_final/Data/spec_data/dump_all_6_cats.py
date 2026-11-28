import json
import sys

sys.stdout.reconfigure(encoding='utf-8')

categories = [
    ('GPU', 'normalized_gpu.json'),
    ('MAINBOARD', 'normalized_mainboard.json'),
    ('RAM', 'normalized_ram.json'),
    ('PSU', 'normalized_psu.json'),
    ('COOLER', 'normalized_cpu_cooler.json'),
    ('CPU', 'normalized_cpu.json')
]

for cat, fname in categories:
    with open(f'normalized_output/{fname}', 'r', encoding='utf-8') as f:
        items = json.load(f)
    print(f"\n{'='*30} {cat} ({len(items)} items) {'='*30}")
    for i, it in enumerate(items):
        sku = it.get('sku')
        name = it.get('ten_san_pham')
        print(f"[{i+1:02d}] SKU: {sku} | {name}")
        for k, v in it.items():
            if k not in ['sku', 'ten_san_pham']:
                print(f"    {k}: {repr(v)}")
