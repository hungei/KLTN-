import json
import sys
import os

sys.stdout.reconfigure(encoding='utf-8')

def main():
    json_path = 'd:/data/phongvu_products_normalized.json'
    csv_path = 'd:/data/phongvu_products_normalized.csv'

    print("Checking file sizes:")
    print(f"  JSON size: {os.path.getsize(json_path):,} bytes")
    print(f"  CSV size:  {os.path.getsize(csv_path):,} bytes")

    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    print(f"\nTotal products in normalized JSON: {len(data)}")

    type_counts = {}
    missing_norm = 0

    for p in data:
        norm = p.get('normalized_specifications')
        if not norm or not isinstance(norm, dict) or not norm.get('details'):
            missing_norm += 1
            continue
        stype = norm.get('type', 'Unknown')
        type_counts[stype] = type_counts.get(stype, 0) + 1

    print(f"Products missing normalized specs: {missing_norm}")
    print("\nNormalized Specifications Type Breakdown:")
    for stype, cnt in sorted(type_counts.items(), key=lambda x: x[1], reverse=True):
        print(f"  - {stype}: {cnt}")

    print("\n" + "="*70)
    print("SAMPLE NORMALIZED SPECIFICATIONS FOR EACH PRODUCT TYPE")
    print("="*70)

    seen_types = set()
    for p in data:
        stype = p.get('normalized_specifications', {}).get('type')
        if stype not in seen_types:
            seen_types.add(stype)
            print(f"\n>>> TYPE: {stype}")
            print(f"Name: {p.get('name')}")
            print("Normalized Specifications:")
            print(json.dumps(p.get('normalized_specifications'), ensure_ascii=False, indent=2))
            print("-" * 50)

if __name__ == '__main__':
    main()
