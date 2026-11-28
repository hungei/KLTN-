import json
import sys
import os

sys.stdout.reconfigure(encoding='utf-8')

def main():
    json_path = 'd:/data/phongvu_knowledge_base.json'
    csv_path = 'd:/data/phongvu_knowledge_base.csv'

    print("Checking file sizes:")
    print(f"  JSON size: {os.path.getsize(json_path):,} bytes")
    print(f"  CSV size:  {os.path.getsize(csv_path):,} bytes")

    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    print(f"\nTotal products in Knowledge Base: {len(data)}")

    print("\n" + "="*70)
    print("SAMPLE KNOWLEDGE BASE NODES")
    print("="*70)

    sample_types = ['CPU', 'GPU', 'Mainboard', 'Laptop']
    found_types = set()

    for p in data:
        stype = p.get('normalized_specifications', {}).get('type')
        if stype in sample_types and stype not in found_types:
            found_types.add(stype)
            print(f"\n>>> PRODUCT SKU: {p.get('sku')} | CATEGORY TYPE: {stype}")
            print(f"Name: {p.get('name')}")
            print("Knowledge Base Object:")
            print(json.dumps(p.get('knowledge_base'), ensure_ascii=False, indent=2))
            print("-" * 50)

if __name__ == '__main__':
    main()
