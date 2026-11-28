#!/usr/bin/env python3
"""
Crawl ảnh thật từ Phong Vũ (Teko Discovery API) cho các sản phẩm
đang có placeholder images trong Data/categories/*.json

Chiến lược:
1. Đọc từng file JSON trong categories/
2. Tìm các sản phẩm có ảnh placeholder
3. Dùng Teko Search API (POST) để tìm sản phẩm theo tên
4. Match kết quả theo tên/brand, lấy imageUrl
5. Cập nhật file JSON
6. Cuối cùng, chạy lại import_to_db.py để cập nhật database

Lưu ý: Rate-limit 1 request/giây để không bị block.
"""
import json
import os
import sys
import re
import time
import requests
from pathlib import Path
from difflib import SequenceMatcher

sys.stdout.reconfigure(encoding='utf-8')

# ─── Config ───
CATS_DIR = Path(r"D:\HK2-N4_2026\Công nghệ mới trong phát triển ứng dụng CNTT\LaptopAI\Data\categories")
API_URL = "https://discovery.tekoapis.com/api/v1/search"
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Content-Type': 'application/json',
    'Accept': 'application/json',
    'Referer': 'https://phongvu.vn/',
    'Origin': 'https://phongvu.vn',
}
DELAY = 1.0  # seconds between requests

CATEGORIES = [
    'gpu', 'cpu', 'ram', 'laptop', 'mainboard', 'monitor',
    'case', 'cooler', 'psu', 'storage', 'keyboard', 'mouse',
    'audio', 'networking', 'software'
]


def is_placeholder(images: list) -> bool:
    """Check if all images are placeholders."""
    if not images:
        return True
    return all('placeholder' in str(img).lower() for img in images)


def search_product(query: str, limit: int = 5) -> list:
    """Search Teko API for products matching the query."""
    try:
        r = requests.post(
            API_URL,
            json={
                'query': query,
                'terminalCode': 'phongvu',
                'channel': 'pv_online',
                'limit': limit,
            },
            headers=HEADERS,
            timeout=15,
        )
        if r.status_code == 200:
            data = r.json()
            return data.get('result', {}).get('products', [])
    except Exception as e:
        print(f"    [API ERROR] {str(e)[:60]}")
    return []


def extract_image_url(api_product: dict) -> str | None:
    """Extract valid image URL from API product result."""
    info = api_product.get('productInfo', {})
    img = info.get('imageUrl', '')
    if img and 'placeholder' not in img.lower() and img.startswith('http'):
        return img
    return None


def similarity(a: str, b: str) -> float:
    """Compute string similarity ratio."""
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def clean_name_for_search(name: str) -> str:
    """Clean product name for better search results."""
    # Remove prefixes like "Card màn hình / VGA", "Bộ vi xử lí/ CPU", etc.
    prefixes = [
        r'^Card\s+màn\s+hình\s*/?\s*VGA\s*',
        r'^Bộ\s+vi\s+xử\s+l[ýí]\s*/?\s*CPU\s*',
        r'^Bộ\s+nhớ\s*/?\s*Ram\s+',
        r'^Bộ\s+nhớ\s+trong\s*/?\s*RAM\s+',
        r'^Ổ\s+cứng\s+[^/]*/?\s*',
        r'^Màn\s+hình\s+LCD\s*',
        r'^Tản\s+nhiệt\s+[^/]*/?\s*',
        r'^Bàn\s+phím\s+[^/]*/?\s*',
        r'^Chuột\s+',
        r'^Tai\s+nghe\s+',
    ]
    result = name
    for prefix in prefixes:
        result = re.sub(prefix, '', result, flags=re.IGNORECASE).strip()
    return result[:80]  # Limit length


def find_best_match(target_name: str, api_results: list, brand: str = '') -> str | None:
    """Find the best matching product and return its image URL."""
    if not api_results:
        return None
    
    best_img = None
    best_score = 0.3  # minimum threshold
    
    for product in api_results:
        info = product.get('productInfo', {})
        api_name = info.get('name', '')
        api_brand = info.get('brand', {}).get('name', '')
        img_url = extract_image_url(product)
        
        if not img_url:
            continue
        
        # Compute similarity
        score = similarity(target_name, api_name)
        
        # Bonus for brand match
        if brand and api_brand and brand.lower() in api_brand.lower():
            score += 0.1
        
        if score > best_score:
            best_score = score
            best_img = img_url
    
    return best_img


def process_category(cat_name: str) -> tuple[int, int, int]:
    """Process a single category file. Returns (total, fixed, failed)."""
    cat_file = CATS_DIR / f"{cat_name}.json"
    if not cat_file.exists():
        print(f"  [SKIP] {cat_name}.json not found")
        return 0, 0, 0
    
    with open(cat_file, encoding='utf-8') as f:
        items = json.load(f)
    
    total = len(items)
    placeholder_items = [(i, item) for i, item in enumerate(items) if is_placeholder(item.get('images', []))]
    
    if not placeholder_items:
        print(f"  [{cat_name:12s}] {total} products, 0 need fixing ✓")
        return total, 0, 0
    
    print(f"  [{cat_name:12s}] {total} products, {len(placeholder_items)} need image fix")
    
    fixed = 0
    failed = 0
    modified = False
    
    for idx, item in placeholder_items:
        name = item.get('clean_name') or item.get('name', '')
        brand = item.get('brand', '')
        
        # Build search query
        search_query = clean_name_for_search(name)
        if brand and brand.lower() not in search_query.lower():
            search_query = f"{brand} {search_query}"
        
        # Search API
        results = search_product(search_query[:100])
        time.sleep(DELAY)
        
        # Find best match
        img_url = find_best_match(name, results, brand)
        
        if img_url:
            items[idx]['images'] = [img_url]
            fixed += 1
            modified = True
            print(f"    ✓ [{fixed:3d}] {name[:50]} -> {img_url[:60]}...")
        else:
            failed += 1
            # Try a shorter/simpler search query
            short_query = ' '.join(search_query.split()[:4])
            results2 = search_product(short_query)
            time.sleep(DELAY)
            img_url2 = find_best_match(name, results2, brand)
            if img_url2:
                items[idx]['images'] = [img_url2]
                fixed += 1
                failed -= 1
                modified = True
                print(f"    ✓ [{fixed:3d}] (retry) {name[:50]} -> {img_url2[:60]}...")
            else:
                print(f"    ✗ {name[:60]} - no match found")
    
    # Save updated JSON
    if modified:
        with open(cat_file, 'w', encoding='utf-8') as f:
            json.dump(items, f, ensure_ascii=False, indent=2)
        print(f"    [SAVED] {cat_file.name}: {fixed} images fixed")
    
    return total, fixed, failed


def main():
    print("=" * 70)
    print("  PHONG VŨ IMAGE CRAWLER — Cập nhật ảnh sản phẩm")
    print("=" * 70)
    print()
    
    total_all = 0
    fixed_all = 0
    failed_all = 0
    
    for cat in CATEGORIES:
        total, fixed, failed = process_category(cat)
        total_all += total
        fixed_all += fixed
        failed_all += failed
        print()
    
    print("=" * 70)
    print(f"  TỔNG KẾT:")
    print(f"    Tổng sản phẩm:  {total_all}")
    print(f"    Đã fix ảnh:     {fixed_all}")
    print(f"    Không tìm thấy: {failed_all}")
    print("=" * 70)
    
    if fixed_all > 0:
        print("\n  → Bây giờ hãy chạy: python Data/import_to_db.py")
        print("  → Sau đó restart server để tải lại dữ liệu mới.")


if __name__ == '__main__':
    main()
