import json
import sys
import os
import pandas as pd

sys.stdout.reconfigure(encoding='utf-8')

def main():
    json_path = 'd:/data/phongvu_products_normalized.json'
    out_dir = 'd:/data/categories'
    os.makedirs(out_dir, exist_ok=True)

    print(f"Reading {json_path} ...")
    with open(json_path, 'r', encoding='utf-8') as f:
        products = json.load(f)

    cat_groups = {}
    for p in products:
        norm_type = p.get('normalized_specifications', {}).get('type', 'other').lower()
        if norm_type not in cat_groups:
            cat_groups[norm_type] = []
        cat_groups[norm_type].append(p)

    print(f"Found {len(cat_groups)} product category types. Writing separate files...")

    summary_records = []

    for cat_name, items in cat_groups.items():
        # Clean category filename
        safe_name = cat_name.replace(' ', '_').replace('/', '_')
        json_file = os.path.join(out_dir, f"{safe_name}.json")
        csv_file = os.path.join(out_dir, f"{safe_name}.csv")

        # Write category JSON
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(items, f, ensure_ascii=False, indent=2)

        # Determine all normalized spec keys for this category
        norm_keys = set()
        for item in items:
            details = item.get('normalized_specifications', {}).get('details', {})
            if isinstance(details, dict):
                norm_keys.update(details.keys())
        norm_keys_sorted = sorted(list(norm_keys))

        # Prepare CSV rows
        csv_rows = []
        for item in items:
            row = dict(item)
            # Flatten normalized spec details directly into columns
            details = item.get('normalized_specifications', {}).get('details', {})
            if not isinstance(details, dict): details = {}
            for k in norm_keys_sorted:
                row[f'spec_{k}'] = details.get(k, '')

            row['specifications'] = json.dumps(row.get('specifications', {}), ensure_ascii=False)
            row['normalized_specifications'] = json.dumps(row.get('normalized_specifications', {}), ensure_ascii=False)
            if isinstance(row.get('images'), list):
                row['images'] = json.dumps(row.get('images'), ensure_ascii=False)
            if isinstance(row.get('variants'), list):
                row['variants'] = json.dumps(row.get('variants'), ensure_ascii=False)
            if isinstance(row.get('promotions'), list):
                row['promotions'] = json.dumps(row.get('promotions'), ensure_ascii=False)
            if isinstance(row.get('metadata'), dict):
                row['metadata'] = json.dumps(row.get('metadata'), ensure_ascii=False)
            csv_rows.append(row)

        df_cat = pd.DataFrame(csv_rows)
        df_cat.to_csv(csv_file, index=False, encoding='utf-8-sig')

        json_sz = os.path.getsize(json_file)
        csv_sz = os.path.getsize(csv_file)
        print(f"  - [{cat_name.upper()}]: {len(items)} products -> {safe_name}.json ({json_sz:,} B), {safe_name}.csv ({csv_sz:,} B, {len(df_cat.columns)} cols)")
        summary_records.append({
            'Category': cat_name.upper(),
            'Product Count': len(items),
            'JSON File': f"categories/{safe_name}.json",
            'CSV File': f"categories/{safe_name}.csv"
        })

    print("\nAll category files created successfully in D:\\data\\categories\\!")

if __name__ == '__main__':
    main()
