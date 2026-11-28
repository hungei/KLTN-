#!/usr/bin/env python3
"""
Import toàn bộ dữ liệu từ Data/categories + Data/spec_data/normalized_output
vào database/runtime_store.json của hệ thống LaptopAI.

Chiến lược:
1. Load runtime_store.json hiện tại (giữ nguyên users, orders, coupons, ...)
2. Xóa toàn bộ products cũ (seed + xgear) để thay bằng dữ liệu mới
3. Tạo lookup table từ spec_data/normalized_output theo SKU để merge specs chi tiết
4. Import từng category với:
   - name, clean_name, price, sku, brand, stock, images
   - normalized_specifications (từ categories) + merged specs từ normalized_output
5. Lưu lại runtime_store.json

Ánh xạ category file -> product_type / component_type trong hệ thống:
  laptop       -> product_type="laptop"
  desktop_pc   -> product_type="pc"
  cpu          -> product_type="component", component_type="cpu"
  gpu          -> product_type="component", component_type="gpu"
  ram          -> product_type="component", component_type="ram"
  mainboard    -> product_type="component", component_type="motherboard"
  storage      -> product_type="component", component_type="storage"
  psu          -> product_type="component", component_type="psu"
  case         -> product_type="component", component_type="case"
  cooler       -> product_type="component", component_type="cooler"
  monitor      -> product_type="component", component_type="monitor"
  keyboard     -> product_type="component", component_type="accessory"
  mouse        -> product_type="component", component_type="accessory"
  audio        -> product_type="component", component_type="accessory"
  networking   -> product_type="component", component_type="accessory"
  software     -> product_type="component", component_type="software"
"""

import json
import os
import sys
import re
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')

# ─── Đường dẫn ───────────────────────────────────────────────────────────────
ROOT = Path(__file__).resolve().parent.parent   # LaptopAI/
DATA_DIR = ROOT / "Data"
CATEGORIES_DIR = DATA_DIR / "categories"
SPEC_DIR = DATA_DIR / "spec_data" / "normalized_output"
DB_FILE = ROOT / "database" / "runtime_store.json"

# ─── Ánh xạ category -> (product_type, component_type, category_label, estimated_wattage) ──
CATEGORY_MAP = {
    "laptop":       ("laptop",    None,          "laptop",    90),
    "desktop_pc":   ("pc",        None,          "pc",        350),
    "cpu":          ("component", "cpu",         "linhkien",  65),
    "gpu":          ("component", "gpu",         "linhkien",  200),
    "ram":          ("component", "ram",         "linhkien",  5),
    "mainboard":    ("component", "motherboard", "linhkien",  40),
    "storage":      ("component", "storage",     "linhkien",  5),
    "psu":          ("component", "psu",         "linhkien",  0),
    "case":         ("component", "case",        "linhkien",  0),
    "cooler":       ("component", "cooler",      "linhkien",  5),
    "monitor":      ("component", "monitor",     "linhkien",  50),
    "keyboard":     ("component", "keyboard",    "linhkien",  2),
    "mouse":        ("component", "mouse",       "linhkien",  2),
    "audio":        ("component", "audio",       "linhkien",  10),
    "networking":   ("component", "networking",  "linhkien",  10),
    "software":     ("component", "software",    "linhkien",  0),
}

# ─── Spec file -> category name ───────────────────────────────────────────────
SPEC_FILE_MAP = {
    "cpu":          "normalized_cpu.json",
    "gpu":          "normalized_gpu.json",
    "ram":          "normalized_ram.json",
    "mainboard":    "normalized_mainboard.json",
    "psu":          "normalized_psu.json",
    "storage":      "normalized_storage.json",
    "case":         "normalized_case.json",
    "cooler":       "normalized_cpu_cooler.json",
}


def parse_price(raw) -> float:
    """Chuyển price từ string/int/float sang float, giữ đơn vị VND."""
    if raw is None:
        return 0.0
    if isinstance(raw, (int, float)):
        return float(raw)
    # xử lý string "1,690,000" hoặc "1.690.000"
    s = str(raw).replace(",", "").replace(".", "").strip()
    # lấy chuỗi số đầu tiên
    m = re.search(r"\d+", s)
    if m:
        val = float(m.group())
        if val >= 1000:
            return val
    return 0.0


def clean_images(images: list) -> list:
    """Lọc bỏ placeholder và trả về tối đa 6 ảnh hợp lệ."""
    valid = []
    for img in (images or []):
        if not img:
            continue
        img = str(img).strip()
        if "placeholder" in img.lower() or "via.placeholder" in img.lower():
            continue
        if img.startswith("http") or img.startswith("/images"):
            valid.append(img)
    return valid[:6]


def build_tech_attrs(cat_item: dict, spec_row: dict | None, cat_name: str) -> dict:
    """
    Xây dựng technical_attributes từ:
    - normalized_specifications (categories/)
    - spec_row (normalized_output/) - specs chuẩn hóa chi tiết hơn
    """
    attrs = {}

    # 1. Lấy normalized_specifications từ categories
    norm_spec = cat_item.get("normalized_specifications") or {}
    details = norm_spec.get("details") or {}
    for k, v in details.items():
        if v and v not in ("", "N/A", "Không có", "Chưa xác định"):
            attrs[k] = v

    # 2. Merge thêm specs chuẩn hóa từ normalized_output (ưu tiên cao hơn)
    if spec_row:
        # Bỏ các field hệ thống
        skip_keys = {"id", "sku", "ten_san_pham"}
        for k, v in spec_row.items():
            if k in skip_keys:
                continue
            if v is not None and v != "" and v != "N/A":
                attrs[k] = v

    # 3. Thông tin giá gốc nếu có ưu đãi (KHÔNG thêm referenceUrl/vendor để ẩn nguồn bên thứ 3)
    if cat_item.get("original_price") and cat_item.get("original_price") != cat_item.get("price"):
        attrs["originalPrice"] = cat_item["original_price"]

    # 4. Specs đặc biệt theo loại CPU
    if cat_name == "cpu" and spec_row:
        # Tính estimated_wattage từ tdp_w
        tdp = spec_row.get("tdp_w")
        if tdp:
            attrs["tdp_w"] = tdp

    return attrs


def infer_wattage(cat_name: str, tech_attrs: dict) -> int:
    """Ước tính công suất tiêu thụ hợp lý."""
    defaults = CATEGORY_MAP.get(cat_name, (None, None, None, 0))
    base_w = defaults[3]

    if cat_name == "cpu":
        tdp = tech_attrs.get("tdp_w") or tech_attrs.get("tdp")
        if tdp:
            try:
                return int(str(tdp).replace("W", "").strip())
            except:
                pass

    if cat_name == "gpu":
        pw = tech_attrs.get("cong_suat_tieu_thu_w")
        if pw:
            try:
                return int(pw)
            except:
                pass
        return 180

    if cat_name == "psu":
        return 0  # PSU không tiêu thụ, nó cung cấp

    return base_w


def main():
    print("=" * 65)
    print("  LAPTOPAI — IMPORT SẢN PHẨM TỪ DATA/CATEGORIES")
    print("=" * 65)

    # ── 1. Load database hiện tại ────────────────────────────────────
    if not DB_FILE.exists():
        print(f"[LỖI] Không tìm thấy {DB_FILE}")
        return

    with open(DB_FILE, encoding="utf-8") as f:
        db = json.load(f)

    print(f"\n[DB HIỆN TẠI]")
    print(f"  Users:    {len(db.get('users', []))}")
    print(f"  Products: {len(db.get('products', []))} (sẽ được THAY THẾ)")
    print(f"  Orders:   {len(db.get('orders', []))}")

    # ── 2. Giữ lại tất cả ngoài products ────────────────────────────
    new_db = {
        "users": db.get("users", []),
        "products": [],    # sẽ được build lại
        "orders": db.get("orders", []),
        "reviews": db.get("reviews", []),
        "coupons": db.get("coupons", []),
        "support_tickets": db.get("support_tickets", []),
        "preorders": db.get("preorders", []),
        "appointments": db.get("appointments", []),
        "subscribers": db.get("subscribers", []),
        "notifications": db.get("notifications", []),
    }

    # ── 3. Load spec lookup tables (SKU -> spec_row) ─────────────────
    spec_lookup: dict[str, dict[str, dict]] = {}  # cat_name -> {sku: spec_row}
    for cat_name, spec_file in SPEC_FILE_MAP.items():
        spec_path = SPEC_DIR / spec_file
        if not spec_path.exists():
            print(f"  [SKIP spec] {spec_file} không tìm thấy")
            continue
        with open(spec_path, encoding="utf-8") as f:
            spec_data = json.load(f)
        lookup = {}
        for row in spec_data:
            sku = str(row.get("sku") or "").strip().upper()
            if sku:
                lookup[sku] = row
        spec_lookup[cat_name] = lookup
        print(f"  [Spec loaded] {cat_name}: {len(lookup)} records")

    # ── 4. Import từng category ────────────────────────────────────
    print()
    product_id = 1
    seen_skus = set()
    total_imported = 0
    total_skipped = 0
    category_stats = {}

    for cat_name, (product_type, component_type, category_label, _) in CATEGORY_MAP.items():
        cat_file = CATEGORIES_DIR / f"{cat_name}.json"
        if not cat_file.exists():
            print(f"  [SKIP] {cat_name}.json không tìm thấy")
            continue

        with open(cat_file, encoding="utf-8") as f:
            items = json.load(f)

        count = 0
        skipped = 0
        spec_merge_count = 0

        for item in items:
            # ── Lấy name ──
            name = (item.get("clean_name") or item.get("name") or "").strip()
            if not name:
                skipped += 1
                continue

            # ── Lấy giá ──
            price = parse_price(item.get("price"))
            if price <= 0:
                skipped += 1
                continue

            # ── SKU ──
            raw_sku = str(item.get("sku") or "").strip().upper()
            if not raw_sku:
                raw_sku = re.sub(r"[^A-Z0-9]", "", name.upper())[:20]
            
            # Tránh duplicate SKU
            if raw_sku in seen_skus:
                # thêm suffix để phân biệt
                raw_sku = f"{raw_sku[:16]}_{count}"
            seen_skus.add(raw_sku)

            # ── Stock ──
            stock_str = str(item.get("stock_status") or "Còn hàng").lower()
            if "hết" in stock_str or "out" in stock_str:
                stock = 0
            else:
                stock = 15 if product_type == "laptop" else (10 if product_type == "pc" else 20)

            # ── Images ──
            images = clean_images(item.get("images") or [])

            # ── Merge spec từ normalized_output (lookup theo SKU) ──
            spec_row = None
            if cat_name in spec_lookup:
                spec_row = spec_lookup[cat_name].get(raw_sku)
                if spec_row:
                    spec_merge_count += 1

            # ── Technical attributes ──
            tech_attrs = build_tech_attrs(item, spec_row, cat_name)

            # ── Estimated wattage ──
            est_wattage = infer_wattage(cat_name, tech_attrs)

            # ── Description ──
            description = (item.get("short_description") or item.get("description") or name)
            # Cắt bớt description, giữ sạch
            description = description.strip()[:800]

            # ── Rating ──
            rating_raw = item.get("rating")
            rating = None
            if rating_raw and "chưa" not in str(rating_raw).lower():
                try:
                    rating = float(str(rating_raw).replace(",", "."))
                except:
                    pass

            review_count = 0
            rc_raw = item.get("review_count")
            if rc_raw:
                m = re.search(r"\d+", str(rc_raw))
                if m:
                    try:
                        review_count = int(m.group())
                    except:
                        pass

            # ── Thêm thông tin bổ sung vào tech_attrs ──
            if rating:
                tech_attrs["rating"] = rating
            if review_count > 0:
                tech_attrs["reviewCount"] = review_count
            if item.get("warranty"):
                tech_attrs["warranty"] = item["warranty"]
            if item.get("brand"):
                tech_attrs["brand"] = item["brand"]

            # ── Phân loại chính xác cho các sản phẩm bị lẫn trong categories ──
            item_prod_type = product_type
            item_comp_type = component_type
            item_cat_label = category_label

            name_lower = name.lower()
            # 1. RAM Laptop bị gom lẫn trong file laptop.json
            if cat_name == "laptop" and any(k in name_lower for k in ['ram laptop', 'bộ nhớ trong/ ram', 'bộ nhớ/ ram', 'bộ nhớ laptop', 'sodimm']):
                item_prod_type = "component"
                item_comp_type = "ram"
                item_cat_label = "linhkien"

            # 2. Bộ linh kiện lắp ráp PC bị gom lẫn trong desktop_pc.json
            if cat_name == "desktop_pc" and "bộ linh kiện lắp ráp" in name_lower:
                item_prod_type = "component"
                item_comp_type = "combo"
                item_cat_label = "linhkien"

            # ── Build product object (snake_case to match Product dataclass) ──
            product = {
                "id": product_id,
                "name": name,
                "sku": raw_sku,
                "price": price,
                "category": item_cat_label,
                "stock": stock,
                "description": description,
                "product_type": item_prod_type,
                "component_type": item_comp_type,
                "technical_attributes": tech_attrs,
                "estimated_wattage": est_wattage,
                "image_urls": images,
                "source_url": "",
                "source": "LaptopAI",
            }

            new_db["products"].append(product)
            product_id += 1
            count += 1
            total_imported += 1

        category_stats[cat_name] = {"imported": count, "skipped": skipped, "spec_merged": spec_merge_count}
        total_skipped += skipped
        print(f"  [{cat_name.upper():12s}] {count:3d} sản phẩm imported, {skipped:2d} bỏ qua, {spec_merge_count} spec merged")

    # ── 5. Lưu lại ────────────────────────────────────────────────────
    print(f"\n[TỔNG KẾT]")
    print(f"  Imported: {total_imported} sản phẩm")
    print(f"  Skipped:  {total_skipped} sản phẩm (giá 0 hoặc thiếu tên)")
    print(f"  Saving to: {DB_FILE}")

    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(new_db, f, ensure_ascii=False, indent=2)

    print(f"  [OK] Đã lưu {len(new_db['products'])} sản phẩm vào database!")
    print(f"\n[XONG] Hãy restart server để tải lại dữ liệu mới.\n")


if __name__ == "__main__":
    main()
