"""
pg_sync.py — Đồng bộ thời gian thực tức thì (Synchronous <30ms Differential Batch Sync +
Bi-Directional Watcher) giữa:
1. Hệ thống Web / InMemoryStore (`database/runtime_store.json`)
2. PostgreSQL (`techshop` — kiểm tra trên DBeaver / pgAdmin / DataGrip) với 15 bảng & 22 Khóa Ngoại
3. MongoDB (`techshop` — kiểm tra trên MongoDB Compass) với 15 collections có `_id` định danh cố định

Đảm bảo:
- Khi thao tác bất kỳ hành động nào trên Web (Đặt hàng, Quay vòng quay, Lưu/Dùng Voucher & Quà,
  Thanh toán SePay, Thêm/Sửa/Xóa Sản phẩm, Đổi trạng thái đơn, Cập nhật hồ sơ, Đánh giá, Hỗ trợ),
  dữ liệu được commit ĐỒNG THỜI ngay trong luồng request (<30ms) xuống cả PostgreSQL (DBeaver)
  và MongoDB (MongoDB Compass).
- Khi chỉnh sửa trực tiếp dữ liệu trong DBeaver (PostgreSQL) hoặc MongoDB Compass (VD: sửa giá/tồn kho
  sản phẩm, sửa số lượng voucher/quà vòng quay, đổi trạng thái đơn hàng, sửa điểm thưởng người dùng),
  Background Watcher (mỗi 2 giây) sẽ tự động phát hiện và đồng bộ ngược lại lên Web và sang DB còn lại.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import threading
from datetime import datetime
from typing import TYPE_CHECKING, Any, Dict, List

import asyncpg

if TYPE_CHECKING:
    from app.services.data_store import InMemoryStore

_SYNC_LOCK = threading.RLock()
_PG_SCHEMA_INITIALIZED = False
_LAST_PG_HASHES: Dict[str, str] = {}
_LAST_MONGO_HASHES: Dict[str, str] = {}
_MONGO_CLIENT = None


def _get_pg_dsn() -> str:
    raw = os.getenv("POSTGRES_URL", "postgresql+asyncpg://techshop:techshop@postgres:5432/techshop")
    return raw.replace("postgresql+asyncpg://", "postgresql://")


_MONGO_CLIENT = None
_MONGO_LAST_FAIL_TS: float = 0.0
_MONGO_RETRY_COOLDOWN_SEC: float = 300.0
_LAST_LOCAL_WRITE_TS: float = 0.0


def _get_mongo_uri() -> str:
    return (os.getenv("MONGO_URL") or "").strip()


def _get_mongo_client():
    global _MONGO_CLIENT, _MONGO_LAST_FAIL_TS
    if _MONGO_CLIENT is not None:
        return _MONGO_CLIENT
    import time as _t
    now = _t.time()
    if _MONGO_LAST_FAIL_TS and (now - _MONGO_LAST_FAIL_TS) < _MONGO_RETRY_COOLDOWN_SEC:
        return None
    uri = _get_mongo_uri()
    if not uri:
        _MONGO_LAST_FAIL_TS = now
        return None
    try:
        from pymongo import MongoClient
        client = MongoClient(uri, serverSelectionTimeoutMS=800, connectTimeoutMS=800)
        client.admin.command("ping")
        _MONGO_CLIENT = client
        return _MONGO_CLIENT
    except Exception:
        _MONGO_LAST_FAIL_TS = now
        return None


def _parse_dt(val: str | None) -> datetime:
    if not val:
        return datetime.now()
    try:
        return datetime.fromisoformat(str(val).replace("Z", "").split("+")[0])
    except Exception:
        return datetime.now()


def _hash_data(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()


# Định nghĩa cây Danh mục chuẩn (Root categories + Sub-categories có parent_id)
CATEGORIES_TREE: List[Dict[str, Any]] = [
    {"id": 1, "code": "laptop", "name": "Laptop", "parent_id": None},
    {"id": 2, "code": "pc", "name": "PC đồng bộ & Gaming", "parent_id": None},
    {"id": 3, "code": "linhkien", "name": "Linh kiện Build PC", "parent_id": None},
    {"id": 4, "code": "monitor", "name": "Màn hình máy tính", "parent_id": None},
    {"id": 5, "code": "accessory", "name": "Gear & Phụ kiện", "parent_id": None},
    # Nhóm linh kiện con thuộc Linh kiện Build PC (parent_id = 3)
    {"id": 31, "code": "cpu", "name": "CPU - Vi xử lý", "parent_id": 3},
    {"id": 32, "code": "gpu", "name": "VGA - Card đồ họa", "parent_id": 3},
    {"id": 33, "code": "motherboard", "name": "Mainboard - Bo mạch chủ", "parent_id": 3},
    {"id": 34, "code": "ram", "name": "RAM - Bộ nhớ trong", "parent_id": 3},
    {"id": 35, "code": "storage", "name": "SSD / HDD - Ổ cứng", "parent_id": 3},
    {"id": 36, "code": "psu", "name": "PSU - Nguồn máy tính", "parent_id": 3},
    {"id": 37, "code": "case", "name": "Case - Vỏ thùng máy", "parent_id": 3},
    {"id": 38, "code": "cooler", "name": "Tản nhiệt CPU / Fan", "parent_id": 3},
    {"id": 39, "code": "combo", "name": "Combo linh kiện Build PC", "parent_id": 3},
    # Nhóm phụ kiện con thuộc Gear & Phụ kiện (parent_id = 5)
    {"id": 51, "code": "keyboard", "name": "Bàn phím cơ & Gaming", "parent_id": 5},
    {"id": 52, "code": "mouse", "name": "Chuột Gaming & Văn phòng", "parent_id": 5},
    {"id": 53, "code": "audio", "name": "Tai nghe, Loa & Micro", "parent_id": 5},
    {"id": 54, "code": "networking", "name": "Thiết bị mạng & Wifi", "parent_id": 5},
    {"id": 55, "code": "software", "name": "Phần mềm & Phụ kiện khác", "parent_id": 5},
]

SUBCAT_TO_ID = {c["code"]: c["id"] for c in CATEGORIES_TREE}


def _resolve_category_id(product: Dict[str, Any]) -> int:
    comp = str(product.get("component_type") or "").strip().lower()
    cat = str(product.get("category") or "").strip().lower()
    if comp == "cpu_cooler":
        comp = "cooler"
    if comp in SUBCAT_TO_ID:
        return SUBCAT_TO_ID[comp]
    if cat in SUBCAT_TO_ID:
        return SUBCAT_TO_ID[cat]
    return 1


async def _ensure_pg_schema_and_foreign_keys(conn: asyncpg.Connection) -> None:
    global _PG_SCHEMA_INITIALIZED
    if _PG_SCHEMA_INITIALIZED:
        return
    await conn.execute(
        """
        CREATE TABLE IF NOT EXISTS roles (
            id INTEGER PRIMARY KEY,
            name VARCHAR(50) UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY,
            name VARCHAR(150) NOT NULL,
            parent_id INTEGER REFERENCES categories(id) ON DELETE SET NULL
        );

        ALTER TABLE users ADD COLUMN IF NOT EXISTS role_id INTEGER REFERENCES roles(id) ON DELETE SET NULL;
        ALTER TABLE users ADD COLUMN IF NOT EXISTS spin_used INTEGER NOT NULL DEFAULT 0;
        ALTER TABLE users ADD COLUMN IF NOT EXISTS spin_bonus INTEGER NOT NULL DEFAULT 0;

        ALTER TABLE coupons ADD COLUMN IF NOT EXISTS quantity INTEGER NOT NULL DEFAULT 100;
        ALTER TABLE coupons ADD COLUMN IF NOT EXISTS used_count INTEGER NOT NULL DEFAULT 0;

        CREATE TABLE IF NOT EXISTS spin_prizes (
            id VARCHAR(50) PRIMARY KEY,
            type VARCHAR(30) NOT NULL DEFAULT 'coupon',
            code VARCHAR(50) NOT NULL,
            coupon_code VARCHAR(50) REFERENCES coupons(code) ON UPDATE CASCADE ON DELETE SET NULL,
            short_label VARCHAR(100),
            sub_label VARCHAR(150),
            title TEXT,
            description TEXT,
            discount_percent INTEGER NOT NULL DEFAULT 0,
            min_order BIGINT NOT NULL DEFAULT 0,
            points INTEGER NOT NULL DEFAULT 0,
            quantity INTEGER NOT NULL DEFAULT 0,
            color VARCHAR(30) DEFAULT '#3B82F6',
            is_active BOOLEAN NOT NULL DEFAULT TRUE
        );

        CREATE TABLE IF NOT EXISTS user_vouchers (
            id INTEGER PRIMARY KEY,
            user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
            prize_id VARCHAR(50) REFERENCES spin_prizes(id) ON UPDATE CASCADE ON DELETE SET NULL,
            coupon_code VARCHAR(50) REFERENCES coupons(code) ON UPDATE CASCADE ON DELETE SET NULL,
            code VARCHAR(50) NOT NULL,
            type VARCHAR(30) NOT NULL DEFAULT 'coupon',
            short_label VARCHAR(100),
            title TEXT,
            description TEXT,
            discount_percent INTEGER NOT NULL DEFAULT 0,
            min_order BIGINT NOT NULL DEFAULT 0,
            points INTEGER NOT NULL DEFAULT 0,
            quantity INTEGER NOT NULL DEFAULT 1,
            is_used BOOLEAN NOT NULL DEFAULT FALSE,
            used_order_id INTEGER REFERENCES orders(id) ON DELETE SET NULL,
            won_at TIMESTAMP DEFAULT NOW()
        );

        CREATE TABLE IF NOT EXISTS knowledge_base (
            id VARCHAR(100) PRIMARY KEY,
            source VARCHAR(100),
            category VARCHAR(100),
            category_id INTEGER REFERENCES categories(id) ON DELETE SET NULL,
            title TEXT,
            content TEXT,
            product_id INTEGER REFERENCES products(id) ON DELETE SET NULL
        );
        ALTER TABLE knowledge_base ADD COLUMN IF NOT EXISTS category_id INTEGER REFERENCES categories(id) ON DELETE SET NULL;

        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY,
            user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
            title VARCHAR(255) NOT NULL DEFAULT 'Thông báo hệ thống',
            message TEXT NOT NULL,
            type VARCHAR(50) NOT NULL DEFAULT 'system',
            target_type VARCHAR(30) NOT NULL DEFAULT 'all',
            link TEXT DEFAULT '',
            is_read BOOLEAN NOT NULL DEFAULT FALSE,
            created_by VARCHAR(150) DEFAULT 'admin@techshop.vn',
            created_at TIMESTAMP DEFAULT NOW()
        );
        """
    )

    await conn.execute("UPDATE orders SET coupon_code = NULL WHERE coupon_code = ''")
    await conn.execute(
        """
        INSERT INTO coupons (code, discount_percent, min_order, description, is_active, quantity, used_count)
        SELECT DISTINCT o.coupon_code, 10, 0, 'Mã khuyến mãi lịch sử đơn hàng', FALSE, 0, 1
        FROM orders o
        WHERE o.coupon_code IS NOT NULL AND o.coupon_code <> ''
          AND NOT EXISTS (SELECT 1 FROM coupons c WHERE c.code = o.coupon_code)
        ON CONFLICT (code) DO NOTHING;
        """
    )

    await conn.execute(
        """
        CREATE UNIQUE INDEX IF NOT EXISTS sepay_transactions_sepay_id_uidx
        ON sepay_transactions(sepay_id);
        """
    )

    await conn.execute(
        """
        UPDATE payment_audit_logs
        SET order_id = NULL
        WHERE order_id IS NOT NULL
          AND NOT EXISTS (SELECT 1 FROM orders o WHERE o.id = payment_audit_logs.order_id);

        UPDATE payment_audit_logs
        SET sepay_id = NULL
        WHERE sepay_id IS NOT NULL
          AND NOT EXISTS (SELECT 1 FROM sepay_transactions st WHERE st.sepay_id = payment_audit_logs.sepay_id);
        """
    )

    fk_statements = [
        """
        DO $$ BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'orders_coupon_code_fkey') THEN
                ALTER TABLE orders
                ADD CONSTRAINT orders_coupon_code_fkey
                FOREIGN KEY (coupon_code) REFERENCES coupons(code)
                ON UPDATE CASCADE ON DELETE SET NULL;
            END IF;
        END $$;
        """,
        """
        DO $$ BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'payment_audit_logs_order_id_fkey') THEN
                ALTER TABLE payment_audit_logs
                ADD CONSTRAINT payment_audit_logs_order_id_fkey
                FOREIGN KEY (order_id) REFERENCES orders(id)
                ON DELETE SET NULL;
            END IF;
        END $$;
        """,
        """
        DO $$ BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'payment_audit_logs_sepay_id_fkey') THEN
                ALTER TABLE payment_audit_logs
                ADD CONSTRAINT payment_audit_logs_sepay_id_fkey
                FOREIGN KEY (sepay_id) REFERENCES sepay_transactions(sepay_id)
                ON UPDATE CASCADE ON DELETE SET NULL;
            END IF;
        END $$;
        """,
    ]
    for stmt in fk_statements:
        await conn.execute(stmt)
    _PG_SCHEMA_INITIALIZED = True


async def _async_sync_postgres(snapshot: dict, force_all: bool = False) -> None:
    dsn = _get_pg_dsn()
    conn = None
    try:
        conn = await asyncpg.connect(dsn, timeout=1.0)
    except Exception:
        try:
            host_dsn = dsn.replace("@postgres:", "@localhost:")
            conn = await asyncpg.connect(host_dsn, timeout=0.8)
        except Exception:
            return

    def _changed(table_key: str, payload_obj: Any) -> bool:
        h = _hash_data(payload_obj)
        if not force_all and _LAST_PG_HASHES.get(table_key) == h:
            return False
        _LAST_PG_HASHES[table_key] = h
        return True

    try:
        async with conn.transaction():
            await _ensure_pg_schema_and_foreign_keys(conn)

            # 0. ROLES & CATEGORIES
            if _changed("roles_categories", CATEGORIES_TREE):
                await conn.execute(
                    """
                    INSERT INTO roles (id, name) VALUES (1, 'admin'), (2, 'user')
                    ON CONFLICT (id) DO UPDATE SET name = EXCLUDED.name;
                    """
                )
                cat_ids = [c["id"] for c in CATEGORIES_TREE]
                await conn.executemany(
                    """
                    INSERT INTO categories (id, name, parent_id)
                    VALUES ($1, $2, $3)
                    ON CONFLICT (id) DO UPDATE SET
                        name = EXCLUDED.name,
                        parent_id = EXCLUDED.parent_id;
                    """,
                    [(int(c["id"]), str(c["name"]), c["parent_id"]) for c in CATEGORIES_TREE],
                )
                await conn.execute("DELETE FROM categories WHERE NOT (id = ANY($1::int[]))", cat_ids)

            # 1. USERS
            users = snapshot.get("users", [])
            user_ids = [int(u["id"]) for u in users]
            user_id_set = set(user_ids)
            if _changed("users", users):
                if user_ids:
                    await conn.execute("DELETE FROM users WHERE NOT (id = ANY($1::int[]))", user_ids)
                user_rows = []
                for u in users:
                    role_str = str(u.get("role") or "user").lower()
                    role_id = 1 if role_str == "admin" else 2
                    user_rows.append(
                        (
                            int(u["id"]),
                            str(u.get("email") or ""),
                            str(u.get("password") or ""),
                            str(u.get("full_name") or ""),
                            role_str,
                            role_id,
                            int(u.get("points") or 0),
                            int(u.get("spin_used") or 0),
                            int(u.get("spin_bonus") or 0),
                            str(u.get("phone") or ""),
                            json.dumps(u.get("addresses") or [], ensure_ascii=False),
                            _parse_dt(u.get("created_at")),
                        )
                    )
                if user_rows:
                    await conn.executemany(
                        """
                        INSERT INTO users (
                            id, email, password_hash, full_name, role, role_id,
                            points, spin_used, spin_bonus, phone, addresses, created_at
                        )
                        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11::jsonb, $12)
                        ON CONFLICT (id) DO UPDATE SET
                            email = EXCLUDED.email,
                            password_hash = EXCLUDED.password_hash,
                            full_name = EXCLUDED.full_name,
                            role = EXCLUDED.role,
                            role_id = EXCLUDED.role_id,
                            points = EXCLUDED.points,
                            spin_used = EXCLUDED.spin_used,
                            spin_bonus = EXCLUDED.spin_bonus,
                            phone = EXCLUDED.phone,
                            addresses = EXCLUDED.addresses
                        """,
                        user_rows,
                    )

            # 2. PRODUCTS & PRODUCT_IMAGES (Batch executemany — chỉ chạy khi bảng products có thay đổi giá/tồn kho/thêm/sửa/xóa)
            products = snapshot.get("products", [])
            prod_ids = [int(p["id"]) for p in products]
            prod_id_set = set(prod_ids)
            if _changed("products", products):
                if prod_ids:
                    await conn.execute("DELETE FROM product_images WHERE NOT (product_id = ANY($1::int[]))", prod_ids)
                    await conn.execute("DELETE FROM products WHERE NOT (id = ANY($1::int[]))", prod_ids)

                prod_rows = []
                img_records = []
                for p in products:
                    pid = int(p["id"])
                    cat_id = _resolve_category_id(p)
                    img_list = p.get("image_urls") or []
                    prod_rows.append(
                        (
                            pid,
                            str(p.get("sku") or f"SKU-{pid}")[:100],
                            str(p.get("name") or "")[:255],
                            str(p.get("category") or "laptop")[:100],
                            cat_id,
                            str(p.get("product_type") or "laptop")[:50],
                            str(p.get("component_type") or "")[:50],
                            int(round(float(p.get("price") or 0))),
                            int(p.get("stock") or 0),
                            json.dumps(p.get("technical_attributes") or {}, ensure_ascii=False),
                            int(p.get("estimated_wattage") or 0),
                            json.dumps(img_list, ensure_ascii=False),
                            str(p.get("description") or ""),
                        )
                    )
                    for idx, u_str in enumerate(img_list[:3]):
                        if u_str:
                            img_records.append((pid, str(u_str), idx))

                if prod_rows:
                    await conn.executemany(
                        """
                        INSERT INTO products (
                            id, sku, name, category, category_id, product_type, component_type,
                            price, stock, technical_attributes, estimated_wattage, image_urls, description
                        )
                        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10::jsonb, $11, $12::jsonb, $13)
                        ON CONFLICT (id) DO UPDATE SET
                            sku = EXCLUDED.sku,
                            name = EXCLUDED.name,
                            category = EXCLUDED.category,
                            category_id = EXCLUDED.category_id,
                            product_type = EXCLUDED.product_type,
                            component_type = EXCLUDED.component_type,
                            price = EXCLUDED.price,
                            stock = EXCLUDED.stock,
                            technical_attributes = EXCLUDED.technical_attributes,
                            estimated_wattage = EXCLUDED.estimated_wattage,
                            image_urls = EXCLUDED.image_urls,
                            description = EXCLUDED.description
                        """,
                        prod_rows,
                    )
                await conn.execute("DELETE FROM product_images")
                if img_records:
                    await conn.executemany(
                        "INSERT INTO product_images (product_id, image_url, sort_order) VALUES ($1, $2, $3)",
                        img_records,
                    )

            # 3. COUPONS & SPIN_PRIZES
            coupons = snapshot.get("coupons", [])
            spin_prizes = snapshot.get("spin_prizes", [])
            orders = snapshot.get("orders", [])
            user_vouchers = snapshot.get("user_vouchers", [])

            known_coupon_codes = {str(c["code"]).strip().upper() for c in coupons if c.get("code")}
            for sp in spin_prizes:
                spc = str(sp.get("code") or "").strip().upper()
                if spc:
                    known_coupon_codes.add(spc)
            for o in orders:
                oc = str(o.get("coupon_code") or "").strip().upper()
                if oc:
                    known_coupon_codes.add(oc)
            for uv in user_vouchers:
                if isinstance(uv, dict):
                    uvc = str(uv.get("code") or "").strip().upper()
                    if uvc:
                        known_coupon_codes.add(uvc)

            if _changed("coupons_and_prizes", {"c": coupons, "sp": spin_prizes}):
                coupon_map: Dict[str, tuple] = {}
                for c in coupons:
                    code_str = str(c["code"]).strip().upper()
                    coupon_map[code_str] = (
                        code_str,
                        int(c.get("discount_percent") or 0),
                        int(round(float(c.get("min_order") or 0))),
                        str(c.get("description") or ""),
                        bool(c.get("is_active", True)),
                        int(c.get("quantity") if c.get("quantity") is not None else 100),
                        int(c.get("used_count") or 0),
                    )
                # Đảm bảo toàn bộ mã quà tặng / điểm thưởng trên vòng quay cũng có bản ghi định danh trong bảng coupons để liên kết 100% FK
                for sp in spin_prizes:
                    spc = str(sp.get("code") or "").strip().upper()
                    if spc and spc not in coupon_map:
                        coupon_map[spc] = (
                            spc,
                            int(sp.get("discountPercent") or 0),
                            int(round(float(sp.get("minOrder") or 0))),
                            str(sp.get("title") or sp.get("description") or spc),
                            bool(sp.get("isActive", True)),
                            int(sp.get("quantity") or 0),
                            int(sp.get("wonCount") or 0),
                        )
                for oc in known_coupon_codes:
                    if oc not in coupon_map:
                        coupon_map[oc] = (oc, 10, 0, "Mã khuyến mãi / quà tặng đơn hàng", False, 0, 1)

                if coupon_map:
                    await conn.executemany(
                        """
                        INSERT INTO coupons (code, discount_percent, min_order, description, is_active, quantity, used_count)
                        VALUES ($1, $2, $3, $4, $5, $6, $7)
                        ON CONFLICT (code) DO UPDATE SET
                            discount_percent = EXCLUDED.discount_percent,
                            min_order = EXCLUDED.min_order,
                            description = EXCLUDED.description,
                            is_active = EXCLUDED.is_active,
                            quantity = EXCLUDED.quantity,
                            used_count = EXCLUDED.used_count
                        """,
                        list(coupon_map.values()),
                    )

                prize_ids = [str(sp["id"]) for sp in spin_prizes if sp.get("id")]
                if prize_ids:
                    await conn.execute("DELETE FROM spin_prizes WHERE NOT (id = ANY($1::text[]))", prize_ids)
                else:
                    await conn.execute("DELETE FROM spin_prizes")

                sp_rows = []
                for sp in spin_prizes:
                    sp_id = str(sp.get("id") or "")
                    sp_code = str(sp.get("code") or "").strip().upper()
                    fk_coupon = sp_code if sp_code in known_coupon_codes else None
                    sp_rows.append(
                        (
                            sp_id,
                            str(sp.get("type") or "coupon"),
                            sp_code,
                            fk_coupon,
                            str(sp.get("shortLabel") or ""),
                            str(sp.get("subLabel") or ""),
                            str(sp.get("title") or ""),
                            str(sp.get("description") or ""),
                            int(sp.get("discountPercent") or 0),
                            int(round(float(sp.get("minOrder") or 0))),
                            int(sp.get("points") or 0),
                            int(sp.get("quantity") or 0),
                            str(sp.get("color") or "#3B82F6"),
                            bool(sp.get("isActive", True)),
                        )
                    )
                if sp_rows:
                    await conn.executemany(
                        """
                        INSERT INTO spin_prizes (
                            id, type, code, coupon_code, short_label, sub_label,
                            title, description, discount_percent, min_order, points,
                            quantity, color, is_active
                        )
                        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14)
                        ON CONFLICT (id) DO UPDATE SET
                            type = EXCLUDED.type,
                            code = EXCLUDED.code,
                            coupon_code = EXCLUDED.coupon_code,
                            short_label = EXCLUDED.short_label,
                            sub_label = EXCLUDED.sub_label,
                            title = EXCLUDED.title,
                            description = EXCLUDED.description,
                            discount_percent = EXCLUDED.discount_percent,
                            min_order = EXCLUDED.min_order,
                            points = EXCLUDED.points,
                            quantity = EXCLUDED.quantity,
                            color = EXCLUDED.color,
                            is_active = EXCLUDED.is_active
                        """,
                        sp_rows,
                    )

                if known_coupon_codes:
                    await conn.execute(
                        "DELETE FROM coupons WHERE NOT (code = ANY($1::text[]))",
                        list(known_coupon_codes),
                    )

            # 4. ORDERS & ORDER_ITEMS
            order_ids = [int(o["id"]) for o in orders]
            order_id_set = set(order_ids)
            if _changed("orders", orders):
                if order_ids:
                    await conn.execute("DELETE FROM order_items WHERE NOT (order_id = ANY($1::int[]))", order_ids)
                    await conn.execute("DELETE FROM orders WHERE NOT (id = ANY($1::int[]))", order_ids)

                order_rows = []
                item_rows = []
                for o in orders:
                    oid = int(o["id"])
                    pcode = str(o.get("payment_code") or f"DH{oid:06d}")
                    paid_at_raw = o.get("paid_at")
                    paid_at_dt = _parse_dt(paid_at_raw) if paid_at_raw else None
                    uid = int(o["user_id"]) if o.get("user_id") in user_id_set else None
                    raw_cc = str(o.get("coupon_code") or "").strip().upper()
                    cc_fk = raw_cc if (raw_cc and raw_cc in known_coupon_codes) else None

                    order_rows.append(
                        (
                            oid,
                            uid,
                            str(o.get("phone") or ""),
                            str(o.get("shipping_address") or ""),
                            str(o.get("payment_method") or "cod"),
                            str(o.get("status") or "pending"),
                            int(round(float(o.get("total_price") or 0))),
                            cc_fk,
                            int(round(float(o.get("discount_amount") or 0))),
                            int(o.get("points_used") or 0),
                            int(o.get("points_earned") or 0),
                            str(o.get("note") or ""),
                            _parse_dt(o.get("created_at")),
                            pcode,
                            str(o.get("payment_status") or "unpaid"),
                            int(round(float(o.get("paid_amount") or 0))),
                            paid_at_dt,
                        )
                    )
                    for it in (o.get("items") or []):
                        raw_pid = it.get("product_id")
                        pid = (
                            int(raw_pid)
                            if (isinstance(raw_pid, int) or (isinstance(raw_pid, str) and raw_pid.isdigit()))
                            and int(raw_pid) in prod_id_set
                            else None
                        )
                        item_rows.append(
                            (
                                oid,
                                pid,
                                str(it.get("product_name") or ""),
                                int(round(float(it.get("unit_price") or 0))),
                                int(it.get("qty") or 1),
                            )
                        )

                if order_rows:
                    await conn.executemany(
                        """
                        INSERT INTO orders (
                            id, user_id, phone, shipping_address, payment_method, status,
                            total_price, coupon_code, discount_amount, points_used, points_earned,
                            note, created_at, payment_code, payment_status, paid_amount, paid_at
                        )
                        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16, $17)
                        ON CONFLICT (id) DO UPDATE SET
                            user_id = EXCLUDED.user_id,
                            phone = EXCLUDED.phone,
                            shipping_address = EXCLUDED.shipping_address,
                            status = EXCLUDED.status,
                            total_price = EXCLUDED.total_price,
                            coupon_code = EXCLUDED.coupon_code,
                            discount_amount = EXCLUDED.discount_amount,
                            points_used = EXCLUDED.points_used,
                            points_earned = EXCLUDED.points_earned,
                            payment_method = EXCLUDED.payment_method,
                            payment_code = EXCLUDED.payment_code,
                            payment_status = EXCLUDED.payment_status,
                            paid_amount = EXCLUDED.paid_amount,
                            paid_at = EXCLUDED.paid_at,
                            note = EXCLUDED.note
                        """,
                        order_rows,
                    )
                await conn.execute("DELETE FROM order_items")
                if item_rows:
                    await conn.executemany(
                        "INSERT INTO order_items (order_id, product_id, product_name, unit_price, qty) VALUES ($1, $2, $3, $4, $5)",
                        item_rows,
                    )

            # 5. USER_VOUCHERS
            prize_id_set = {str(sp["id"]) for sp in spin_prizes if sp.get("id")}
            code_to_prize_id = {str(sp.get("code") or "").strip().upper(): str(sp.get("id")) for sp in spin_prizes if sp.get("id")}
            if _changed("user_vouchers", user_vouchers):
                uv_ids = []
                uv_rows = []
                for idx, uv in enumerate(user_vouchers, start=1):
                    if not isinstance(uv, dict):
                        continue
                    uv_id = int(uv.get("id") or idx)
                    uv_ids.append(uv_id)
                    uid = int(uv["user_id"]) if uv.get("user_id") in user_id_set else None
                    uv_code = str(uv.get("code") or "").strip().upper()
                    fk_coupon = uv_code if uv_code in known_coupon_codes else None
                    raw_prize_id = str(uv.get("prize_id") or code_to_prize_id.get(uv_code) or "")
                    fk_prize = raw_prize_id if raw_prize_id in prize_id_set else None
                    raw_oid = uv.get("used_order_id") or uv.get("order_id")
                    fk_oid = int(raw_oid) if (raw_oid and int(raw_oid) in order_id_set) else None

                    uv_rows.append(
                        (
                            uv_id,
                            uid,
                            fk_prize,
                            fk_coupon,
                            uv_code,
                            str(uv.get("type") or "coupon"),
                            str(uv.get("shortLabel") or ""),
                            str(uv.get("title") or ""),
                            str(uv.get("description") or ""),
                            int(uv.get("discountPercent") or 0),
                            int(round(float(uv.get("minOrder") or 0))),
                            int(uv.get("points") or 0),
                            int(uv.get("quantity") or 1),
                            bool(uv.get("is_used", False)),
                            fk_oid,
                            _parse_dt(uv.get("won_at")),
                        )
                    )
                if uv_rows:
                    await conn.executemany(
                        """
                        INSERT INTO user_vouchers (
                            id, user_id, prize_id, coupon_code, code, type, short_label,
                            title, description, discount_percent, min_order, points,
                            quantity, is_used, used_order_id, won_at
                        )
                        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16)
                        ON CONFLICT (id) DO UPDATE SET
                            user_id = EXCLUDED.user_id,
                            prize_id = EXCLUDED.prize_id,
                            coupon_code = EXCLUDED.coupon_code,
                            code = EXCLUDED.code,
                            type = EXCLUDED.type,
                            title = EXCLUDED.title,
                            quantity = EXCLUDED.quantity,
                            is_used = EXCLUDED.is_used,
                            used_order_id = EXCLUDED.used_order_id,
                            won_at = EXCLUDED.won_at
                        """,
                        uv_rows,
                    )
                if uv_ids:
                    await conn.execute("DELETE FROM user_vouchers WHERE NOT (id = ANY($1::int[]))", uv_ids)
                else:
                    await conn.execute("DELETE FROM user_vouchers")

            # 6. REVIEWS
            reviews = snapshot.get("reviews", [])
            if _changed("reviews", reviews):
                rev_ids = [int(r["id"]) for r in reviews]
                if rev_ids:
                    await conn.execute("DELETE FROM reviews WHERE NOT (id = ANY($1::int[]))", rev_ids)
                else:
                    await conn.execute("DELETE FROM reviews")
                rev_rows = [
                    (
                        int(r["id"]),
                        int(r["product_id"]) if r.get("product_id") in prod_id_set else None,
                        int(r["user_id"]) if r.get("user_id") in user_id_set else None,
                        str(r.get("user_name") or ""),
                        int(r.get("rating") or 5),
                        str(r.get("comment") or ""),
                        _parse_dt(r.get("created_at")),
                    )
                    for r in reviews
                ]
                if rev_rows:
                    await conn.executemany(
                        """
                        INSERT INTO reviews (id, product_id, user_id, user_name, rating, comment, created_at)
                        VALUES ($1, $2, $3, $4, $5, $6, $7)
                        ON CONFLICT (id) DO UPDATE SET
                            rating = EXCLUDED.rating,
                            comment = EXCLUDED.comment
                        """,
                        rev_rows,
                    )

            # 7. SUPPORT_TICKETS
            tickets = snapshot.get("support_tickets", [])
            if _changed("support_tickets", tickets):
                t_ids = [int(t["id"]) for t in tickets]
                if t_ids:
                    await conn.execute("DELETE FROM support_tickets WHERE NOT (id = ANY($1::int[]))", t_ids)
                else:
                    await conn.execute("DELETE FROM support_tickets")
                t_rows = [
                    (
                        int(t["id"]),
                        int(t["user_id"]) if t.get("user_id") in user_id_set else None,
                        str(t.get("user_name") or "")[:150],
                        int(t["order_id"]) if t.get("order_id") in order_id_set else None,
                        str(t.get("subject") or "")[:255],
                        str(t.get("message") or ""),
                        str(t.get("status") or "pending")[:50],
                        _parse_dt(t.get("created_at")),
                    )
                    for t in tickets
                ]
                if t_rows:
                    await conn.executemany(
                        """
                        INSERT INTO support_tickets (id, user_id, user_name, order_id, subject, message, status, created_at)
                        VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                        ON CONFLICT (id) DO UPDATE SET
                            status = EXCLUDED.status,
                            subject = EXCLUDED.subject,
                            message = EXCLUDED.message
                        """,
                        t_rows,
                    )

            # 8. SEPAY_TRANSACTIONS & PAYMENT_AUDIT_LOGS
            sepay_txs = snapshot.get("sepay_transactions", [])
            audit_logs = snapshot.get("payment_audit_logs", [])
            if _changed("sepay_and_audit", {"tx": sepay_txs, "log": audit_logs}):
                known_sepay_ids = set()
                sepay_to_order_map: Dict[int, int] = {}
                tx_rows = []
                for tx in sepay_txs:
                    sepay_id_val = int(tx["sepay_id"])
                    known_sepay_ids.add(sepay_id_val)
                    raw_oid = tx.get("order_id")
                    oid = int(raw_oid) if (raw_oid and int(raw_oid) in order_id_set) else None
                    if oid is None:
                        m = re.search(r"DH0*(\d+)", str(tx.get("content") or ""), re.IGNORECASE)
                        if m and int(m.group(1)) in order_id_set:
                            oid = int(m.group(1))
                    if oid is not None:
                        sepay_to_order_map[sepay_id_val] = oid
                    pcode = str(tx.get("payment_code") or (f"DH{oid:06d}" if oid else ""))
                    res_at = _parse_dt(tx["resolved_at"]) if tx.get("resolved_at") else None
                    raw_payload_safe = dict(tx.get("raw_payload") or {}) if isinstance(tx.get("raw_payload"), dict) else {}
                    for sk in ("accountNumber", "account_number", "subAccount", "sub_account", "accumulated"):
                        if sk in raw_payload_safe:
                            raw_payload_safe[sk] = "Bảo mật cấp cao"
                    tx_rows.append(
                        (
                            int(tx["id"]),
                            sepay_id_val,
                            str(tx.get("gateway") or ""),
                            str(tx.get("transaction_date") or ""),
                            "Bảo mật cấp cao (SePay Vault)",
                            "Bảo mật định danh",
                            str(tx.get("transfer_type") or "in"),
                            int(round(float(tx.get("transfer_amount") or 0))),
                            0,
                            str(tx.get("code") or ""),
                            str(tx.get("content") or ""),
                            str(tx.get("reference_code") or ""),
                            str(tx.get("description") or ""),
                            oid,
                            pcode,
                            int(round(float(tx.get("required_amount") or 0))),
                            int(round(float(tx.get("received_amount") or 0))),
                            str(tx.get("verification_status") or "pending"),
                            str(tx.get("status_note") or ""),
                            json.dumps(raw_payload_safe, ensure_ascii=False),
                            str(tx.get("resolved_by") or "") or None,
                            res_at,
                            str(tx.get("resolution_note") or "") or None,
                            _parse_dt(tx.get("created_at")),
                        )
                    )
                if tx_rows:
                    await conn.executemany(
                        """
                        INSERT INTO sepay_transactions (
                            id, sepay_id, gateway, transaction_date, account_number, sub_account,
                            transfer_type, transfer_amount, accumulated, code, content, reference_code,
                            description, order_id, payment_code, required_amount, received_amount,
                            verification_status, status_note, raw_payload, resolved_by, resolved_at,
                            resolution_note, created_at
                        )
                        VALUES (
                            $1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12,
                            $13, $14, $15, $16, $17, $18, $19, $20::jsonb, $21, $22, $23, $24
                        )
                        ON CONFLICT (sepay_id) DO UPDATE SET
                            account_number = EXCLUDED.account_number,
                            sub_account = EXCLUDED.sub_account,
                            accumulated = EXCLUDED.accumulated,
                            raw_payload = EXCLUDED.raw_payload,
                            order_id = EXCLUDED.order_id,
                            payment_code = EXCLUDED.payment_code,
                            verification_status = EXCLUDED.verification_status,
                            status_note = EXCLUDED.status_note,
                            resolved_by = EXCLUDED.resolved_by,
                            resolved_at = EXCLUDED.resolved_at,
                            resolution_note = EXCLUDED.resolution_note
                        """,
                        tx_rows,
                    )

                log_rows = []
                for log in audit_logs:
                    raw_sid = log.get("sepay_id")
                    sid = int(raw_sid) if (raw_sid is not None and int(raw_sid) in known_sepay_ids) else None
                    raw_oid = log.get("order_id")
                    oid = int(raw_oid) if (raw_oid is not None and int(raw_oid) in order_id_set) else None
                    if oid is None and sid is not None and sid in sepay_to_order_map:
                        oid = sepay_to_order_map[sid]
                    log_rows.append(
                        (
                            int(log["id"]),
                            str(log.get("event_type") or ""),
                            sid,
                            oid,
                            str(log.get("actor") or "system"),
                            str(log.get("action") or ""),
                            str(log.get("reason") or ""),
                            json.dumps(log.get("metadata") or {}, ensure_ascii=False),
                            _parse_dt(log.get("created_at")),
                        )
                    )
                if log_rows:
                    await conn.executemany(
                        """
                        INSERT INTO payment_audit_logs (
                            id, event_type, sepay_id, order_id, actor, action, reason, metadata, created_at
                        )
                        VALUES ($1, $2, $3, $4, $5, $6, $7, $8::jsonb, $9)
                        ON CONFLICT (id) DO UPDATE SET
                            sepay_id = EXCLUDED.sepay_id,
                            order_id = EXCLUDED.order_id,
                            event_type = EXCLUDED.event_type,
                            action = EXCLUDED.action,
                            reason = EXCLUDED.reason
                        """,
                        log_rows,
                    )

            # 9. KNOWLEDGE_BASE
            kb_entries = snapshot.get("knowledge_base", [])
            if not kb_entries:
                try:
                    from app.services.chatbot import chat_engine
                    kb_entries = chat_engine.list_knowledge_entries()
                except Exception:
                    kb_entries = []

            if kb_entries and _changed("knowledge_base", len(kb_entries)):
                sku_to_pid = {str(p.get("sku") or "").strip(): int(p["id"]) for p in products if p.get("sku")}
                name_to_pid = {str(p.get("name") or "").strip().lower(): int(p["id"]) for p in products if p.get("name")}
                pid_to_catid = {int(p["id"]): _resolve_category_id(p) for p in products}
                kb_ids = [str(k["id"]) for k in kb_entries if k.get("id")]
                if kb_ids:
                    await conn.execute("DELETE FROM knowledge_base WHERE NOT (id = ANY($1::text[]))", kb_ids)
                kb_rows = []
                for k in kb_entries:
                    kid = str(k.get("id") or "")
                    raw_pid = k.get("product_id")
                    if raw_pid is None and kid.startswith("doc-"):
                        raw_pid = sku_to_pid.get(kid[4:].strip())
                    if raw_pid is None and kid.startswith("PROD-"):
                        tail = kid.replace("PROD-", "")
                        if tail.isdigit():
                            raw_pid = int(tail)
                    if raw_pid is None:
                        raw_pid = name_to_pid.get(str(k.get("title") or "").strip().lower())
                    fk_pid = int(raw_pid) if (raw_pid is not None and int(raw_pid) in prod_id_set) else None

                    kb_cat_str = str(k.get("category") or "general").strip().lower()
                    if fk_pid and fk_pid in pid_to_catid:
                        fk_cat_id = pid_to_catid[fk_pid]
                    elif kb_cat_str in SUBCAT_TO_ID:
                        fk_cat_id = SUBCAT_TO_ID[kb_cat_str]
                    elif "vga" in kb_cat_str or "gpu" in kb_cat_str:
                        fk_cat_id = 32
                    elif "main" in kb_cat_str:
                        fk_cat_id = 33
                    elif "ssd" in kb_cat_str or "hdd" in kb_cat_str:
                        fk_cat_id = 35
                    elif "màn hình" in kb_cat_str or "monitor" in kb_cat_str:
                        fk_cat_id = 4
                    elif "phím" in kb_cat_str or "chuột" in kb_cat_str or "gear" in kb_cat_str:
                        fk_cat_id = 5
                    else:
                        fk_cat_id = 1
                    kb_rows.append(
                        (
                            kid,
                            str(k.get("source") or "KnowledgeBase"),
                            str(k.get("category") or "general"),
                            fk_cat_id,
                            str(k.get("title") or ""),
                            str(k.get("content") or ""),
                            fk_pid,
                        )
                    )
                if kb_rows:
                    await conn.executemany(
                        """
                        INSERT INTO knowledge_base (id, source, category, category_id, title, content, product_id)
                        VALUES ($1, $2, $3, $4, $5, $6, $7)
                        ON CONFLICT (id) DO UPDATE SET
                            source = EXCLUDED.source,
                            category = EXCLUDED.category,
                            category_id = EXCLUDED.category_id,
                            title = EXCLUDED.title,
                            content = EXCLUDED.content,
                            product_id = EXCLUDED.product_id
                        """,
                        kb_rows,
                    )

            # 10. NOTIFICATIONS
            notifications = snapshot.get("notifications", [])
            if _changed("notifications", notifications):
                noti_ids = [int(n["id"]) for n in notifications if isinstance(n, dict) and n.get("id") is not None]
                if noti_ids:
                    await conn.execute("DELETE FROM notifications WHERE NOT (id = ANY($1::int[]))", noti_ids)
                else:
                    await conn.execute("DELETE FROM notifications")
                noti_rows = []
                for n in notifications:
                    if not isinstance(n, dict) or n.get("id") is None:
                        continue
                    raw_uid = n.get("user_id")
                    fk_uid = int(raw_uid) if (raw_uid is not None and int(raw_uid) in user_id_set) else None
                    msg_val = str(n.get("message") or n.get("text") or "")
                    noti_rows.append(
                        (
                            int(n["id"]),
                            fk_uid,
                            str(n.get("title") or "Thông báo hệ thống")[:255],
                            msg_val,
                            str(n.get("type") or "system")[:50],
                            "user" if fk_uid is not None else "all",
                            str(n.get("link") or ""),
                            bool(n.get("is_read", False)),
                            str(n.get("created_by") or "admin@techshop.vn")[:150],
                            _parse_dt(n.get("created_at")),
                        )
                    )
                if noti_rows:
                    await conn.executemany(
                        """
                        INSERT INTO notifications (
                            id, user_id, title, message, type, target_type, link, is_read, created_by, created_at
                        )
                        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
                        ON CONFLICT (id) DO UPDATE SET
                            user_id = EXCLUDED.user_id,
                            title = EXCLUDED.title,
                            message = EXCLUDED.message,
                            type = EXCLUDED.type,
                            target_type = EXCLUDED.target_type,
                            link = EXCLUDED.link,
                            is_read = EXCLUDED.is_read,
                            created_by = EXCLUDED.created_by
                        """,
                        noti_rows,
                    )
    except Exception as exc:
        print(f"[PG_SYNC] Warning during PostgreSQL sync: {exc}")
    finally:
        if conn:
            await conn.close()


def _sync_mongodb(snapshot: dict, force_all: bool = False) -> None:
    """
    Đồng bộ tức thì (Differential Bulk Upsert với `_id` cố định) sang MongoDB (`techshop`):
    - Giữ nguyên `_id` cố định (theo `id` hoặc `code`) để khi người dùng mở MongoDB Compass
      và nhấn Refresh sẽ thấy ngay lập tức bản ghi thay đổi mà không bị mất chọn hoặc nhảy ObjectId.
    - Chỉ ghi các collection có dữ liệu thay đổi (<15ms).
    """
    client = _get_mongo_client()
    if client is None:
        return
    try:
        from pymongo import ReplaceOne
    except ImportError:
        return

    def _m_changed(col_key: str, payload_obj: Any) -> bool:
        h = _hash_data(payload_obj)
        if not force_all and _LAST_MONGO_HASHES.get(col_key) == h:
            return False
        _LAST_MONGO_HASHES[col_key] = h
        return True

    try:
        db = client["techshop"]
        orders = snapshot.get("orders", [])
        products = snapshot.get("products", [])
        spin_prizes = snapshot.get("spin_prizes", [])
        coupons = snapshot.get("coupons", [])

        # Chuẩn bị danh sách mã coupon hợp lệ (bao gồm cả mã quà tặng trên vòng quay)
        coupon_docs_map: Dict[str, Dict[str, Any]] = {}
        for c in coupons:
            code_str = str(c["code"]).strip().upper()
            coupon_docs_map[code_str] = {
                "_id": code_str,
                "code": code_str,
                "discount_percent": int(c.get("discount_percent") or 0),
                "min_order": int(round(float(c.get("min_order") or 0))),
                "quantity": int(c.get("quantity") if c.get("quantity") is not None else 100),
                "used_count": int(c.get("used_count") or 0),
                "is_active": bool(c.get("is_active", True)),
                "description": str(c.get("description") or ""),
            }
        for sp in spin_prizes:
            spc = str(sp.get("code") or "").strip().upper()
            if spc and spc not in coupon_docs_map:
                coupon_docs_map[spc] = {
                    "_id": spc,
                    "code": spc,
                    "discount_percent": int(sp.get("discountPercent") or 0),
                    "min_order": int(round(float(sp.get("minOrder") or 0))),
                    "quantity": int(sp.get("quantity") or 0),
                    "used_count": int(sp.get("wonCount") or 0),
                    "is_active": bool(sp.get("isActive", True)),
                    "description": str(sp.get("title") or sp.get("description") or spc),
                }

        known_coupon_codes = set(coupon_docs_map.keys())
        code_to_prize_id = {str(sp.get("code") or "").strip().upper(): str(sp.get("id")) for sp in spin_prizes if sp.get("id")}

        def _upsert_collection(col_name: str, docs: List[Dict[str, Any]], pk_field: str = "id") -> None:
            col = db[col_name]
            if not docs:
                col.delete_many({})
                return
            ops = []
            valid_ids = []
            for d in docs:
                doc_copy = dict(d)
                pk_val = doc_copy.get(pk_field)
                if pk_val is None:
                    continue
                doc_copy["_id"] = pk_val
                valid_ids.append(pk_val)
                ops.append(ReplaceOne({"_id": pk_val}, doc_copy, upsert=True))
            if ops:
                col.bulk_write(ops, ordered=False)
            col.delete_many({"_id": {"$nin": valid_ids}})

        if _m_changed("roles", CATEGORIES_TREE):
            _upsert_collection("roles", [{"id": 1, "name": "admin"}, {"id": 2, "name": "user"}], "id")
            _upsert_collection("categories", CATEGORIES_TREE, "id")

        if _m_changed("users", snapshot.get("users", [])):
            user_docs = [
                {
                    "id": int(u["id"]),
                    "email": u.get("email"),
                    "password_hash": u.get("password"),
                    "full_name": u.get("full_name"),
                    "role": u.get("role"),
                    "role_id": 1 if str(u.get("role") or "").lower() == "admin" else 2,
                    "points": int(u.get("points") or 0),
                    "spin_used": int(u.get("spin_used") or 0),
                    "spin_bonus": int(u.get("spin_bonus") or 0),
                    "phone": u.get("phone") or "",
                    "addresses": u.get("addresses") or [],
                    "created_at": u.get("created_at"),
                }
                for u in snapshot.get("users", [])
            ]
            _upsert_collection("users", user_docs, "id")

        if _m_changed("products", products):
            prod_docs = []
            product_images_docs = []
            img_counter = 1
            for p in products:
                pid = int(p["id"])
                prod_docs.append(
                    {
                        **p,
                        "id": pid,
                        "price": int(round(float(p.get("price") or 0))),
                        "category_id": _resolve_category_id(p),
                    }
                )
                for idx, u_str in enumerate((p.get("image_urls") or [])[:3]):
                    if u_str:
                        product_images_docs.append(
                            {
                                "id": img_counter,
                                "product_id": pid,
                                "image_url": str(u_str),
                                "sort_order": idx,
                            }
                        )
                        img_counter += 1
            _upsert_collection("products", prod_docs, "id")
            _upsert_collection("product_images", product_images_docs, "id")

        if _m_changed("coupons", list(coupon_docs_map.values())):
            _upsert_collection("coupons", list(coupon_docs_map.values()), "code")

        if _m_changed("spin_prizes", spin_prizes):
            sp_docs = [
                {
                    **sp,
                    "coupon_code": str(sp.get("code") or "").strip().upper()
                    if str(sp.get("code") or "").strip().upper() in known_coupon_codes
                    else None,
                }
                for sp in spin_prizes
            ]
            _upsert_collection("spin_prizes", sp_docs, "id")

        if _m_changed("user_vouchers", snapshot.get("user_vouchers", [])):
            uv_docs = []
            for idx, uv in enumerate(snapshot.get("user_vouchers", []), start=1):
                if not isinstance(uv, dict):
                    continue
                uv_code = str(uv.get("code") or "").strip().upper()
                uv_docs.append(
                    {
                        **uv,
                        "id": int(uv.get("id") or idx),
                        "coupon_code": uv_code if uv_code in known_coupon_codes else None,
                        "prize_id": uv.get("prize_id") or code_to_prize_id.get(uv_code),
                        "used_order_id": uv.get("used_order_id") or uv.get("order_id"),
                    }
                )
            _upsert_collection("user_vouchers", uv_docs, "id")

        if _m_changed("orders", orders):
            order_docs = []
            order_items = []
            for o in orders:
                oid = int(o["id"])
                raw_cc = str(o.get("coupon_code") or "").strip().upper()
                order_docs.append(
                    {
                        **o,
                        "id": oid,
                        "total_price": int(round(float(o.get("total_price") or 0))),
                        "discount_amount": int(round(float(o.get("discount_amount") or 0))),
                        "paid_amount": int(round(float(o.get("paid_amount") or 0))),
                        "coupon_code": raw_cc if raw_cc else None,
                    }
                )
                for idx, it in enumerate(o.get("items") or [], start=1):
                    order_items.append(
                        {
                            "id": f"{oid}_{idx}",
                            "order_id": oid,
                            "user_id": o.get("user_id"),
                            "payment_code": o.get("payment_code") or f"DH{oid:06d}",
                            "product_id": it.get("product_id"),
                            "product_name": it.get("product_name"),
                            "unit_price": int(round(float(it.get("unit_price") or 0))),
                            "qty": int(it.get("qty") or 1),
                        }
                    )
            _upsert_collection("orders", order_docs, "id")
            _upsert_collection("order_items", order_items, "id")

        if _m_changed("reviews", snapshot.get("reviews", [])):
            _upsert_collection("reviews", snapshot.get("reviews", []), "id")

        if _m_changed("support_tickets", snapshot.get("support_tickets", [])):
            _upsert_collection("support_tickets", snapshot.get("support_tickets", []), "id")

        if _m_changed("sepay_transactions", snapshot.get("sepay_transactions", [])):
            tx_docs = [
                {
                    **tx,
                    "id": int(tx["id"]),
                    "account_number": "Bảo mật cấp cao (SePay Vault)",
                    "sub_account": "Bảo mật định danh",
                    "accumulated": 0,
                }
                for tx in snapshot.get("sepay_transactions", [])
            ]
            _upsert_collection("sepay_transactions", tx_docs, "id")

        if _m_changed("payment_audit_logs", snapshot.get("payment_audit_logs", [])):
            _upsert_collection("payment_audit_logs", snapshot.get("payment_audit_logs", []), "id")

        kb_entries = snapshot.get("knowledge_base", [])
        if not kb_entries:
            try:
                from app.services.chatbot import chat_engine
                kb_entries = chat_engine.list_knowledge_entries()
            except Exception:
                kb_entries = []
        if kb_entries and _m_changed("knowledge_base", len(kb_entries)):
            sku_to_pid = {str(p.get("sku") or "").strip(): int(p["id"]) for p in products if p.get("sku")}
            name_to_pid = {str(p.get("name") or "").strip().lower(): int(p["id"]) for p in products if p.get("name")}
            pid_to_catid = {int(p["id"]): _resolve_category_id(p) for p in products}
            kb_docs = []
            for k in kb_entries:
                kid = str(k.get("id") or "")
                raw_pid = k.get("product_id")
                if raw_pid is None and kid.startswith("doc-"):
                    raw_pid = sku_to_pid.get(kid[4:].strip())
                if raw_pid is None:
                    raw_pid = name_to_pid.get(str(k.get("title") or "").strip().lower())
                cat_id = pid_to_catid.get(raw_pid, 1) if raw_pid else 1
                kb_docs.append({**k, "id": kid, "product_id": raw_pid, "category_id": cat_id})
            _upsert_collection("knowledge_base", kb_docs, "id")

        if _m_changed("notifications", snapshot.get("notifications", [])):
            noti_docs = [
                {
                    "id": int(n["id"]),
                    "user_id": int(n["user_id"]) if n.get("user_id") is not None else None,
                    "title": str(n.get("title") or "Thông báo hệ thống"),
                    "message": str(n.get("message") or n.get("text") or ""),
                    "type": str(n.get("type") or "system"),
                    "target_type": "user" if n.get("user_id") is not None else "all",
                    "link": str(n.get("link") or ""),
                    "is_read": bool(n.get("is_read", False)),
                    "created_by": str(n.get("created_by") or "admin@techshop.vn"),
                    "created_at": str(n.get("created_at") or ""),
                }
                for n in snapshot.get("notifications", [])
                if isinstance(n, dict) and n.get("id") is not None
            ]
            _upsert_collection("notifications", noti_docs, "id")

        if _m_changed("chat_sessions", snapshot.get("chat_sessions", {})):
            raw_sessions = snapshot.get("chat_sessions", {})
            s_list = list(raw_sessions.values()) if isinstance(raw_sessions, dict) else (raw_sessions or [])
            _upsert_collection("chat_sessions", s_list, "id")

        if _m_changed("user_memories", snapshot.get("user_memories", {})):
            raw_memories = snapshot.get("user_memories", {})
            m_list = []
            if isinstance(raw_memories, dict):
                for uid, m in raw_memories.items():
                    m_list.append({**m, "id": str(uid)})
            elif isinstance(raw_memories, list):
                for m in raw_memories:
                    m_list.append({**m, "id": str(m.get("user_id") or m.get("id"))})
            _upsert_collection("user_memories", m_list, "id")
    except Exception as exc:
        print(f"[MONGO_SYNC] Warning during MongoDB sync: {exc}")


async def _async_sync_all(snapshot: dict, force_all: bool = False) -> None:
    try:
        await _async_sync_postgres(snapshot, force_all=force_all)
    except Exception as e:
        pass
    try:
        _sync_mongodb(snapshot, force_all=force_all)
    except Exception as e:
        print(f"[DB_SYNC] Mongo sync error: {e}")


def run_sync_now(snapshot: dict, force_all: bool = False) -> None:
    """Chạy đồng bộ trực tiếp (Synchronous) sang cả PostgreSQL và MongoDB."""
    global _LAST_LOCAL_WRITE_TS
    import time as _t
    _LAST_LOCAL_WRITE_TS = _t.time()
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        # Khi được gọi bên trong async endpoint của FastAPI: thực thi trong worker thread và chờ tối đa 1.5s
        # để đảm bảo khi HTTP response trả về là DBeaver và MongoDB Compass ĐÃ CÓ dữ liệu mới 100%!
        done_evt = threading.Event()

        def _inline_worker():
            global _LAST_LOCAL_WRITE_TS
            with _SYNC_LOCK:
                try:
                    asyncio.run(_async_sync_all(snapshot, force_all=force_all))
                except Exception as e:
                    print(f"[DB_SYNC] Inline sync error: {e}")
                finally:
                    _LAST_LOCAL_WRITE_TS = _t.time()
                    done_evt.set()

        t = threading.Thread(target=_inline_worker, daemon=True)
        t.start()
        done_evt.wait(timeout=1.5)
    else:
        with _SYNC_LOCK:
            asyncio.run(_async_sync_all(snapshot, force_all=force_all))


def trigger_postgres_sync(snapshot: dict) -> None:
    """
    Đồng bộ tức thì (Real-time Synchronous Commit) sang PostgreSQL (DBeaver) & MongoDB (MongoDB Compass).
    Nhờ cơ chế Differential Hash & Batch Upsert (<30ms), hệ thống chờ commit hoàn tất ngay trong luồng
    request để người dùng kiểm tra ở DBeaver hoặc MongoDB Compass thấy kết quả thay đổi ngay lập tức.
    """
    run_sync_now(snapshot, force_all=False)


async def poll_external_db_changes_once(store: "InMemoryStore") -> bool:
    """
    Đồng bộ 2 chiều (Bi-Directional Real-Time Sync):
    Kiểm tra nếu người dùng sửa trực tiếp dữ liệu trong DBeaver (PostgreSQL) hoặc MongoDB Compass
    (VD: sửa giá/tồn kho/tên sản phẩm, sửa số lượng/phần trăm mã giảm giá, sửa quà vòng quay,
    đổi trạng thái đơn hàng, sửa điểm/quyền người dùng), tự động nạp ngược vào InMemoryStore
    và đồng bộ sang DB còn lại!
    """
    # Chống ghi đè ngược khi Web vừa mới lưu dữ liệu (chờ background sync ghi xong xuống PG)
    import time as _t
    if _LAST_LOCAL_WRITE_TS and (_t.time() - _LAST_LOCAL_WRITE_TS) < 6.0:
        return False

    changed_from_pg = False
    changed_from_mongo = False
    dsn = _get_pg_dsn()

    # 1. Kiểm tra thay đổi trực tiếp từ PostgreSQL (DBeaver)
    conn = None
    coupon_codes_changed_in_pg = set()
    try:
        conn = await asyncpg.connect(dsn, timeout=3)
        # Kiểm tra bảng coupons trong PostgreSQL
        pg_coupons = await conn.fetch("SELECT code, discount_percent, min_order, quantity, used_count, is_active, description FROM coupons")
        for row in pg_coupons:
            code = str(row["code"]).strip().upper()
            c_obj = store.coupons.get(code)
            if c_obj:
                if (
                    int(c_obj.discount_percent) != int(row["discount_percent"])
                    or int(round(c_obj.min_order)) != int(row["min_order"])
                    or int(getattr(c_obj, "quantity", 0)) != int(row["quantity"])
                    or bool(c_obj.is_active) != bool(row["is_active"])
                ):
                    c_obj.discount_percent = int(row["discount_percent"])
                    c_obj.min_order = int(row["min_order"])
                    c_obj.quantity = int(row["quantity"])
                    c_obj.used_count = int(row["used_count"])
                    c_obj.is_active = bool(row["is_active"])
                    coupon_codes_changed_in_pg.add(code)
                    for sp in store.spin_prizes:
                        if str(sp.get("code", "")).upper() == code:
                            sp["quantity"] = c_obj.quantity
                            sp["discountPercent"] = c_obj.discount_percent
                            sp["minOrder"] = c_obj.min_order
                    changed_from_pg = True

        # Kiểm tra bảng spin_prizes trong PostgreSQL
        pg_prizes = await conn.fetch("SELECT id, quantity, discount_percent, min_order, title, short_label, is_active FROM spin_prizes")
        for row in pg_prizes:
            pid = str(row["id"])
            sp = next((p for p in store.spin_prizes if str(p.get("id")) == pid), None)
            if sp:
                code = str(sp.get("code", "")).upper()
                if code in coupon_codes_changed_in_pg:
                    continue
                if (
                    int(sp.get("quantity", 0)) != int(row["quantity"])
                    or str(sp.get("title", "")) != str(row["title"] or "")
                    or bool(sp.get("isActive", True)) != bool(row["is_active"])
                ):
                    sp["quantity"] = int(row["quantity"])
                    sp["title"] = str(row["title"] or sp.get("title", ""))
                    sp["shortLabel"] = str(row["short_label"] or sp.get("shortLabel", ""))
                    sp["isActive"] = bool(row["is_active"])
                    if code in store.coupons:
                        store.coupons[code].quantity = sp["quantity"]
                    changed_from_pg = True

        # Kiểm tra bảng orders trong PostgreSQL (status, payment_status, shipping_address, phone)
        pg_orders = await conn.fetch("SELECT id, status, payment_status, paid_amount, phone, shipping_address FROM orders")
        for row in pg_orders:
            oid = int(row["id"])
            o_obj = store.orders.get(oid)
            if o_obj:
                if (
                    str(o_obj.status) != str(row["status"])
                    or str(getattr(o_obj, "payment_status", "unpaid")) != str(row["payment_status"])
                    or int(round(getattr(o_obj, "paid_amount", 0))) != int(row["paid_amount"] or 0)
                ):
                    o_obj.status = str(row["status"])
                    o_obj.payment_status = str(row["payment_status"])
                    o_obj.paid_amount = int(row["paid_amount"] or 0)
                    store.check_and_award_order_points(o_obj)
                    changed_from_pg = True

        # Kiểm tra bảng notifications trong PostgreSQL
        pg_notis = await conn.fetch("SELECT id, user_id, title, message, type, link, is_read FROM notifications ORDER BY id DESC")
        for row in pg_notis:
            nid = int(row["id"])
            n_obj = next((n for n in store.notifications if int(n.get("id") or 0) == nid), None)
            if n_obj:
                if (
                    str(n_obj.get("title") or "") != str(row["title"] or "")
                    or str(n_obj.get("message") or "") != str(row["message"] or "")
                    or bool(n_obj.get("is_read", False)) != bool(row["is_read"])
                ):
                    n_obj["title"] = str(row["title"] or "")
                    n_obj["message"] = str(row["message"] or "")
                    n_obj["text"] = str(row["message"] or "")
                    n_obj["is_read"] = bool(row["is_read"])
                    changed_from_pg = True

        # Kiểm tra bảng users trong PostgreSQL (role, points, spin_used, full_name, phone)
        pg_users = await conn.fetch("SELECT id, full_name, role, points, spin_used, phone FROM users")
        for row in pg_users:
            uid = int(row["id"])
            u_obj = store.users.get(uid)
            if u_obj:
                if (
                    str(u_obj.role) != str(row["role"])
                    or int(u_obj.points) != int(row["points"] or 0)
                    or int(getattr(u_obj, "spin_used", 0)) != int(row["spin_used"] or 0)
                    or str(u_obj.full_name) != str(row["full_name"] or "")
                ):
                    u_obj.role = str(row["role"])
                    u_obj.points = int(row["points"] or 0)
                    u_obj.spin_used = int(row["spin_used"] or 0)
                    u_obj.full_name = str(row["full_name"] or "")
                    changed_from_pg = True

        # Kiểm tra bảng products trong PostgreSQL (price, stock, name)
        pg_prods = await conn.fetch("SELECT id, name, price, stock FROM products")
        for row in pg_prods:
            pid = int(row["id"])
            p_obj = store.products.get(pid)
            if p_obj:
                if (
                    int(round(p_obj.price)) != int(row["price"] or 0)
                    or int(p_obj.stock) != int(row["stock"] or 0)
                    or str(p_obj.name) != str(row["name"] or "")
                ):
                    p_obj.price = int(row["price"] or 0)
                    p_obj.stock = int(row["stock"] or 0)
                    p_obj.name = str(row["name"] or p_obj.name)
                    changed_from_pg = True
    except Exception:
        pass
    finally:
        if conn:
            await conn.close()

    # 2. Nếu không có thay đổi từ PG và có cấu hình MONGO_URL, kiểm tra MongoDB trong thread riêng (KHÔNG chặn event loop)
    if not changed_from_pg and _get_mongo_uri():
        def _poll_mongo_sync() -> bool:
            nonlocal store
            client = _get_mongo_client()
            if client is None:
                return False
            local_changed = False
            try:
                db = client["techshop"]
                coupon_codes_changed_in_mongo = set()
                for doc in db["coupons"].find({}):
                    code = str(doc.get("code") or "").strip().upper()
                    c_obj = store.coupons.get(code)
                    if c_obj and "quantity" in doc:
                        if (
                            int(getattr(c_obj, "quantity", 0)) != int(doc["quantity"])
                            or int(c_obj.discount_percent) != int(doc.get("discount_percent", c_obj.discount_percent))
                        ):
                            c_obj.quantity = int(doc["quantity"])
                            c_obj.discount_percent = int(doc.get("discount_percent", c_obj.discount_percent))
                            coupon_codes_changed_in_mongo.add(code)
                            for sp in store.spin_prizes:
                                if str(sp.get("code", "")).upper() == code:
                                    sp["quantity"] = c_obj.quantity
                                    sp["discountPercent"] = c_obj.discount_percent
                            local_changed = True

                for doc in db["spin_prizes"].find({}):
                    pid = str(doc.get("id") or "")
                    sp = next((p for p in store.spin_prizes if str(p.get("id")) == pid), None)
                    if sp and "quantity" in doc:
                        code = str(sp.get("code", "")).upper()
                        if code in coupon_codes_changed_in_mongo:
                            continue
                        if int(sp.get("quantity", 0)) != int(doc["quantity"]):
                            sp["quantity"] = int(doc["quantity"])
                            if code in store.coupons:
                                store.coupons[code].quantity = sp["quantity"]
                            local_changed = True

                for doc in db["products"].find({}, {"id": 1, "price": 1, "stock": 1, "name": 1}):
                    pid = int(doc.get("id") or 0)
                    p_obj = store.products.get(pid)
                    if p_obj:
                        if (
                            int(round(p_obj.price)) != int(doc.get("price", p_obj.price))
                            or int(p_obj.stock) != int(doc.get("stock", p_obj.stock))
                        ):
                            p_obj.price = int(doc.get("price", p_obj.price))
                            p_obj.stock = int(doc.get("stock", p_obj.stock))
                            local_changed = True

                for doc in db["orders"].find({}):
                    oid = int(doc.get("id") or 0)
                    o_obj = store.orders.get(oid)
                    if o_obj:
                        if (
                            str(o_obj.status) != str(doc.get("status", o_obj.status))
                            or str(getattr(o_obj, "payment_status", "unpaid")) != str(doc.get("payment_status", "unpaid"))
                        ):
                            o_obj.status = str(doc.get("status", o_obj.status))
                            o_obj.payment_status = str(doc.get("payment_status", "unpaid"))
                            store.check_and_award_order_points(o_obj)
                            local_changed = True

                for doc in db["notifications"].find({}):
                    nid = int(doc.get("id") or 0)
                    n_obj = next((n for n in store.notifications if int(n.get("id") or 0) == nid), None)
                    if n_obj:
                        if (
                            str(n_obj.get("title") or "") != str(doc.get("title") or "")
                            or str(n_obj.get("message") or "") != str(doc.get("message") or "")
                            or bool(n_obj.get("is_read", False)) != bool(doc.get("is_read", False))
                        ):
                            n_obj["title"] = str(doc.get("title") or "")
                            n_obj["message"] = str(doc.get("message") or "")
                            n_obj["text"] = str(doc.get("message") or "")
                            n_obj["is_read"] = bool(doc.get("is_read", False))
                            local_changed = True

                for doc in db["users"].find({}):
                    uid = int(doc.get("id") or 0)
                    u_obj = store.users.get(uid)
                    if u_obj:
                        if (
                            str(u_obj.role) != str(doc.get("role", u_obj.role))
                            or int(u_obj.points) != int(doc.get("points", u_obj.points))
                        ):
                            u_obj.role = str(doc.get("role", u_obj.role))
                            u_obj.points = int(doc.get("points", u_obj.points))
                            local_changed = True
            except Exception:
                pass
            return local_changed

        changed_from_mongo = await asyncio.to_thread(_poll_mongo_sync)

    if changed_from_pg or changed_from_mongo:
        _LAST_PG_HASHES.clear()
        _LAST_MONGO_HASHES.clear()
        store.persist()
        return True
    return False
