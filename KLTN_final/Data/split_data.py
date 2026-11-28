import json
import pandas as pd
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

data_dir = 'd:/data'
json_path = os.path.join(data_dir, 'phongvu_enriched_processed.json')
csv_path = os.path.join(data_dir, 'phongvu_enriched_processed.csv')

# 1. Process JSON file
print("Processing JSON file...")
with open(json_path, 'r', encoding='utf-8') as f:
    json_data = json.load(f)

products_json = []
content_json = []

is_product_flags = []

for item in json_data:
    url = item.get('url', '')
    # Check if item is product vs content based on Phong Vu product URL pattern (--s<SKU>)
    is_prod = '--s' in url
    is_product_flags.append(is_prod)
    
    if is_prod:
        products_json.append(item)
    else:
        content_json.append(item)

products_json_path = os.path.join(data_dir, 'phongvu_products.json')
content_json_path = os.path.join(data_dir, 'phongvu_content.json')

with open(products_json_path, 'w', encoding='utf-8') as f:
    json.dump(products_json, f, ensure_ascii=False, indent=2)

with open(content_json_path, 'w', encoding='utf-8') as f:
    json.dump(content_json, f, ensure_ascii=False, indent=2)

print(f"[OK] JSON split: {len(products_json)} products -> {products_json_path}")
print(f"[OK] JSON split: {len(content_json)} content -> {content_json_path}")

# 2. Process CSV file
print("\nProcessing CSV file...")
# Read CSV preserving original string formatting
df = pd.read_csv(csv_path, dtype=str)

# Apply the same exact product filter array matching JSON 1-to-1
df_products = df[is_product_flags]
df_content = df[[not flag for flag in is_product_flags]]

products_csv_path = os.path.join(data_dir, 'phongvu_products.csv')
content_csv_path = os.path.join(data_dir, 'phongvu_content.csv')

# Use utf-8-sig for proper display in Excel / CSV viewers
df_products.to_csv(products_csv_path, index=False, encoding='utf-8-sig')
df_content.to_csv(content_csv_path, index=False, encoding='utf-8-sig')

print(f"[OK] CSV split: {len(df_products)} product rows -> {products_csv_path}")
print(f"[OK] CSV split: {len(df_content)} content rows -> {content_csv_path}")


