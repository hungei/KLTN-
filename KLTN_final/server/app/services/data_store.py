from __future__ import annotations

import difflib
import hashlib
import hmac
import json
import itertools
import os
import re
import secrets
import threading
import unicodedata
from dataclasses import dataclass, field, fields
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional
from app.core.paths import get_repo_root

_PBKDF2_ITERATIONS = 200_000


def hash_password(password: str) -> str:
    """Hash password using PBKDF2-HMAC-SHA256 with a unique 16-byte random salt."""
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), _PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${_PBKDF2_ITERATIONS}${salt}${dk.hex()}"


def verify_password(password: str, hashed: str) -> bool:
    """Verify password with constant-time comparison; supports PBKDF2-SHA256 and legacy SHA-256 hashes."""
    if not hashed:
        return False
    if hashed.startswith("pbkdf2_sha256$"):
        try:
            _, iter_str, salt, expected_hex = hashed.split("$", 3)
            dk = hashlib.pbkdf2_hmac(
                "sha256", password.encode("utf-8"), salt.encode("utf-8"), int(iter_str)
            )
            return hmac.compare_digest(dk.hex(), expected_hex)
        except Exception:
            return False
    # Backward compatibility for existing legacy accounts stored before migration
    legacy = hashlib.sha256(f"laptopai_salt_{password}_2026".encode("utf-8")).hexdigest()
    return hmac.compare_digest(legacy, hashed)


@dataclass
class User:
    id: int
    email: str
    password: str  # hashed
    full_name: str
    role: str
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    points: int = 0
    addresses: List[str] = field(default_factory=list)
    phone: str = ""
    spin_used: int = 0
    spin_bonus: int = 0


@dataclass
class Product:
    id: int
    name: str
    sku: str
    price: float
    category: str
    stock: int
    description: str
    product_type: str = "component"
    component_type: str | None = None
    technical_attributes: Dict[str, Any] = field(default_factory=dict)
    estimated_wattage: int = 0
    image_urls: List[str] = field(default_factory=list)
    source_url: str | None = None
    source: str | None = None


@dataclass
class OrderItem:
    product_id: int
    qty: int
    product_name: str = ""
    unit_price: float = 0.0


@dataclass
class Order:
    id: int
    user_id: int
    phone: str
    shipping_address: str
    items: List[OrderItem] = field(default_factory=list)
    status: str = "pending"
    total_price: float = 0.0
    payment_method: str = 'cod'
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    note: str = ''
    coupon_code: str = ''
    discount_amount: float = 0.0
    points_used: int = 0
    points_earned: int = 0
    payment_code: str = ''
    payment_status: str = 'unpaid'  # unpaid | paid | partially_paid | review_required | failed
    paid_amount: float = 0.0
    paid_at: str = ''


@dataclass
class SepayTransaction:
    id: int
    sepay_id: int
    gateway: str
    transaction_date: str
    account_number: str
    sub_account: str = ""
    transfer_type: str = "in"
    transfer_amount: float = 0.0
    accumulated: float = 0.0
    code: str = ""
    content: str = ""
    reference_code: str = ""
    description: str = ""
    order_id: Optional[int] = None
    payment_code: str = ""
    required_amount: float = 0.0
    received_amount: float = 0.0
    verification_status: str = "pending"
    status_note: str = ""
    raw_payload: Dict[str, Any] = field(default_factory=dict)
    resolved_by: str = ""
    resolved_at: str = ""
    resolution_note: str = ""
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class PaymentAuditLog:
    id: int
    event_type: str
    sepay_id: Optional[int]
    order_id: Optional[int]
    actor: str
    action: str
    reason: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class Review:
    id: int
    product_id: int
    user_id: int
    user_name: str
    rating: int  # 1-5
    comment: str
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class Coupon:
    code: str
    discount_percent: int  # e.g. 10 = 10%
    min_order: float = 0.0
    is_active: bool = True
    description: str = ''
    quantity: int = 100
    used_count: int = 0


@dataclass
class Promotion:
    id: int
    title: str
    subtitle: str = ""
    description: str = ""
    badge_text: str = "SIÊU ƯU ĐÃI"
    image_url: str = ""
    cta_text: str = "Săn Deal Ngay"
    cta_link: str = "/products"
    coupon_code: str = ""
    discount_percent: int = 0
    start_date: str = ""
    end_date: str = ""
    theme_class: str = "theme-fire"
    accent_color: str = "#f43f5e"
    is_active: bool = True
    sent_email_count: int = 0
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


PC_BUILD_COMPONENT_TYPES = {
    "cpu",
    "gpu",
    "motherboard",
    "ram",
    "storage",
    "psu",
    "case",
    "cooler",
    "cpu_cooler",
    "combo",
}

ACCESSORY_COMPONENT_TYPES = {
    "accessory",
    "keyboard",
    "mouse",
    "audio",
    "networking",
    "software",
}


def get_default_spin_prizes() -> List[Dict[str, Any]]:
    return [
        {
            "id": "PRIZE_NEWUSER",
            "type": "coupon",
            "code": "NEWUSER",
            "shortLabel": "VOUCHER 5%",
            "subLabel": "Mọi đơn 0đ",
            "title": "Voucher Tân Thủ Giảm 5% (Mã: NEWUSER)",
            "description": "Giảm ngay 5% cho mọi đơn hàng, không giới hạn giá trị tối thiểu.",
            "discountPercent": 5,
            "minOrder": 0,
            "points": 0,
            "quantity": 100,
            "color": "#2563eb",
            "isActive": True,
        },
        {
            "id": "PRIZE_GIFT_PAD",
            "type": "gift",
            "code": "GIFT-PADXXL",
            "shortLabel": "LÓT CHUỘT XXL",
            "subLabel": "Quà hiện vật",
            "title": "Quà Tặng: Lót Chuột Gaming RGB Size XXL (800×300mm)",
            "description": "Tặng kèm miễn phí 100% trong kiện hàng khi đặt mua Laptop, PC hoặc Gear.",
            "discountPercent": 0,
            "minOrder": 0,
            "points": 0,
            "quantity": 50,
            "color": "#059669",
            "isActive": True,
        },
        {
            "id": "PRIZE_LAPTOP10",
            "type": "coupon",
            "code": "LAPTOP10",
            "shortLabel": "GIẢM 10%",
            "subLabel": "Đơn từ 5Tr",
            "title": "Voucher Laptop & Màn Hình Giảm 10% (Mã: LAPTOP10)",
            "description": "Giảm 10% cho đơn hàng Laptop, PC hoặc Màn hình từ 5.000.000 ₫.",
            "discountPercent": 10,
            "minOrder": 5000000,
            "points": 0,
            "quantity": 80,
            "color": "#7c3aed",
            "isActive": True,
        },
        {
            "id": "PRIZE_POINTS50",
            "type": "points",
            "code": "PTS50",
            "shortLabel": "+50 ĐIỂM",
            "subLabel": "Trị giá 50.000₫",
            "title": "Thưởng +50 Điểm Tích Lũy (Trị giá 50.000 ₫)",
            "description": "Cộng trực tiếp 50 điểm vào tài khoản để trừ thẳng 50.000 ₫ khi thanh toán đơn hàng.",
            "discountPercent": 0,
            "minOrder": 0,
            "points": 50,
            "quantity": 120,
            "color": "#d97706",
            "isActive": True,
        },
        {
            "id": "PRIZE_GEAR15",
            "type": "coupon",
            "code": "GEAR15",
            "shortLabel": "GEAR -15%",
            "subLabel": "Đơn từ 1Tr",
            "title": "Voucher Gaming Gear & Linh Kiện Giảm 15% (Mã: GEAR15)",
            "description": "Giảm 15% cho đơn hàng Chuột, Bàn phím, Tai nghe, RAM, SSD từ 1.000.000 ₫.",
            "discountPercent": 15,
            "minOrder": 1000000,
            "points": 0,
            "quantity": 60,
            "color": "#e11d48",
            "isActive": True,
        },
        {
            "id": "PRIZE_GIFT_MX6",
            "type": "gift",
            "code": "GIFT-MX6KIT",
            "shortLabel": "KEO MX-6 + KIT",
            "subLabel": "Quà phụ kiện",
            "title": "Quà Tặng: Bộ Vệ Sinh 5-in-1 & Keo Tản Nhiệt Arctic MX-6",
            "description": "Bộ quà tặng bảo dưỡng tản nhiệt thực tế đính kèm trực tiếp vào phiếu xuất kho đơn hàng.",
            "discountPercent": 0,
            "minOrder": 0,
            "points": 0,
            "quantity": 45,
            "color": "#0d9488",
            "isActive": True,
        },
        {
            "id": "PRIZE_PCBUILD12",
            "type": "coupon",
            "code": "PCBUILD12",
            "shortLabel": "BUILD PC -12%",
            "subLabel": "Đơn từ 15Tr",
            "title": "Voucher Build PC 3D Trọn Bộ Giảm 12% (Mã: PCBUILD12)",
            "description": "Giảm 12% khi đặt mua cấu hình PC lắp ráp hoặc Laptop Gaming từ 15.000.000 ₫.",
            "discountPercent": 12,
            "minOrder": 15000000,
            "points": 0,
            "quantity": 40,
            "color": "#4f46e5",
            "isActive": True,
        },
        {
            "id": "PRIZE_SUMMER20",
            "type": "coupon",
            "code": "SUMMER20",
            "shortLabel": "SIÊU VOUCHER",
            "subLabel": "Giảm 20%",
            "title": "Siêu Voucher Flagship Giảm 20% (Mã: SUMMER20)",
            "description": "Giảm tới 20% cho đơn hàng từ 10.000.000 ₫ trên toàn hệ thống.",
            "discountPercent": 20,
            "minOrder": 10000000,
            "points": 0,
            "quantity": 25,
            "color": "#db2777",
            "isActive": True,
        },
    ]


@dataclass
class SupportTicket:
    id: int
    user_id: int
    user_name: str
    order_id: int
    subject: str
    message: str
    status: str = 'pending' # pending, resolved
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class PreOrder:
    id: int
    user_id: int
    product_id: int
    phone: str
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class StoreAppointment:
    id: int
    user_name: str
    phone: str
    store_location: str
    date: str
    time: str
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


class InMemoryStore:
    def __init__(self) -> None:
        self._user_id = itertools.count(1)
        self._order_id = itertools.count(1)
        self._product_id_counter = 0
        self._review_id = itertools.count(1)
        self._ticket_id = itertools.count(1)
        self._preorder_id = itertools.count(1)
        self._appointment_id = itertools.count(1)
        self._sepay_tx_id = itertools.count(1)
        self._payment_audit_id = itertools.count(1)
        self.users: Dict[int, User] = {}
        self.products: Dict[int, Product] = {}
        self.orders: Dict[int, Order] = {}
        self.reviews: Dict[int, Review] = {}
        self.coupons: Dict[str, Coupon] = {}
        self.support_tickets: Dict[int, SupportTicket] = {}
        self.preorders: Dict[int, PreOrder] = {}
        self.appointments: Dict[int, StoreAppointment] = {}
        self.sepay_transactions: Dict[int, SepayTransaction] = {}
        self.payment_audit_logs: List[PaymentAuditLog] = []
        self.subscribers: List[str] = []
        self.notifications: List[Dict[str, Any]] = []
        self.chat_sessions: Dict[str, Dict[str, Any]] = {}
        self.user_memories: Dict[int, Dict[str, Any]] = {}
        self.spin_config: Dict[str, Any] = {
            "max_spins_per_user": 3,
            "is_enabled": True,
            "title": "Vòng Quay May Mắn & Săn Voucher",
        }
        self.spin_prizes: List[Dict[str, Any]] = get_default_spin_prizes()
        self.user_vouchers: List[Dict[str, Any]] = []
        self.promotions: Dict[int, Promotion] = {}
        self._promotion_id = itertools.count(1)
        self._persist_lock = threading.RLock()
        if not self._load_from_disk():
            if not self._load_from_mongodb():
                self._seed()
        self._repair_and_normalize_store()
        self.persist()

    def _get_fallback_images_for_product(self, p: Product, category_pools: Dict[str, List[str]]) -> List[str]:
        """
        Đảm bảo 100% sản phẩm trong CSDL đều có liên kết ảnh thực tế hợp lệ (0 sản phẩm thiếu ảnh).
        """
        ct = (p.component_type or "").lower().strip()
        cat = (p.category or "").lower().strip()
        pt = (p.product_type or "").lower().strip()
        name_l = (p.name or "").lower()

        for key in (ct, cat, pt):
            if key and category_pools.get(key):
                pool = category_pools[key]
                return [pool[p.id % len(pool)]]

        if "combo" in name_l or cat == "combo":
            pool = category_pools.get("motherboard") or category_pools.get("cpu") or category_pools.get("pc") or []
            if pool:
                return [pool[p.id % len(pool)]]
        if "pc" in name_l or cat == "pc" or pt == "pc":
            pool = category_pools.get("case") or category_pools.get("pc") or category_pools.get("gpu") or []
            if pool:
                return [pool[p.id % len(pool)]]
        if "laptop" in name_l or cat == "laptop" or pt == "laptop":
            pool = category_pools.get("laptop") or []
            if pool:
                return [pool[p.id % len(pool)]]

        all_imgs = category_pools.get("_all") or ["/images/laptop/1_laptop_gaming_acer_nitro_v_15_anv15_41_r2up_1.jpg"]
        return [all_imgs[p.id % len(all_imgs)]]

    def _repair_and_normalize_store(self) -> None:
        """
        Chuẩn hóa toàn bộ dữ liệu trong CSDL:
        1. Làm tròn tất cả giá sản phẩm, tổng tiền đơn hàng, số tiền giao dịch SePay về số nguyên VND tròn (không còn số thập phân).
        2. Kiểm tra và sửa liên kết ảnh cho mọi sản phẩm đang bị trống `image_urls` để 100% sản phẩm có ảnh hiển thị.
        3. Đồng bộ thông tin SĐT & Địa chỉ nhận hàng từ các đơn hàng đã đặt vào hồ sơ `users` của khách hàng đó.
        """
        category_pools: Dict[str, List[str]] = {"_all": []}
        for p in self.products.values():
            valid_imgs = [img for img in (p.image_urls or []) if isinstance(img, str) and img.strip()]
            if valid_imgs:
                first_img = valid_imgs[0].strip()
                category_pools["_all"].append(first_img)
                for key in ((p.component_type or "").lower(), (p.category or "").lower(), (p.product_type or "").lower()):
                    if key:
                        category_pools.setdefault(key, [])
                        if first_img not in category_pools[key]:
                            category_pools[key].append(first_img)

        for p in self.products.values():
            p.price = int(round(float(p.price or 0)))
            valid_imgs = [img.strip() for img in (p.image_urls or []) if isinstance(img, str) and img.strip()]
            if not valid_imgs:
                p.image_urls = self._get_fallback_images_for_product(p, category_pools)
            else:
                p.image_urls = valid_imgs

            # Chuẩn hóa phân loại danh mục để 'linhkien' (Linh kiện Build PC) KHÔNG BAO GIỜ bị trộn lẫn với Màn hình hay Phụ kiện/Gear
            ct_low = (p.component_type or "").lower().strip()
            if ct_low == "cpu_cooler":
                p.component_type = "cooler"
                ct_low = "cooler"
            if ct_low in ACCESSORY_COMPONENT_TYPES:
                p.category = "accessory"
            elif ct_low == "monitor":
                p.category = "monitor"
            elif ct_low in PC_BUILD_COMPONENT_TYPES:
                p.category = "linhkien"

        default_coupons = [
            Coupon(code="NEWUSER", discount_percent=5, min_order=0, description="Voucher Tân Thủ: Giảm 5% cho mọi đơn hàng (Không giới hạn giá trị tối thiểu)"),
            Coupon(code="GEAR15", discount_percent=15, min_order=1000000, description="Voucher Gaming Gear & Linh Kiện: Giảm 15% cho đơn từ 1.000.000 ₫"),
            Coupon(code="VIP500K", discount_percent=8, min_order=3000000, description="Voucher Hội Viên Thân Thiết: Giảm 8% cho đơn nâng cấp từ 3.000.000 ₫"),
            Coupon(code="LAPTOP10", discount_percent=10, min_order=5000000, description="Voucher Laptop & Màn Hình: Giảm 10% cho đơn từ 5.000.000 ₫"),
            Coupon(code="PCBUILD12", discount_percent=12, min_order=15000000, description="Voucher Build PC 3D Trọn Bộ: Giảm 12% cho dàn PC từ 15.000.000 ₫"),
            Coupon(code="SUMMER20", discount_percent=20, min_order=10000000, description="Siêu Voucher Flagship & AI Workstation: Giảm 20% cho đơn từ 10.000.000 ₫"),
        ]
        for dc in default_coupons:
            if dc.code not in self.coupons:
                self.coupons[dc.code] = dc
            else:
                self.coupons[dc.code].min_order = int(round(float(self.coupons[dc.code].min_order or 0)))

        # Đồng bộ 100% các mã quà tặng / voucher trên Vòng quay may mắn vào Kho coupons để liên kết 8/8 FK
        code_to_prize_map: Dict[str, Dict[str, Any]] = {}
        title_to_prize_map: Dict[str, Dict[str, Any]] = {}
        for sp in self.spin_prizes:
            spc = str(sp.get("code") or "").strip().upper()
            if spc:
                code_to_prize_map[spc] = sp
                if sp.get("title"):
                    title_to_prize_map[str(sp["title"]).strip().lower()] = sp
                if spc not in self.coupons:
                    self.coupons[spc] = Coupon(
                        code=spc,
                        discount_percent=int(sp.get("discountPercent") or 0),
                        min_order=int(round(float(sp.get("minOrder") or 0))),
                        is_active=int(sp.get("quantity") or 0) > 0,
                        description=str(sp.get("title") or sp.get("description") or spc),
                        quantity=int(sp.get("quantity") or 50),
                        used_count=0,
                    )

        for c in self.coupons.values():
            c.min_order = int(round(float(c.min_order or 0)))

        # Đồng bộ đơn hàng: làm tròn tiền VND, tự động điền SĐT/địa chỉ vào hồ sơ KH & liên kết quà/voucher vào user_vouchers
        existing_uv_orders = {int(uv.get("used_order_id")) for uv in self.user_vouchers if isinstance(uv, dict) and uv.get("used_order_id")}
        for o in sorted(self.orders.values(), key=lambda x: x.id):
            o.total_price = int(round(float(o.total_price or 0)))
            o.discount_amount = int(round(float(getattr(o, "discount_amount", 0) or 0)))
            o.paid_amount = int(round(float(getattr(o, "paid_amount", 0) or 0)))
            for it in o.items:
                it.unit_price = int(round(float(it.unit_price or 0)))
            if not getattr(o, "payment_code", ""):
                o.payment_code = f"DH{int(o.id):06d}"

            # Tự động phát hiện quà tặng đính kèm trong note (VD: "[Quà tặng kèm: ...]") để gắn mã coupon_code và liên kết user_vouchers
            note_str = str(getattr(o, "note", "") or "")
            if not getattr(o, "coupon_code", "") and "[Quà tặng kèm:" in note_str:
                for p_title_low, sp_obj in title_to_prize_map.items():
                    if p_title_low in note_str.lower():
                        o.coupon_code = str(sp_obj.get("code") or "").strip().upper()
                        break

            cc_upper = str(getattr(o, "coupon_code", "") or "").strip().upper()
            if cc_upper and o.id not in existing_uv_orders:
                sp_match = code_to_prize_map.get(cc_upper)
                c_match = self.coupons.get(cc_upper)
                # Kiểm tra xem user đã có voucher chưa dùng trùng mã này không để gắn used_order_id
                matched_uv = next(
                    (
                        uv for uv in self.user_vouchers
                        if isinstance(uv, dict)
                        and uv.get("user_id") == o.user_id
                        and str(uv.get("code") or "").upper() == cc_upper
                        and not uv.get("used_order_id")
                    ),
                    None,
                )
                if matched_uv:
                    matched_uv["is_used"] = True
                    matched_uv["used_order_id"] = o.id
                    matched_uv["prize_id"] = matched_uv.get("prize_id") or (sp_match.get("id") if sp_match else None)
                    matched_uv["coupon_code"] = cc_upper
                else:
                    next_uv_id = max([int(u.get("id") or 0) for u in self.user_vouchers if isinstance(u, dict)] or [0]) + 1
                    self.user_vouchers.append(
                        {
                            "id": next_uv_id,
                            "user_id": o.user_id,
                            "prize_id": sp_match.get("id") if sp_match else None,
                            "coupon_code": cc_upper,
                            "code": cc_upper,
                            "type": sp_match.get("type", "coupon") if sp_match else "coupon",
                            "shortLabel": sp_match.get("shortLabel", cc_upper) if sp_match else cc_upper,
                            "title": (sp_match.get("title") if sp_match else (c_match.description if c_match else cc_upper)),
                            "description": (sp_match.get("description") if sp_match else (c_match.description if c_match else "")),
                            "discountPercent": int(c_match.discount_percent if c_match else 0),
                            "minOrder": int(round(float(c_match.min_order if c_match else 0))),
                            "points": 0,
                            "quantity": 1,
                            "is_used": True,
                            "used_order_id": o.id,
                            "won_at": o.created_at or datetime.now().isoformat(),
                        }
                    )
                existing_uv_orders.add(o.id)

            u = self.users.get(o.user_id)
            if u:
                if getattr(o, "phone", "") and not (u.phone or "").strip():
                    u.phone = o.phone.strip()
                if getattr(o, "shipping_address", ""):
                    addr = o.shipping_address.strip()
                    if not hasattr(u, "addresses") or u.addresses is None:
                        u.addresses = []
                    if addr and addr not in u.addresses:
                        u.addresses.insert(0, addr)

        for tx in self.sepay_transactions.values():
            tx.transfer_amount = int(round(float(tx.transfer_amount or 0)))
            tx.accumulated = 0
            tx.account_number = "Bảo mật cấp cao (SePay Vault)"
            tx.sub_account = "Bảo mật định danh"
            tx.required_amount = int(round(float(tx.required_amount or 0)))
            tx.received_amount = int(round(float(tx.received_amount or 0)))
            if isinstance(tx.raw_payload, dict):
                for sk in ("accountNumber", "account_number", "subAccount", "sub_account", "accumulated"):
                    if sk in tx.raw_payload:
                        tx.raw_payload[sk] = "Bảo mật cấp cao"

        if not self.promotions:
            self._seed_default_promotions()

        # Chuẩn hóa cấu trúc bảng notifications để đồng bộ 100% giữa Web, PostgreSQL (DBeaver) & MongoDB Compass
        normalized_notis: List[Dict[str, Any]] = []
        used_noti_ids = set()
        for idx, raw_n in enumerate(self.notifications or [], start=1):
            if not isinstance(raw_n, dict):
                continue
            nid = int(raw_n.get("id") or idx)
            while nid in used_noti_ids:
                nid += 1
            used_noti_ids.add(nid)
            uid_val = raw_n.get("user_id")
            uid_int = int(uid_val) if (uid_val is not None and str(uid_val).isdigit() and int(uid_val) in self.users) else None
            msg_str = str(raw_n.get("message") or raw_n.get("text") or "").strip()
            if not msg_str:
                continue
            title_str = str(raw_n.get("title") or "").strip()
            if not title_str:
                if "thanh toán" in msg_str.lower() or "đơn hàng" in msg_str.lower():
                    title_str = "Cập nhật đơn hàng & Thanh toán"
                elif "điểm" in msg_str.lower():
                    title_str = "Điểm thưởng tích lũy thành viên"
                elif "khuyến mãi" in msg_str.lower() or "voucher" in msg_str.lower() or "giảm" in msg_str.lower():
                    title_str = "Chương trình Khuyến mãi & Ưu đãi"
                else:
                    title_str = "Thông báo từ hệ thống TechShop"
            ntype = str(raw_n.get("type") or "").strip().lower()
            if ntype not in ("system", "promo", "order", "reward"):
                if "điểm" in msg_str.lower():
                    ntype = "reward"
                elif "đơn hàng" in msg_str.lower() or "thanh toán" in msg_str.lower():
                    ntype = "order"
                elif "voucher" in msg_str.lower() or "giảm" in msg_str.lower() or "khuyến mãi" in msg_str.lower():
                    ntype = "promo"
                else:
                    ntype = "system"
            normalized_notis.append({
                "id": nid,
                "user_id": uid_int,
                "title": title_str,
                "message": msg_str,
                "text": msg_str,
                "type": ntype,
                "target_type": "user" if uid_int is not None else "all",
                "link": str(raw_n.get("link") or ""),
                "is_read": bool(raw_n.get("is_read", False)),
                "created_by": str(raw_n.get("created_by") or "admin@techshop.vn"),
                "created_at": str(raw_n.get("created_at") or datetime.now().isoformat()),
            })
        if not normalized_notis:
            now_iso = datetime.now().isoformat()
            normalized_notis = [
                {
                    "id": 1,
                    "user_id": None,
                    "title": "Chào mừng bạn đến với TechShop / LaptopAI!",
                    "message": "Trải nghiệm ngay Phòng dựng PC 3D tương tác và Trợ lý AI Multi-Agent tư vấn cấu hình tối ưu.",
                    "text": "Trải nghiệm ngay Phòng dựng PC 3D tương tác và Trợ lý AI Multi-Agent tư vấn cấu hình tối ưu.",
                    "type": "system",
                    "target_type": "all",
                    "link": "/builder",
                    "is_read": False,
                    "created_by": "admin@techshop.vn",
                    "created_at": now_iso,
                },
                {
                    "id": 2,
                    "user_id": None,
                    "title": "Siêu Voucher SUMMER20 - Giảm 20%",
                    "message": "Nhập mã SUMMER20 giảm ngay 20% cho đơn hàng từ 10.000.000đ và tích điểm thưởng 10.000đ = 1 điểm khi hoàn tất đơn!",
                    "text": "Nhập mã SUMMER20 giảm ngay 20% cho đơn hàng từ 10.000.000đ và tích điểm thưởng 10.000đ = 1 điểm khi hoàn tất đơn!",
                    "type": "promo",
                    "target_type": "all",
                    "link": "/products",
                    "is_read": False,
                    "created_by": "admin@techshop.vn",
                    "created_at": now_iso,
                },
            ]
        self.notifications = sorted(normalized_notis, key=lambda x: int(x["id"]), reverse=True)

    @property
    def _storage_file(self) -> Path:
        override = os.environ.get("LAPTOPAI_STORE_FILE")
        if override:
            return Path(override)
        repo_root = get_repo_root()
        db_dir = repo_root / "database"
        db_dir.mkdir(parents=True, exist_ok=True)
        return db_dir / "runtime_store.json"

    @staticmethod
    def _filter_dc(cls_type, raw: Dict[str, Any]) -> Dict[str, Any]:
        valid = {f.name for f in fields(cls_type)}
        return {k: v for k, v in raw.items() if k in valid}

    def persist(self) -> None:
        with self._persist_lock:
            tmp_path = None
            try:
                data = {
                    "users": [u.__dict__ for u in self.users.values()],
                    "products": [p.__dict__ for p in self.products.values()],
                    "orders": [
                        {
                            **o.__dict__,
                            "items": [it.__dict__ for it in o.items]
                        }
                        for o in self.orders.values()
                    ],
                    "reviews": [r.__dict__ for r in self.reviews.values()],
                    "coupons": [c.__dict__ for c in self.coupons.values()],
                    "support_tickets": [t.__dict__ for t in self.support_tickets.values()],
                    "preorders": [po.__dict__ for po in self.preorders.values()],
                    "appointments": [apt.__dict__ for apt in self.appointments.values()],
                    "sepay_transactions": [tx.__dict__ for tx in self.sepay_transactions.values()],
                    "payment_audit_logs": [log.__dict__ for log in self.payment_audit_logs],
                    "subscribers": self.subscribers,
                    "notifications": self.notifications,
                    "chat_sessions": list(self.chat_sessions.values()),
                    "user_memories": self.user_memories,
                    "spin_config": self.spin_config,
                    "spin_prizes": self.spin_prizes,
                    "user_vouchers": self.user_vouchers,
                    "promotions": [p.__dict__ for p in self.promotions.values()],
                }
                # Atomic write: ghi file tạm -> flush + fsync -> os.replace() chống hỏng JSON khi tắt đột ngột
                target = self._storage_file
                tmp_path = target.with_name(f"{target.name}.tmp.{os.getpid()}.{threading.get_ident()}")
                with open(tmp_path, "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(tmp_path, target)
                tmp_path = None
                try:
                    from app.services.pg_sync import trigger_postgres_sync
                    trigger_postgres_sync(data)
                except Exception:
                    pass
            except Exception:
                if tmp_path is not None:
                    try:
                        if tmp_path.exists():
                            tmp_path.unlink()
                    except Exception:
                        pass

    def _hydrate_from_dict(self, data: Dict[str, Any]) -> bool:
        try:
            if not data or not data.get("users"):
                return False

            self.users = {
                int(u["id"]): User(**self._filter_dc(User, u))
                for u in data.get("users", [])
                if isinstance(u, dict) and u.get("id") is not None
            }
            self.products = {
                int(p["id"]): Product(**self._filter_dc(Product, p))
                for p in data.get("products", [])
                if isinstance(p, dict) and p.get("id") is not None
            }
            self.orders = {}
            for raw_o in data.get("orders", []):
                if not isinstance(raw_o, dict) or raw_o.get("id") is None:
                    continue
                o = dict(raw_o)
                raw_items = o.pop("items", []) or []
                items = [
                    OrderItem(**self._filter_dc(OrderItem, it))
                    for it in raw_items
                    if isinstance(it, dict)
                ]
                if not o.get("payment_code"):
                    o["payment_code"] = f"DH{int(o['id']):06d}"
                if not o.get("payment_status"):
                    o["payment_status"] = "paid" if o.get("status") == "delivered" else "unpaid"
                self.orders[int(o["id"])] = Order(**self._filter_dc(Order, o), items=items)

            self.reviews = {
                int(r["id"]): Review(**self._filter_dc(Review, r))
                for r in data.get("reviews", [])
                if isinstance(r, dict) and r.get("id") is not None
            }
            self.coupons = {
                str(c["code"]): Coupon(**self._filter_dc(Coupon, c))
                for c in data.get("coupons", [])
                if isinstance(c, dict) and c.get("code")
            }
            self.support_tickets = {
                int(t["id"]): SupportTicket(**self._filter_dc(SupportTicket, t))
                for t in data.get("support_tickets", [])
                if isinstance(t, dict) and t.get("id") is not None
            }
            self.preorders = {
                int(po["id"]): PreOrder(**self._filter_dc(PreOrder, po))
                for po in data.get("preorders", [])
                if isinstance(po, dict) and po.get("id") is not None
            }
            self.appointments = {
                int(apt["id"]): StoreAppointment(**self._filter_dc(StoreAppointment, apt))
                for apt in data.get("appointments", [])
                if isinstance(apt, dict) and apt.get("id") is not None
            }
            self.sepay_transactions = {
                int(tx["id"]): SepayTransaction(**self._filter_dc(SepayTransaction, tx))
                for tx in data.get("sepay_transactions", [])
                if isinstance(tx, dict) and tx.get("id") is not None
            }
            raw_audit_logs = [
                PaymentAuditLog(**self._filter_dc(PaymentAuditLog, log))
                for log in data.get("payment_audit_logs", [])
                if isinstance(log, dict) and log.get("id") is not None
                and not (log.get("event_type") == "reconciliation_run" and log.get("actor") == "auto_polling")
            ]
            self.payment_audit_logs = raw_audit_logs[-300:]
            self.subscribers = data.get("subscribers", [])
            self.notifications = data.get("notifications", [])
            self.chat_sessions = {
                s["id"]: s for s in data.get("chat_sessions", [])
                if isinstance(s, dict) and "id" in s
            }
            self.user_memories = {
                int(uid): mem for uid, mem in (data.get("user_memories") or {}).items()
                if str(uid).isdigit()
            }
            if isinstance(data.get("spin_config"), dict):
                self.spin_config = {**self.spin_config, **data["spin_config"]}
            if isinstance(data.get("spin_prizes"), list) and len(data["spin_prizes"]) > 0:
                self.spin_prizes = data["spin_prizes"]
            else:
                self.spin_prizes = get_default_spin_prizes()
            if isinstance(data.get("user_vouchers"), list):
                self.user_vouchers = data["user_vouchers"]
            if isinstance(data.get("promotions"), list):
                self.promotions = {
                    int(p["id"]): Promotion(**self._filter_dc(Promotion, p))
                    for p in data.get("promotions", [])
                    if isinstance(p, dict) and "id" in p
                }

            max_user = max([u.id for u in self.users.values()] or [0])
            self._user_id = itertools.count(max_user + 1)

            max_order = max([o.id for o in self.orders.values()] or [0])
            self._order_id = itertools.count(max_order + 1)

            max_prod = max([p.id for p in self.products.values()] or [0])
            self._product_id_counter = max_prod

            max_rev = max([r.id for r in self.reviews.values()] or [0])
            self._review_id = itertools.count(max_rev + 1)

            max_t = max([t.id for t in self.support_tickets.values()] or [0])
            self._ticket_id = itertools.count(max_t + 1)

            max_po = max([po.id for po in self.preorders.values()] or [0])
            self._preorder_id = itertools.count(max_po + 1)

            max_apt = max([apt.id for apt in self.appointments.values()] or [0])
            self._appointment_id = itertools.count(max_apt + 1)

            max_tx = max([tx.id for tx in self.sepay_transactions.values()] or [0])
            self._sepay_tx_id = itertools.count(max_tx + 1)

            max_audit = max([log.id for log in self.payment_audit_logs] or [0])
            self._payment_audit_id = itertools.count(max_audit + 1)

            max_promo = max([p.id for p in self.promotions.values()] or [0])
            self._promotion_id = itertools.count(max_promo + 1)

            return True
        except Exception:
            return False

    def _sanitize_product_catalog_branding(self) -> bool:
        """
        Tự động chuẩn hóa thương hiệu (loại bỏ Phong Vũ / BuildCores / LaptopAI)
        và thay ảnh banner dính watermark / ảnh placeholder trùng lặp sang ảnh studio sạch
        ngay khi nạp dữ liệu (đảm bảo đồng bộ cả runtime_store.json cũ trên VPS).
        """
        changed = False
        studio_pools = {
            "hera": ["/images/pc/aibuild_hera_flagship.jpg", "/images/pc/aibuild_cupid_rgb.jpg"],
            "cupid": ["/images/pc/aibuild_cupid_white.jpg", "/images/pc/aibuild_cupid_rgb.jpg", "/images/pc/aibuild_apollo_black.jpg"],
            "apollo": ["/images/pc/aibuild_apollo_black.jpg", "/images/pc/aibuild_apollo_mesh.jpg", "/images/pc/aibuild_cupid_rgb.jpg", "/images/pc/aibuild_cupid_white.jpg"],
            "workstation": ["/images/pc/aibuild_workstation_pro.jpg", "/images/pc/aibuild_apollo_mesh.jpg"],
        }

        def _clean_text(text: str, is_name: bool = False) -> str:
            if not text or not isinstance(text, str):
                return text
            out = re.sub(r"https?://(?:www\.)?phongvu\.vn\S*", "https://aibuild.vn", text, flags=re.IGNORECASE)
            out = re.sub(r"\bphongvu\.vn\b", "aibuild.vn", out, flags=re.IGNORECASE)
            out = re.sub(r"phong\s*vũ", "AI Build", out, flags=re.IGNORECASE)
            out = re.sub(r"\bphongvu\b", "AI Build", out, flags=re.IGNORECASE)
            if is_name:
                out = re.sub(r"Nguồn\s+BuildCores\s+Official\s+RM850e", "Nguồn Corsair RM850e", out, flags=re.IGNORECASE)
                out = re.sub(r"\bBuildCores\s+Official\b", "AI Build", out, flags=re.IGNORECASE)
                out = re.sub(r"\s*BuildCores\s+Edition\b", "", out, flags=re.IGNORECASE)
                out = re.sub(r"\bBuildCores\b", "AI Build", out, flags=re.IGNORECASE)
            return re.sub(r"\s{2,}", " ", out).strip()

        for p in self.products.values():
            old_name = p.name or ""
            new_name = _clean_text(old_name, is_name=True)
            if new_name != old_name:
                p.name = new_name
                changed = True

            old_desc = p.description or ""
            new_desc = _clean_text(old_desc, is_name=False)
            if new_desc != old_desc:
                p.description = new_desc
                changed = True

            if str(p.source or "").lower() in ("laptopai", "phongvu", "phong vũ", "techshop"):
                p.source = "AI Build"
                changed = True

            if isinstance(p.technical_attributes, dict):
                for k, v in list(p.technical_attributes.items()):
                    if isinstance(v, str) and re.search(r"phong\s*vũ|phongvu|buildcores", v, re.IGNORECASE):
                        if k.lower() == "brand" and "corsair" in v.lower():
                            p.technical_attributes[k] = "CORSAIR"
                        elif k.lower() == "brand":
                            p.technical_attributes[k] = "AI BUILD"
                        else:
                            p.technical_attributes[k] = _clean_text(v, is_name=True)
                        changed = True

            # Thay ảnh banner Phong Vũ (lh3.googleusercontent.com) của các bộ PC AI Build sang ảnh studio sạch
            low_name = (p.name or "").lower()
            first_img = (p.image_urls or [""])[0] if isinstance(p.image_urls, list) else ""
            is_aibuild_pc = (
                (p.category == "pc" or "bộ linh kiện lắp ráp" in low_name)
                and any(k in low_name for k in ("ai build", "apollo", "cupid", "hera", "home office"))
            )
            if is_aibuild_pc and first_img.startswith("http"):
                if "hera" in low_name or "5080" in low_name or "5090" in low_name:
                    pool = studio_pools["hera"]
                elif "white" in low_name or "trắng" in low_name or "cupid" in low_name:
                    pool = studio_pools["cupid"]
                elif "office" in low_name or "workstation" in low_name or "văn phòng" in low_name:
                    pool = studio_pools["workstation"]
                else:
                    pool = studio_pools["apollo"]
                p.image_urls = [pool[int(p.id) % len(pool)]]
                changed = True

        # 0. Xóa các sản phẩm rác test tạo trong quá trình thử nghiệm (nếu tồn tại)
        junk_names = {"aaaa", "1", "test prod", "test admin prod", "99999", "hungne", "hung"}
        junk_ids = [
            pid for pid, prod in self.products.items()
            if (prod.name or "").strip().lower() in junk_names
        ]
        for jid in junk_ids:
            self.products.pop(jid, None)
            changed = True

        # Khử trùng lặp ảnh placeholder cục bộ (/images/linhkien/*.jpg, /images/pc/1_pc_gaming.jpg),
        # sửa các URL bị sai chéo danh mục và các URL bị trùng chéo hãng do fallback modulo cũ
        cross_cat_bad_prefixes = (
            "https://lh3.googleusercontent.com/W2dVMV3LXhhdiIDF9djc_dvemAayc9zKyWHs0KDle",
            "https://lh3.googleusercontent.com/vGUV7SfNBYDSc5JPQ6Gx7NGJ618vVD4pj5mRI4tHD",
            "https://lh3.googleusercontent.com/iI8ifShh8dE1VMTgiytTgjWqN0_g6_IyDYD8xS-cD",
        )
        known_brands = (
            "asus", "msi", "gigabyte", "asrock", "corsair", "kingston", "g.skill", "gskill",
            "crucial", "samsung", "western digital", "wd", "seagate", "lexar", "kioxia",
            "intel", "amd", "ryzen", "radeon", "sapphire", "nvidia", "rtx", "deepcool",
            "thermalright", "cooler master", "nzxt", "lian li", "montech", "xigmatek",
            "mik", "seasonic", "antec", "thermaltake", "royal kludge", "logitech", "razer",
            "hp", "dell", "lenovo", "acer", "apple", "macbook",
        )

        def _norm_ct(prod: Product) -> str:
            ct = (prod.component_type or "").lower().strip()
            if ct in ("ssd", "hdd", "storage"):
                return "storage"
            if ct in ("vga", "gpu"):
                return "gpu"
            if ct in ("mobo", "mainboard", "motherboard"):
                return "mainboard"
            return ct

        def _toks(text: str):
            low = (text or "").lower()
            b = {br for br in known_brands if br in low}
            w = set(re.findall(r"[a-z0-9]{3,}", low))
            return b, w

        def _primary_brand(text: str) -> str:
            low = (text or "").lower()
            for br in known_brands:
                if br in low:
                    return br
            return ""

        # Tìm các URL ngoài đang bị dùng chung bởi >= 2 hãng khác nhau (chỉ xét kho sản phẩm gốc < 9300)
        url_brands: Dict[str, set] = {}
        for p in self.products.values():
            if int(p.id) >= 9300:
                continue
            u = (p.image_urls or [""])[0] if isinstance(p.image_urls, list) else ""
            if u.startswith("http"):
                pb = _primary_brand(p.name or "")
                if pb:
                    url_brands.setdefault(u, set()).add(pb)
        cross_brand_urls = {u for u, bs in url_brands.items() if len(bs) > 1}

        pool_by_ct: Dict[str, List[tuple]] = {}
        for p in self.products.values():
            if int(p.id) >= 9300:
                continue
            first_u = (p.image_urls or [""])[0] if isinstance(p.image_urls, list) else ""
            if (
                not first_u
                or first_u.startswith("/images/")
                or first_u.startswith(cross_cat_bad_prefixes)
                or first_u in cross_brand_urls
            ):
                continue
            ct = _norm_ct(p)
            cat = (p.category or "").lower()
            if cat == "linhkien" and ct:
                pool_by_ct.setdefault(ct, []).append((first_u, p.name or ""))
            elif cat == "accessory" and ct:
                pool_by_ct.setdefault(f"acc_{ct}", []).append((first_u, p.name or ""))

        # Map ảnh chuẩn cho nhóm linh kiện 3D 93xx: ưu tiên tuyệt đối ảnh linh kiện trần sạch (không vỏ hộp sai đời)
        # hoặc khớp đúng mã model thật trong kho (tuyệt đối không để tên 4060/5070 mà ảnh in hộp 4070/4080!)
        exact_93xx_local_map = {
            9304: "/images/pc/aibuild_hera_flagship.jpg",
            9305: "/images/pc/aibuild_cupid_white.jpg",
            9306: "/images/pc/aibuild_cupid_rgb.jpg",
            9323: "/images/components/9323.jpg",
            9325: "/images/components/cpu_amd_ryzen_am4.jpg",
            9327: "/images/components/9327.jpg",
            9328: "/images/components/9328.jpg",
            9329: "/images/components/cpu_intel_xeon.jpg",
            9330: "/images/components/cpu_intel_xeon.jpg",
            9331: "/images/components/9331.jpg",
            9332: "/images/components/cpu_bare_metal.jpg",
            9342: "/images/components/cooler_tower_air.jpg",
            9361: "/images/components/9361.jpg",
            9362: "/images/components/9362.jpg",
            9363: "/images/components/9363.jpg",
            9364: "/images/components/9364.jpg",
            9365: "/images/components/9365.jpg",
            9366: "/images/components/9366.jpg",
            9367: "/images/components/9367.jpg",
            9373: "/images/components/hdd_wd_green.jpg",
        }
        exact_93xx_catalog_queries = {
            9301: ("case", [("nzxt", "h5")]),
            9302: ("case", [("lian li", "o11")]),
            9313: ("mainboard", [("msi", "tomahawk")]),
            9314: ("mainboard", [("asus", "rog", "z790")]),
            9321: ("cpu", [("14900k",), ("14900kf",)]),
            9322: ("cpu", [("7800x3d",)]),
            9324: ("cpu", [("5700x3d",)]),
            9326: ("cpu", [("13400f",)]),
            9343: ("cooler", [("ma612",)]),
            9351: ("ram", [("corsair", "dominator")]),
            9355: ("ram", [("kingston", "fury", "beast", "ddr5")]),
            9371: ("storage", [("990 pro",)]),
            9372: ("storage", [("870 evo",), ("860 evo",)]),
            9382: ("psu", [("corsair", "rm850e")]),
        }

        for pid, local_img in exact_93xx_local_map.items():
            prod = self.products.get(pid)
            if prod and (prod.image_urls or [""])[0] != local_img:
                prod.image_urls = [local_img]
                changed = True

        for pid, (req_ct, kw_list) in exact_93xx_catalog_queries.items():
            prod = self.products.get(pid)
            if not prod:
                continue
            matched_url = None
            for kw_tuple in kw_list:
                for cand_u, cand_name in pool_by_ct.get(req_ct, []):
                    clow = cand_name.lower()
                    if all(k in clow for k in kw_tuple):
                        matched_url = cand_u
                        break
                if matched_url:
                    break
            if matched_url and (prod.image_urls or [""])[0] != matched_url:
                prod.image_urls = [matched_url]
                changed = True

        # Khôi phục ảnh gốc chính xác từ Data/categories/*.json cho các sản phẩm thật (< 9300)
        # nếu từng bị fallback modulo cũ ghi đè nhầm (trừ PC AI Build đã dùng ảnh studio sạch và ảnh placeholder/chéo danh mục)
        try:
            cat_dir = get_repo_root() / "Data" / "categories"
            if cat_dir.exists():
                orig_img_by_sku: Dict[str, str] = {}
                for jf in cat_dir.glob("*.json"):
                    try:
                        with open(jf, "r", encoding="utf-8") as f:
                            items = json.load(f)
                        if not isinstance(items, list):
                            continue
                        for it in items:
                            sku = str(it.get("sku") or "").strip().upper()
                            imgs = it.get("images") or it.get("image_urls") or []
                            u0 = imgs[0].strip() if isinstance(imgs, list) and imgs and isinstance(imgs[0], str) else ""
                            if (
                                sku
                                and u0.startswith("http")
                                and "placeholder" not in u0.lower()
                                and not u0.startswith(cross_cat_bad_prefixes)
                            ):
                                orig_img_by_sku[sku] = u0
                    except Exception:
                        continue
                for p in self.products.values():
                    if int(p.id) >= 9300:
                        continue
                    cur_u = (p.image_urls or [""])[0] if isinstance(p.image_urls, list) else ""
                    if cur_u.startswith("/images/pc/aibuild_"):
                        continue
                    sku_k = str(p.sku or "").strip().upper()
                    orig_u = orig_img_by_sku.get(sku_k)
                    if orig_u and orig_u != cur_u:
                        p.image_urls = [orig_u]
                        changed = True
        except Exception:
            pass

        assigned_urls = set()
        exact_handled_ids = set(exact_93xx_local_map.keys()) | set(exact_93xx_catalog_queries.keys())
        for p in self.products.values():
            if int(p.id) in exact_handled_ids:
                continue
            first_u = (p.image_urls or [""])[0] if isinstance(p.image_urls, list) else ""
            is_placeholder = first_u.startswith("/images/linhkien/") or first_u == "/images/pc/1_pc_gaming.jpg"
            is_cross_bad = (
                (p.id == 624 and first_u.startswith(cross_cat_bad_prefixes[0]))
                or (p.id in (814, 815, 829, 826) and first_u.startswith(cross_cat_bad_prefixes[1:]))
            )
            # Chỉ xử lý cross_brand cho danh mục PC (do 43 PC gốc bị via.placeholder nên fallback modulo gắn nhầm hãng)
            is_pc_cross_brand = (p.category or "").lower() == "pc" and first_u in cross_brand_urls

            if not (is_placeholder or is_cross_bad or is_pc_cross_brand):
                continue

            if is_pc_cross_brand:
                low_n = (p.name or "").lower()
                if any(k in low_n for k in ("gaming", "rtx", "infinite", "rog", "legion", "omen")):
                    pool = studio_pools["apollo"]
                else:
                    pool = studio_pools["workstation"]
                p.image_urls = [pool[int(p.id) % len(pool)]]
                changed = True
                continue

            if is_cross_bad:
                pool_key = "case" if p.id == 624 else "acc_keyboard"
            elif first_u == "/images/pc/1_pc_gaming.jpg":
                pool_key = "case"
            else:
                pool_key = _norm_ct(p)

            candidates = pool_by_ct.get(pool_key, [])
            if not candidates:
                continue
            p_b, p_w = _toks(p.name or "")
            best_u = None
            best_score = -10**9
            for cand_u, cand_name in candidates:
                c_b, c_w = _toks(cand_name)
                score = len(p_b & c_b) * 20 + len(p_w & c_w) * 3
                if cand_u in assigned_urls:
                    score -= 100
                if score > best_score:
                    best_score = score
                    best_u = cand_u
            if best_u and best_u != first_u:
                p.image_urls = [best_u]
                assigned_urls.add(best_u)
                changed = True

        return changed

    def _load_from_disk(self) -> bool:
        path = self._storage_file
        if not path.exists():
            return False
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            ok = self._hydrate_from_dict(data)
            if ok and self._sanitize_product_catalog_branding():
                self.persist()
            return ok
        except Exception:
            return False

    def _load_from_mongodb(self) -> bool:
        """
        Khôi phục dữ liệu từ MongoDB (`techshop`) nếu `runtime_store.json` bị thiếu hoặc hỏng
        (tránh mất dữ liệu khách hàng/đơn hàng khi khởi động lại VPS).
        """
        try:
            from app.services.pg_sync import _get_mongo_client
            client = _get_mongo_client()
            if client is None:
                return False
            db = client["techshop"]

            def _fetch(col_name: str) -> List[Dict[str, Any]]:
                docs = []
                for doc in db[col_name].find({}):
                    d = dict(doc)
                    d.pop("_id", None)
                    docs.append(d)
                return docs

            users = _fetch("users")
            if not users:
                return False

            order_items_by_order: Dict[int, List[Dict[str, Any]]] = {}
            for it in _fetch("order_items"):
                oid = it.get("order_id")
                if oid is not None:
                    order_items_by_order.setdefault(int(oid), []).append(it)

            orders = _fetch("orders")
            for o in orders:
                if not o.get("items") and o.get("id") is not None:
                    o["items"] = order_items_by_order.get(int(o["id"]), [])

            data: Dict[str, Any] = {
                "users": users,
                "products": _fetch("products"),
                "orders": orders,
                "reviews": _fetch("reviews"),
                "coupons": _fetch("coupons"),
                "support_tickets": _fetch("support_tickets"),
                "sepay_transactions": _fetch("sepay_transactions"),
                "payment_audit_logs": _fetch("payment_audit_logs"),
                "spin_prizes": _fetch("spin_prizes"),
                "user_vouchers": _fetch("user_vouchers"),
                "notifications": _fetch("notifications"),
            }
            if self._hydrate_from_dict(data):
                print("[InMemoryStore] Đã khôi phục trạng thái hệ thống từ MongoDB (techshop).")
                return True
            return False
        except Exception:
            return False

    def _add_product(
        self,
        name: str,
        sku: str,
        price: float,
        category: str,
        stock: int,
        description: str,
        product_type: str = "component",
        component_type: str | None = None,
        technical_attributes: Dict[str, Any] | None = None,
        estimated_wattage: int = 0,
        image_urls: List[str] | None = None,
        source_url: str | None = None,
        source: str | None = None,
    ) -> Product:
        self._product_id_counter += 1
        product_id = self._product_id_counter
        p = Product(
            id=product_id,
            name=name,
            sku=sku,
            price=price,
            category=category,
            stock=stock,
            description=description,
            product_type=product_type,
            component_type=component_type,
            technical_attributes=technical_attributes or {},
            estimated_wattage=estimated_wattage,
            image_urls=image_urls or [],
            source_url=source_url,
            source=source,
        )
        self.products[product_id] = p
        return p

    def _extract_price(self, raw_price: str | float | int | None) -> float:
        if raw_price is None:
            return 0.0
        if isinstance(raw_price, (int, float)):
            return float(raw_price)
        matches = re.findall(r"\d[\d,.]*", raw_price)
        for match in matches:
            normalized = match.replace(".", "").replace(",", "")
            if normalized.isdigit():
                value = float(normalized)
                if value >= 10000:
                    return value
        return 0.0

    def _infer_product_meta(self, name: str, description: str) -> tuple[str, str | None, dict[str, Any], int]:
        text = f"{name} {description}".lower()

        if "dịch vụ" in text:
            return "service", None, {}, 0

        if "laptop" in text:
            specs = {}
            spec_match = re.search(r"\(([^)]{6,180})\)", name)
            if spec_match:
                specs["summary"] = spec_match.group(1)
            return "laptop", None, specs, 90

        if "pc" in text:
            specs = {}
            cpu_match = re.search(r"(ryzen\s*[\w\s\d]+|core\s*i[3579][^\-\(\)]*|i[3579]-?\d{3,5}[a-z]?)", text, re.IGNORECASE)
            gpu_match = re.search(r"(rtx\s*\d{3,4}|rx\s*\d{3,4}|gtx\s*\d{3,4})", text, re.IGNORECASE)
            if cpu_match:
                specs["cpu_hint"] = cpu_match.group(1).strip()
            if gpu_match:
                specs["gpu_hint"] = gpu_match.group(1).strip().upper()
            return "pc", None, specs, 320

        component_type = None
        if any(keyword in text for keyword in ["mainboard", "motherboard", "bo mạch chủ", "bo mach chu"]):
            component_type = "motherboard"
        elif any(keyword in text for keyword in ["cpu", "ryzen", "core i", "intel core", "amd ryzen"]):
            component_type = "cpu"
        elif any(keyword in text for keyword in ["vga", "rtx", "rx ", "graphics card", "card đồ hoạ", "card do hoa"]):
            component_type = "gpu"
        elif any(keyword in text for keyword in ["ram", "ddr4", "ddr5", "vengeance", "trident"]):
            component_type = "ram"
        elif any(keyword in text for keyword in ["ssd", "nvme", "hdd", "storage", "ổ cứng", "o cung"]):
            component_type = "storage"
        elif any(keyword in text for keyword in ["psu", "nguồn", "power supply", "thor"]):
            component_type = "psu"
        elif any(keyword in text for keyword in ["case", "vỏ case", "vo case"]):
            component_type = "case"
        elif any(keyword in text for keyword in ["chuột", "mouse", "bàn phím", "keyboard", "lót chuột", "pad", "loa", "headset"]):
            component_type = "accessory"

        return "component", component_type, {}, 10 if component_type else 0

    def _ingest_crawled_products(self) -> None:
        root_dir = get_repo_root()
        data_file = root_dir / "Data" / "crawled_data" / "xgear" / "xgear_products.json"
        if not data_file.exists():
            return

        try:
            raw_items = json.loads(data_file.read_text(encoding="utf-8"))
        except Exception:
            return

        for item in raw_items:
            name = str(item.get("name") or "").strip()
            description = str(item.get("description") or "").strip()
            if not name or "dịch vụ" in name.lower():
                continue

            price = self._extract_price(item.get("price"))
            if price <= 0:
                continue

            product_type, component_type, technical_attributes, estimated_wattage = self._infer_product_meta(name, description)
            if product_type == "service":
                continue

            sku = str(item.get("id") or item.get("url") or name).split("/")[-1].upper()[:50]
            category = "laptop" if product_type == "laptop" else ("pc" if product_type == "pc" else "linhkien")
            existing_name = next((product for product in self.products.values() if product.name == name), None)
            if existing_name:
                continue

            # map remote images first
            image_urls = list(item.get("images") or [])[:8]

            # map local images (Data/images) to served static paths '/images/...'
            local_images = list(item.get("local_images") or [])
            for local in local_images:
                try:
                    rel = str(local).replace("\\", "/").lstrip("/")
                    parts = rel.split("/", 1)
                    if len(parts) == 2 and parts[0].lower() == "images":
                        rest = parts[1]
                        repo_root = get_repo_root()
                        candidate = repo_root / "Data" / "images" / rest
                        if candidate.exists():
                            image_urls.append(f"/images/{rest}")
                except Exception:
                    continue

            self._add_product(
                name=name,
                sku=sku,
                price=price,
                category=category,
                stock=12 if product_type == "laptop" else 8,
                description=description[:500] if description else name,
                product_type=product_type,
                component_type=component_type,
                technical_attributes={
                    **technical_attributes,
                    "sourcePrice": item.get("price"),
                },
                estimated_wattage=estimated_wattage,
                image_urls=image_urls,
                source_url="",
                source="LaptopAI",
            )

    def _seed(self) -> None:
        self.create_user(
            email="admin@techshop.vn",
            password="Admin@123",
            full_name="Quản trị viên",
            role="admin",
        )
        sample_user = self.create_user(
            email="user@techshop.vn",
            password="User@1234",
            full_name="Khách hàng mẫu",
            role="user",
        )
        sample_user.points = 100
        
        self.notifications = [
            {"id": 1, "message": "Chào mừng bạn đến với hệ thống LaptopAI!", "user_id": None, "created_at": datetime.now().isoformat()},
            {"id": 2, "message": "Khuyến mãi tưng bừng mùa hè giảm đến 20%", "user_id": None, "created_at": datetime.now().isoformat()},
            {"id": 3, "message": "Chương trình tích điểm đổi quà đã bắt đầu", "user_id": None, "created_at": datetime.now().isoformat()},
        ]

        self._add_product(
            "Laptop Gaming Titan",
            "LP-GAM-001",
            21990000,
            "laptop",
            10,
            "Laptop gaming hiệu năng cao, phù hợp chiến game và làm việc đa nhiệm.",
            product_type="laptop",
            technical_attributes={"cpu": "Intel Core i7", "gpu": "RTX 4060", "ram": "16GB", "storage": "1TB SSD"},
        )
        self._add_product(
            "Laptop Office Air",
            "LP-OFF-002",
            15990000,
            "laptop",
            14,
            "Laptop mỏng nhẹ cho văn phòng, học tập và di chuyển hằng ngày.",
            product_type="laptop",
            technical_attributes={"cpu": "Intel Core i5", "ram": "8GB", "storage": "512GB SSD"},
        )
        self._add_product(
            "PC Creator Pro",
            "PC-CR-010",
            33900000,
            "pc",
            5,
            "PC dựng sẵn tối ưu cho thiết kế đồ họa và dựng video.",
            product_type="pc",
            technical_attributes={"cpu": "AMD Ryzen 7", "gpu": "RTX 4070", "ram": "32GB", "storage": "1TB NVMe"},
        )

        self._add_product(
            "CPU AMD Ryzen 5 5600",
            "CPU-AMD-5600",
            2890000,
            "linhkien",
            30,
            "CPU 6 nhân 12 luồng, hiệu năng ổn định cho gaming và làm việc.",
            component_type="cpu",
            technical_attributes={"socket": "AM4", "cores": 6, "threads": 12},
            estimated_wattage=65,
        )
        self._add_product(
            "CPU Intel Core i5-13400F",
            "CPU-INTEL-13400F",
            4390000,
            "linhkien",
            26,
            "CPU Intel hiệu năng tốt cho gaming và đa nhiệm.",
            component_type="cpu",
            technical_attributes={"socket": "LGA1700", "cores": 10, "threads": 16},
            estimated_wattage=148,
        )
        self._add_product(
            "CPU AMD Ryzen 5 7600",
            "CPU-AMD-7600",
            5690000,
            "linhkien",
            16,
            "CPU AM5 thế hệ mới, phù hợp build gaming và content.",
            component_type="cpu",
            technical_attributes={"socket": "AM5", "cores": 6, "threads": 12},
            estimated_wattage=65,
        )
        self._add_product(
            "Mainboard B550M Pro",
            "MB-B550M-01",
            2490000,
            "linhkien",
            18,
            "Mainboard Micro-ATX socket AM4, phù hợp build tầm trung.",
            component_type="motherboard",
            technical_attributes={"socket": "AM4", "form_factor": "Micro-ATX", "memory_types": ["DDR4"]},
            estimated_wattage=40,
        )
        self._add_product(
            "Mainboard B760M DDR4",
            "MB-B760M-01",
            3290000,
            "linhkien",
            14,
            "Mainboard LGA1700 hỗ trợ RAM DDR4, form factor Micro-ATX.",
            component_type="motherboard",
            technical_attributes={"socket": "LGA1700", "form_factor": "Micro-ATX", "memory_types": ["DDR4"]},
            estimated_wattage=40,
        )
        self._add_product(
            "Mainboard B650M WiFi",
            "MB-B650M-01",
            4590000,
            "linhkien",
            12,
            "Mainboard AM5 hỗ trợ DDR5 và Wi-Fi tích hợp.",
            component_type="motherboard",
            technical_attributes={"socket": "AM5", "form_factor": "Micro-ATX", "memory_types": ["DDR5"]},
            estimated_wattage=40,
        )
        self._add_product(
            "RAM DDR4 16GB 3200",
            "RAM-DDR4-16",
            1190000,
            "linhkien",
            42,
            "RAM DDR4 16GB bus 3200 cho build tiết kiệm và ổn định.",
            component_type="ram",
            technical_attributes={"memory_type": "DDR4", "capacity_gb": 16},
            estimated_wattage=8,
        )
        self._add_product(
            "RAM DDR4 32GB 3600",
            "RAM-DDR4-32",
            2290000,
            "linhkien",
            18,
            "RAM 32GB cho người dùng làm việc nặng và đa nhiệm.",
            component_type="ram",
            technical_attributes={"memory_type": "DDR4", "capacity_gb": 32},
            estimated_wattage=10,
        )
        self._add_product(
            "RAM DDR5 16GB 5600",
            "RAM-DDR5-16",
            1590000,
            "linhkien",
            20,
            "RAM DDR5 tối ưu cho nền tảng AM5 và gaming thế hệ mới.",
            component_type="ram",
            technical_attributes={"memory_type": "DDR5", "capacity_gb": 16},
            estimated_wattage=8,
        )
        self._add_product(
            "VGA RTX 4060 8GB",
            "VGA-RTX4060",
            8990000,
            "linhkien",
            10,
            "Card đồ hoạ cho gaming và đồ hoạ.",
            component_type="gpu",
            technical_attributes={"vram": "8GB"},
            estimated_wattage=220,
        )
        self._add_product(
            "VGA RX 7600 8GB",
            "VGA-RX7600",
            7990000,
            "linhkien",
            8,
            "Card đồ hoạ Radeon cho gaming 1080p.",
            component_type="gpu",
            technical_attributes={"vram": "8GB"},
            estimated_wattage=165,
        )
        self._add_product(
            "SSD NVMe 1TB",
            "SSD-1TB-900",
            1690000,
            "linhkien",
            30,
            "SSD tốc độ cao, rút ngắn thời gian khởi động và tải game.",
            component_type="storage",
            technical_attributes={"interface": "NVMe PCIe 4.0", "capacity": "1TB"},
            estimated_wattage=5,
        )
        self._add_product(
            "Case Mid Tower Pro",
            "CASE-ATX-01",
            1090000,
            "linhkien",
            20,
            "Case thoáng khí, hỗ trợ nhiều form factor mainboard phổ biến.",
            component_type="case",
            technical_attributes={"supported_form_factors": ["ATX", "Micro-ATX", "Mini-ITX"], "max_gpu_length": "340mm"},
        )
        self._add_product(
            "PSU 650W Bronze",
            "PSU-650-01",
            1390000,
            "linhkien",
            22,
            "Nguồn 650W ổn định cho build gaming tầm trung.",
            component_type="psu",
            technical_attributes={"wattage": 650, "certification": "80+ Bronze"},
        )
        self._add_product(
            "PSU 750W Gold",
            "PSU-750-01",
            1990000,
            "linhkien",
            15,
            "Nguồn 750W chuẩn Gold phù hợp các build nâng cấp mạnh hơn.",
            component_type="psu",
            technical_attributes={"wattage": 750, "certification": "80+ Gold"},
        )

        self._ingest_crawled_products()

        self.coupons['LAPTOP10'] = Coupon(code='LAPTOP10', discount_percent=10, min_order=5000000, description='Giảm 10% đơn từ 5 triệu')
        self.coupons['NEWUSER'] = Coupon(code='NEWUSER', discount_percent=5, min_order=0, description='Ưu đãi khách mới 5%')
        self.coupons['SUMMER20'] = Coupon(code='SUMMER20', discount_percent=20, min_order=10000000, description='Khuyến mãi hè giảm 20% đơn từ 10 triệu')

        # Seed sample orders for warranty lookup and test
        order1 = Order(
            id=next(self._order_id),
            user_id=sample_user.id,
            phone="0987654321",
            shipping_address="123 Nguyễn Trãi, Quận 1, TP. Hồ Chí Minh",
            items=[
                OrderItem(product_id=1, qty=1, product_name="Laptop Gaming Titan", unit_price=21990000)
            ],
            status="delivered",
            total_price=21990000,
            payment_method="bank",
            created_at=(datetime.now() - timedelta(days=60)).isoformat(),
            note="Giao hàng giờ hành chính"
        )
        self.orders[order1.id] = order1

        order2 = Order(
            id=next(self._order_id),
            user_id=sample_user.id,
            phone="0987654321",
            shipping_address="123 Nguyễn Trãi, Quận 1, TP. Hồ Chí Minh",
            items=[
                OrderItem(product_id=10, qty=1, product_name="VGA RTX 4060 8GB", unit_price=8990000),
                OrderItem(product_id=8, qty=2, product_name="RAM DDR4 16GB 3200", unit_price=1190000)
            ],
            status="delivered",
            total_price=11370000,
            payment_method="cod",
            created_at=(datetime.now() - timedelta(days=120)).isoformat(),
            note="Linh kiện lắp ráp tại nhà"
        )
        self.orders[order2.id] = order2

        self.create_support_ticket(user_id=sample_user.id, user_name=sample_user.full_name, order_id=1, subject="Hỗ trợ đổi trả", message="Sản phẩm bị lỗi màn hình.")
        self.create_support_ticket(user_id=sample_user.id, user_name=sample_user.full_name, order_id=2, subject="Câu hỏi bảo hành", message="Thời gian bảo hành như thế nào?")

        # Seed sample reviews
        self.create_review(
            product_id=1,
            user_id=sample_user.id,
            user_name=sample_user.full_name,
            rating=5,
            comment="Máy build rất đầm tay, màn hình 165Hz sắc nét, tản nhiệt tốt khi chơi game nặng. Giao hàng hỏa tốc rất nhanh!"
        )
        self.create_review(
            product_id=10,
            user_id=sample_user.id,
            user_name=sample_user.full_name,
            rating=5,
            comment="VGA RTX 4060 chính hãng nguyên seal, render video và chơi Cyberpunk 2077 mượt mà. Đáng tiền!"
        )

    # ─────────────────── USER ───────────────────

    def create_user(self, email: str, password: str, full_name: str, role: str) -> User:
        user = User(
            id=next(self._user_id),
            email=email,
            password=hash_password(password),
            full_name=full_name,
            role=role,
        )
        self.users[user.id] = user
        self.persist()
        return user

    def find_user_by_email(self, email: str) -> User | None:
        return next((u for u in self.users.values() if u.email.strip().lower() == (email or "").strip().lower()), None)

    def get_user(self, user_id: int) -> User | None:
        return self.users.get(user_id)

    def list_users(self) -> List[User]:
        return list(self.users.values())

    def update_user(self, user_id: int, full_name: str | None = None, role: str | None = None) -> User | None:
        user = self.users.get(user_id)
        if not user:
            return None
        if full_name is not None:
            user.full_name = full_name
        if role is not None:
            user.role = role
            try:
                from app.services.pg_sync import _get_mongo_client
                mclient = _get_mongo_client()
                if mclient:
                    mclient["techshop"]["users"].update_one(
                        {"id": user_id},
                        {"$set": {"role": role, "role_id": 1 if role == "admin" else 2}}
                    )
            except Exception:
                pass
        self.persist()
        return user

    def update_user_profile(self, user_id: int, full_name: str | None = None, phone: str | None = None, address: str | None = None) -> User | None:
        user = self.users.get(user_id)
        if not user:
            return None
        if full_name is not None and full_name.strip():
            user.full_name = full_name.strip()
        if phone is not None:
            user.phone = phone.strip()
        if address is not None and address.strip():
            clean_addr = address.strip()
            if not hasattr(user, 'addresses') or user.addresses is None:
                user.addresses = []
            if clean_addr in user.addresses:
                user.addresses.remove(clean_addr)
            user.addresses.insert(0, clean_addr)
        self.persist()
        return user

    def change_user_password(self, user_id: int, new_password: str) -> bool:
        user = self.users.get(user_id)
        if not user:
            return False
        user.password = hash_password(new_password)
        self.persist()
        return True

    def delete_user(self, user_id: int) -> bool:
        if user_id not in self.users:
            return False
        del self.users[user_id]
        self.persist()
        return True

    # ─────────────────── PRODUCT ───────────────────

    def list_products(
        self,
        query: str | None = None,
        category: str | None = None,
        component_type: str | None = None,
        product_type: str | None = None,
    ) -> List[Product]:
        items = list(self.products.values())
        if query and query.strip():
            def _norm_vi(text: str) -> str:
                s = str(text or "").lower().replace("đ", "d").replace("Đ", "d")
                s = unicodedata.normalize("NFD", s)
                s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
                return s

            def _compact(text: str) -> str:
                return re.sub(r"[^a-z0-9]", "", _norm_vi(text))

            raw_q = query.strip()
            is_quoted_exact = (
                len(raw_q) >= 2
                and ((raw_q[0] == '"' and raw_q[-1] == '"') or (raw_q[0] == "'" and raw_q[-1] == "'"))
            )
            needle = raw_q[1:-1].strip().lower() if is_quoted_exact else raw_q.lower()
            needle_vi = _norm_vi(needle)
            needle_compact = _compact(needle)

            # 1. TÌM KIẾM TUYỆT ĐỐI (Exact Match):
            # - Nếu bọc trong ngoặc kép "..." -> chỉ lấy sản phẩm chứa chính xác cụm từ
            if is_quoted_exact and needle:
                exact_quoted = []
                for product in items:
                    p_name = (product.name or "").lower()
                    p_sku = (product.sku or "").lower()
                    if needle in p_name or needle == p_sku or (needle_vi and needle_vi in _norm_vi(p_name)):
                        exact_quoted.append(product)
                items = exact_quoted
            else:
                # - Khớp tuyệt đối 100% mã SKU hoặc tên sản phẩm -> trả về ngay đúng sản phẩm đó
                exact_sku_or_name = [
                    p for p in items
                    if ((p.sku or "").strip().lower() == needle)
                    or ((p.name or "").strip().lower() == needle)
                    or (_norm_vi(p.name or "").strip() == needle_vi)
                ]
                if exact_sku_or_name:
                    items = exact_sku_or_name
                else:
                    # 2. TÌM KIẾM TƯƠNG ĐỐI THÔNG MINH (Không dấu tiếng Việt + Tách/gộp model + Sửa lỗi chính tả nhẹ)
                    # Tách các mã dính >=2 chữ cái + số như "rtx4060" -> "rtx 4060" (giữ nguyên mã 1 chữ + số như b760, i5, k70, z790)
                    expanded_q = re.sub(r"\b([a-z]{2,})(\d{3,})", r"\1 \2", needle_vi)
                    expanded_q = re.sub(r"[^\w\s]", " ", expanded_q)
                    stop_words = {
                        "cho", "cua", "va", "cac", "nhung", "voi", "trong", "tai", "boi", "la", "duoc", "san", "pham"
                    }
                    tokens = [t for t in expanded_q.split() if len(t) >= 2 and t not in stop_words]
                    if not tokens:
                        tokens = [t for t in re.sub(r"[^\w\s]", " ", needle_vi).split() if t]
                    model_tokens = [t for t in tokens if re.search(r"\d", t)]

                    # 2. TÌM KIẾM TƯƠNG ĐỐI (Khớp mọi cụm văn bản/số chứa trong tên sản phẩm hoặc SKU, xếp hạng thông minh)
                    if len(needle_vi) <= 2:
                        # Với 1-2 ký tự (vd "m", "i5", "70", "27"): vẫn cho phép chứa trong tên/SKU,
                        # nhưng xếp hạng cực rõ: Đầu tên > Đầu từ > Chứa trong tên/SKU
                        short_items: list[tuple[float, Product]] = []
                        pat_word_start = re.compile(r"\b" + re.escape(needle_vi))
                        is_numeric_q = needle_vi.isdigit()
                        for product in items:
                            p_name_vi = _norm_vi(product.name or "").strip()
                            p_sku = (product.sku or "").lower()
                            attrs = product.technical_attributes or {}
                            p_brand_vi = _norm_vi(str(attrs.get("brand") or "")).strip()

                            p_score = 0.0
                            if p_name_vi.startswith(needle_vi):
                                p_score += 5000
                            elif p_brand_vi and p_brand_vi.startswith(needle_vi):
                                p_score += 3800
                            elif pat_word_start.search(p_name_vi):
                                p_score += 2500
                            elif (is_numeric_q or len(needle_vi) == 2) and (needle_vi in p_name_vi):
                                p_score += 1000

                            if p_score > 0:
                                p_score += 200.0 / max(1, len(p_name_vi.split()))
                                short_items.append((p_score, product))

                        short_items.sort(key=lambda x: x[0], reverse=True)
                        items = [p for _, p in short_items]
                    else:
                        # 2.1. Nhận diện cụm từ đồng nghĩa tiếng Việt (tránh lỗi "card man hinh" ra Màn hình LCD!)
                        SYNONYM_PHRASES = [
                            (["card man hinh", "card do hoa", "card roi", "cac man hinh", "vga", "gpu"], {"gpu"}, "ct"),
                            (["bo mach chu", "bo mach", "mainboard"], {"motherboard", "mainboard"}, "ct"),
                            (["bo vi xu ly", "vi xu ly", "chip"], {"cpu"}, "ct"),
                            (["nguon may tinh", "bo nguon", "nguon pc", "nguon", "psu"], {"psu"}, "ct"),
                            (["vo thung may", "thung may", "vo may tinh", "vo may", "vo case"], {"case"}, "ct"),
                            (["tan nhiet nuoc", "tan nhiet khi", "tan nhiet", "cooler"], {"cooler", "cpu_cooler"}, "ct"),
                            (["o cung di dong", "o cung gan trong", "o cung", "o dia"], {"storage"}, "ct"),
                            (["bo nho trong", "bo nho ram", "bo nho"], {"ram"}, "ct"),
                            (["may tinh xach tay", "may xach tay", "laptop"], {"laptop"}, "cat"),
                            (["may tinh de ban", "pc lap san", "pc dong bo"], {"pc"}, "cat"),
                            (["man hinh", "monitor"], {"monitor"}, "ct"),
                            (["ban phim", "phim co", "keyboard"], {"keyboard"}, "ct"),
                            (["chuot", "mouse"], {"mouse"}, "ct"),
                            (["tai nghe", "headphone", "headset"], {"audio"}, "ct"),
                        ]

                        matched_ct_filter: set[str] = set()
                        matched_cat_filter: set[str] = set()
                        residual_q = needle_vi

                        for phrases, targets, kind in SYNONYM_PHRASES:
                            for ph in phrases:
                                if re.search(r"\b" + re.escape(ph) + r"\b", residual_q):
                                    if kind == "ct":
                                        matched_ct_filter |= targets
                                    else:
                                        matched_cat_filter |= targets
                                    residual_q = re.sub(r"\b" + re.escape(ph) + r"\b", " ", residual_q).strip()
                                    break

                        # Tách các mã dính >=2 chữ cái + 3 số trên phần từ khóa còn lại (vd "rtx4060" -> "rtx 4060", giữ nguyên "b760", "i5", "760")
                        if matched_ct_filter or matched_cat_filter:
                            res_exp = re.sub(r"\b([a-z]{2,})(\d{3,})", r"\1 \2", residual_q)
                            res_exp = re.sub(r"[^\w\s]", " ", res_exp)
                            residual_tokens = [t for t in res_exp.split() if len(t) >= 2 and t not in stop_words]
                        else:
                            residual_tokens = tokens

                        # Lọc ứng viên theo danh mục đồng nghĩa nếu phát hiện rõ cụm từ phần cứng
                        candidate_items = items
                        if matched_ct_filter or matched_cat_filter:
                            cat_filtered = []
                            for p in items:
                                p_ct = (p.component_type or "").lower().strip()
                                p_cat = (p.category or "").lower().strip()
                                p_pt = (p.product_type or "").lower().strip()
                                if (matched_ct_filter and p_ct in matched_ct_filter) or (
                                    matched_cat_filter and (p_cat in matched_cat_filter or p_pt in matched_cat_filter)
                                ):
                                    cat_filtered.append(p)
                            if cat_filtered:
                                candidate_items = cat_filtered

                        # Nếu khách chỉ gõ đúng tên danh mục đồng nghĩa (vd "card man hinh", "bo mach chu", "o cung")
                        if (matched_ct_filter or matched_cat_filter) and not residual_tokens:
                            items = candidate_items
                        else:
                            active_tokens = residual_tokens if (matched_ct_filter or matched_cat_filter) else tokens
                            active_model_tokens = [t for t in active_tokens if re.search(r"\d", t)]

                            # Tầng 1: Khớp ĐẦY ĐỦ tất cả cụm văn bản/số (AND / Substring) | Tầng 2: Khớp mờ (Fuzzy)
                            tier1_all_match: list[tuple[float, Product]] = []
                            tier2_partial_or_fuzzy: list[tuple[float, Product]] = []

                            for product in candidate_items:
                                p_name = (product.name or "").lower()
                                p_name_vi = _norm_vi(p_name)
                                p_name_compact = _compact(p_name)
                                p_sku = (product.sku or "").lower()
                                p_desc_vi = _norm_vi(product.description or "")
                                attrs = product.technical_attributes or {}
                                p_attrs_vi = _norm_vi(
                                    " ".join(str(v) for k, v in attrs.items() if k != "model3d" and isinstance(v, (str, int, float)))
                                )
                                p_cat_vi = _norm_vi(f"{product.category or ''} {product.component_type or ''} {product.product_type or ''}")

                                searchable_primary = f"{p_name_vi} {p_sku} {p_attrs_vi}"
                                name_words = re.findall(r"[a-z0-9]+", p_name_vi)

                                score = 0.0
                                matched_tokens = 0
                                fuzzy_hits = 0

                                # Chỉ khớp SKU một phần nếu từ khóa dài >= 6 ký tự (tránh số 2-5 chữ số như "4070", "4060", "760" khớp nhầm vào mã SKU 9 số!)
                                sku_partial_match = bool(p_sku and len(needle) >= 6 and needle in p_sku)
                                if sku_partial_match:
                                    score += 4000
                                if p_name_vi.startswith(needle_vi):
                                    score += 4500
                                elif re.search(r"\b" + re.escape(needle_vi), p_name_vi):
                                    score += 3500
                                elif needle in p_name:
                                    score += 2800
                                elif needle_vi in p_name_vi:
                                    score += 2500
                                elif len(needle_compact) >= 3 and needle_compact in p_name_compact:
                                    score += 2400

                                for tok in active_tokens:
                                    # Cho phép chứa trực tiếp trong tên sản phẩm (kể cả số 760 trong B760M, 134 trong 13400F, 4070 trong RTX 4070)
                                    # Chỉ khớp vào SKU khi token dài >= 6 ký tự (mã SKU thật)
                                    tok_word_start = bool(re.search(r"\b" + re.escape(tok), p_name_vi))
                                    tok_in_name = (tok in p_name_vi) or (len(tok) >= 6 and tok in p_sku)
                                    tok_in_attrs = tok in p_attrs_vi

                                    if tok_word_start:
                                        matched_tokens += 1
                                        score += 750
                                    elif tok_in_name:
                                        matched_tokens += 1
                                        score += 550
                                    elif tok_in_attrs and not tok.isdigit():
                                        matched_tokens += 1
                                        score += 300
                                    elif tok in p_cat_vi and not tok.isdigit():
                                        matched_tokens += 1
                                        score += 180
                                    elif len(tok) >= 4 and not tok.isdigit() and tok in p_desc_vi:
                                        matched_tokens += 1
                                        score += 80
                                    elif len(tok) >= 4 and not tok.isdigit():
                                        # Khớp mờ (typo tolerance: vd "logitec" -> "logitech", "corsar" -> "corsair")
                                        best_ratio = max(
                                            (difflib.SequenceMatcher(None, tok, w).ratio() for w in name_words if abs(len(w) - len(tok)) <= 2),
                                            default=0.0,
                                        )
                                        if best_ratio >= 0.78:
                                            fuzzy_hits += 1
                                            score += 350 * best_ratio

                                # Ưu tiên khớp mã số / model (4060, 4070, 760, 13400f, k70...) trong TÊN sản phẩm
                                if active_model_tokens:
                                    m_hits = sum(
                                        1 for m in active_model_tokens
                                        if m in p_name_vi or m in p_name_compact or (len(m) >= 6 and m in p_sku)
                                    )
                                    if m_hits == len(active_model_tokens):
                                        score += 1200
                                    elif m_hits == 0 and score < 2500:
                                        score -= 400

                                # Ưu tiên tên ngắn gọn, khớp tỷ lệ cao
                                if matched_tokens > 0 and name_words:
                                    score += (matched_tokens / max(1, len(name_words))) * 300

                                # Phân tầng: Đủ tất cả token (hoặc chứa nguyên cụm văn bản/số) vào Tầng 1; khớp mờ vào Tầng 2
                                if active_tokens and (matched_tokens == len(active_tokens) or score >= 2400):
                                    tier1_all_match.append((score, product))
                                elif (matched_tokens + fuzzy_hits) > 0 and score > 0:
                                    if (matched_tokens + fuzzy_hits) >= max(1, (len(active_tokens) + 1) // 2):
                                        tier2_partial_or_fuzzy.append((score, product))

                            if tier1_all_match:
                                tier1_all_match.sort(key=lambda x: x[0], reverse=True)
                                items = [p for _, p in tier1_all_match]
                            elif tier2_partial_or_fuzzy:
                                tier2_partial_or_fuzzy.sort(key=lambda x: x[0], reverse=True)
                                items = [p for _, p in tier2_partial_or_fuzzy]
                            else:
                                items = []
        if category:
            cat = category.lower().strip()
            if cat in ("accessory", "gear", "phukien"):
                items = [
                    p
                    for p in items
                    if (p.component_type and p.component_type.lower() in ACCESSORY_COMPONENT_TYPES)
                    or (p.category and p.category.lower() in ("accessory", "gear", "phukien"))
                ]
            elif cat == "monitor":
                items = [
                    p
                    for p in items
                    if (p.component_type and p.component_type.lower() == "monitor")
                    or (p.category and p.category.lower() == "monitor")
                ]
            elif cat in ("linhkien", "component"):
                # Linh kiện PC: CHỈ lấy đúng 9 nhóm linh kiện phần cứng Build PC (CPU, GPU, Mainboard, RAM, SSD/HDD, PSU, Case, Tản nhiệt, Combo)
                # Tuyệt đối không lấy Màn hình, Bàn phím, Chuột, Tai nghe, Thiết bị mạng, Phần mềm
                items = [
                    p
                    for p in items
                    if (p.component_type and p.component_type.lower() in PC_BUILD_COMPONENT_TYPES)
                ]
            elif cat in PC_BUILD_COMPONENT_TYPES or cat in ACCESSORY_COMPONENT_TYPES:
                target_set = {"cooler", "cpu_cooler"} if cat in ("cooler", "cpu_cooler") else {cat}
                items = [
                    p
                    for p in items
                    if (p.component_type and p.component_type.lower() in target_set)
                    or (p.category and p.category.lower() in target_set)
                ]
            else:
                items = [
                    p
                    for p in items
                    if (p.category and p.category.lower() == cat)
                    or (p.product_type and p.product_type.lower() == cat)
                    or (p.component_type and p.component_type.lower() == cat)
                ]
        if component_type:
            comp = component_type.lower().strip()
            target_set = {"cooler", "cpu_cooler"} if comp in ("cooler", "cpu_cooler") else {comp}
            items = [p for p in items if p.component_type and p.component_type.lower() in target_set]
        if product_type:
            pt = product_type.lower().strip()
            items = [p for p in items if p.product_type and p.product_type.lower() == pt]
        # Sắp xếp theo ID giảm dần khi KHÔNG tìm kiếm (duyệt trang chủ/danh mục)
        # Khi có từ khóa tìm kiếm (query), giữ nguyên thứ tự điểm liên quan (relevance score)
        if not query:
            items.sort(key=lambda p: p.id, reverse=True)
        return items

    def get_product(self, product_id: Any) -> Product | None:
        if product_id is None:
            return None
        # 1. Trực tiếp theo ID số nguyên
        try:
            int_id = int(product_id)
            if int_id in self.products:
                return self.products[int_id]
        except (ValueError, TypeError):
            pass

        # 2. Tra cứu theo SKU (áp dụng khi linh kiện từ PC Builder hoặc chuỗi SKU)
        str_id = str(product_id).strip()
        str_id_lower = str_id.lower()
        for p in self.products.values():
            if str(p.id) == str_id or (p.sku and str(p.sku).strip().lower() == str_id_lower):
                return p

        # 3. Tra cứu theo tên hoặc ID định dạng type_id
        for p in self.products.values():
            if p.name.strip().lower() == str_id_lower:
                return p

        # 4. Tra cứu dự phòng theo thuộc tính kỹ thuật hoặc khớp tên một phần (Neo4j / SKU fallback)
        for p in self.products.values():
            if p.technical_attributes:
                neo_id = str(p.technical_attributes.get("neo4j_id", "")).strip().lower()
                neo_sku = str(p.technical_attributes.get("sku", "")).strip().lower()
                if (neo_id and neo_id == str_id_lower) or (neo_sku and neo_sku == str_id_lower):
                    return p

        # 5. Nếu str_id là tên model (ví dụ "i5 12400f", "rtx 4060")
        if len(str_id_lower) >= 4:
            for p in self.products.values():
                if str_id_lower in p.name.lower():
                    return p

        return None

    def create_product(
        self,
        name: str,
        sku: str,
        price: float,
        category: str,
        stock: int,
        description: str,
        product_type: str = "laptop",
        component_type: str | None = None,
        technical_attributes: Dict[str, Any] | None = None,
        estimated_wattage: int = 0,
        image_urls: List[str] | None = None,
    ) -> Product:
        inferred_pt, inferred_ct, inferred_specs, inferred_watt = self._infer_product_meta(name, description)
        final_pt = product_type or inferred_pt
        if category == "linhkien" and final_pt == "laptop":
            final_pt = "component"
        elif category == "pc":
            final_pt = "pc"
        final_ct = component_type or inferred_ct
        merged_specs = {**(inferred_specs or {}), **(technical_attributes or {})}
        final_watt = estimated_wattage if estimated_wattage > 0 else inferred_watt

        p = self._add_product(
            name=name,
            sku=sku,
            price=int(round(float(price or 0))),
            category=category,
            stock=stock,
            description=description,
            product_type=final_pt,
            component_type=final_ct,
            technical_attributes=merged_specs,
            estimated_wattage=final_watt,
            image_urls=image_urls or [],
        )
        self._repair_and_normalize_store()
        self.persist()
        return p

    def update_product(
        self,
        product_id: int,
        name: str | None = None,
        price: float | None = None,
        stock: int | None = None,
        description: str | None = None,
        category: str | None = None,
        product_type: str | None = None,
        component_type: str | None = None,
        estimated_wattage: int | None = None,
        image_urls: List[str] | None = None,
        technical_attributes: Dict[str, Any] | None = None,
    ) -> Product | None:
        p = self.products.get(product_id)
        if not p:
            return None
        if name is not None:
            p.name = name
        if price is not None:
            p.price = int(round(float(price or 0)))
        if stock is not None:
            p.stock = stock
        if description is not None:
            p.description = description
        if category is not None:
            p.category = category
        if product_type is not None:
            p.product_type = product_type
        if component_type is not None:
            p.component_type = component_type
        if estimated_wattage is not None:
            p.estimated_wattage = estimated_wattage
        if image_urls is not None:
            p.image_urls = image_urls
        if technical_attributes is not None:
            p.technical_attributes = {**(p.technical_attributes or {}), **technical_attributes}
        self._repair_and_normalize_store()
        self.persist()
        return p

    def delete_product(self, product_id: int) -> bool:
        if product_id not in self.products:
            return False
        del self.products[product_id]
        self.persist()
        return True

    # ─────────────────── ORDER ───────────────────

    def create_order(self, user_id, phone, shipping_address, items, payment_method='cod', note: str = '', use_points: int = 0, coupon: "Coupon | None" = None) -> Order:
        for item in items:
            item.unit_price = int(round(float(item.unit_price or 0)))
        subtotal = int(round(sum(item.unit_price * item.qty for item in items)))
        total = subtotal

        discount_amount = 0
        if coupon:
            discount_amount = int(round(subtotal * coupon.discount_percent / 100))
            total -= discount_amount
            if getattr(coupon, "quantity", 0) > 0:
                coupon.quantity = max(0, int(coupon.quantity) - 1)
            coupon.used_count = int(getattr(coupon, "used_count", 0) or 0) + 1
            if coupon.quantity == 0:
                coupon.is_active = False
            # Đồng bộ trừ số lượng trong Kho Voucher của khách hàng và trên Vòng quay
            for uv in self.user_vouchers:
                if uv.get("user_id") == user_id and str(uv.get("code", "")).upper() == coupon.code.upper():
                    if int(uv.get("quantity", 1)) > 1:
                        uv["quantity"] = int(uv["quantity"]) - 1
                    else:
                        uv["is_used"] = True
                    break
            for sp in self.spin_prizes:
                if str(sp.get("code", "")).upper() == coupon.code.upper():
                    sp["quantity"] = coupon.quantity

        user = self.get_user(user_id)
        points_used = 0
        if user and use_points > 0:
            # Quy tắc chuẩn: 1 điểm = 1,000 VND khi áp dụng trừ tiền thanh toán (50 điểm = 50,000 VND)
            points_used = min(int(use_points), int(user.points), int(-(-total // 1000)))
            points_used = max(points_used, 0)
            user.points -= points_used
            total = max(0, int(round(total - points_used * 1000)))

        total = int(round(max(0, total)))
        # Điểm thưởng tích lũy (10.000 VND = 1 điểm) CHỈ được cộng khi đơn hàng hoàn thành (đã thanh toán & đã giao hàng 'delivered')
        points_earned = 0
        if user:
            if phone and phone.strip():
                user.phone = phone.strip()
            if shipping_address and shipping_address.strip():
                clean_addr = shipping_address.strip()
                if not hasattr(user, "addresses") or user.addresses is None:
                    user.addresses = []
                if clean_addr in user.addresses:
                    user.addresses.remove(clean_addr)
                user.addresses.insert(0, clean_addr)

        new_order_id = next(self._order_id)
        prefix = os.getenv("SEPAY_PAYMENT_PREFIX", "DH").strip().upper() or "DH"
        payment_code = f"{prefix}{new_order_id:06d}"

        # Liên kết used_order_id = new_order_id vào bảng user_vouchers nếu khách hàng dùng voucher hoặc quà tặng
        effective_coupon_code = coupon.code.upper() if coupon else ""
        if not effective_coupon_code and "[Quà tặng kèm:" in str(note or ""):
            for sp in self.spin_prizes:
                if sp.get("title") and str(sp["title"]).lower() in str(note).lower():
                    effective_coupon_code = str(sp.get("code") or "").strip().upper()
                    if int(sp.get("quantity", 0)) > 0:
                        sp["quantity"] = int(sp["quantity"]) - 1
                    c_gift = self.coupons.get(effective_coupon_code)
                    if c_gift:
                        c_gift.quantity = sp.get("quantity", c_gift.quantity)
                        c_gift.used_count = int(getattr(c_gift, "used_count", 0) or 0) + 1
                    break

        if effective_coupon_code:
            sp_match = next((sp for sp in self.spin_prizes if str(sp.get("code") or "").upper() == effective_coupon_code), None)
            uv_target = next(
                (
                    uv for uv in self.user_vouchers
                    if isinstance(uv, dict)
                    and uv.get("user_id") == user_id
                    and str(uv.get("code") or "").upper() == effective_coupon_code
                    and not uv.get("used_order_id")
                ),
                None,
            )
            if uv_target:
                uv_target["is_used"] = True
                uv_target["used_order_id"] = new_order_id
                uv_target["prize_id"] = uv_target.get("prize_id") or (sp_match.get("id") if sp_match else None)
                uv_target["coupon_code"] = effective_coupon_code
            else:
                next_uv_id = max([int(u.get("id") or 0) for u in self.user_vouchers if isinstance(u, dict)] or [0]) + 1
                c_match = self.coupons.get(effective_coupon_code)
                self.user_vouchers.insert(
                    0,
                    {
                        "id": next_uv_id,
                        "user_id": user_id,
                        "prize_id": sp_match.get("id") if sp_match else None,
                        "coupon_code": effective_coupon_code,
                        "code": effective_coupon_code,
                        "type": sp_match.get("type", "coupon") if sp_match else "coupon",
                        "shortLabel": sp_match.get("shortLabel", effective_coupon_code) if sp_match else effective_coupon_code,
                        "title": (sp_match.get("title") if sp_match else (c_match.description if c_match else effective_coupon_code)),
                        "description": (sp_match.get("description") if sp_match else (c_match.description if c_match else "")),
                        "discountPercent": int(c_match.discount_percent if c_match else 0),
                        "minOrder": int(round(float(c_match.min_order if c_match else 0))),
                        "points": 0,
                        "quantity": 1,
                        "is_used": True,
                        "used_order_id": new_order_id,
                        "won_at": datetime.now().isoformat(),
                    },
                )

        order = Order(
            id=new_order_id,
            user_id=user_id,
            phone=phone,
            shipping_address=shipping_address,
            items=items,
            status="pending",
            total_price=total,
            payment_method=payment_method,
            note=note,
            coupon_code=effective_coupon_code,
            discount_amount=discount_amount,
            points_used=points_used,
            points_earned=points_earned if user else 0,
            payment_code=payment_code,
            payment_status="unpaid",
            paid_amount=0,
            paid_at="",
        )
        self.orders[order.id] = order
        self.persist()
        return order

    def list_orders_for_user(self, user_id: int) -> List[Order]:
        return [o for o in self.orders.values() if o.user_id == user_id]

    def list_orders(self) -> List[Order]:
        return list(self.orders.values())

    def get_order(self, order_id: int) -> Order | None:
        return self.orders.get(order_id)

    def check_and_award_order_points(self, order: Order) -> int:
        """
        Cộng điểm thưởng tích lũy với tỷ lệ 10.000 VND = 1 điểm CHỈ KHI đơn hàng đã hoàn thành:
        - Trạng thái đơn hàng đã giao thành công (order.status == 'delivered')
        - Và trạng thái thanh toán đã hoàn tất (order.payment_status == 'paid').
          Lưu ý: Nếu là đơn COD hoặc đơn thường khi Admin xác nhận 'delivered' (đã giao & thu tiền)
          thì hệ thống tự động cập nhật payment_status = 'paid' và cộng điểm thưởng ngay.
        """
        if not order:
            return 0
        if order.status == "delivered":
            if getattr(order, "payment_status", "unpaid") != "paid":
                order.payment_status = "paid"
                order.paid_amount = int(round(float(order.total_price or 0)))
                if not getattr(order, "paid_at", ""):
                    order.paid_at = datetime.now().isoformat()

        is_completed = (order.status == "delivered" and getattr(order, "payment_status", "unpaid") == "paid")
        if not is_completed:
            return 0

        if int(getattr(order, "points_earned", 0) or 0) > 0:
            return 0

        earned = int(round(float(order.total_price or 0))) // 10000
        if earned <= 0:
            return 0

        order.points_earned = earned
        user = self.get_user(order.user_id)
        if user:
            user.points = int(getattr(user, "points", 0) or 0) + earned
            pcode = getattr(order, "payment_code", "") or f"DH{int(order.id):06d}"
            self.create_notification(
                title=f"Tích lũy +{earned:,} điểm thưởng từ đơn hàng #{order.id}",
                message=(
                    f"Đơn hàng #{order.id} ({pcode}) đã hoàn thành (đã thanh toán & giao hàng thành công). "
                    f"Bạn được cộng +{earned:,} điểm thưởng (10.000đ = 1 điểm) vào tài khoản! "
                    f"Sử dụng điểm ở lần mua tiếp theo với quy đổi 1 điểm = 100đ."
                ),
                noti_type="reward",
                user_id=order.user_id,
                link="/profile",
                created_by="system",
                persist_now=False,
            )
        return earned

    def update_order_status(self, order_id: int, status: str) -> Order | None:
        order = self.orders.get(order_id)
        if not order:
            return None
        prev_status = order.status
        # Restore stock + refund/revoke points + restore coupon & user_voucher when cancelling
        if status == 'cancelled' and prev_status != 'cancelled':
            for item in order.items:
                product = self.products.get(item.product_id)
                if product:
                    product.stock += item.qty
            user = self.get_user(order.user_id)
            if user:
                user.points = max(0, int(user.points or 0) + int(order.points_used or 0) - int(order.points_earned or 0))
            order.points_earned = 0
            cc = str(getattr(order, 'coupon_code', '') or '').strip().upper()
            if cc:
                c_obj = self.get_coupon(cc)
                if c_obj:
                    c_obj.quantity = int(getattr(c_obj, 'quantity', 0) or 0) + 1
                    c_obj.used_count = max(0, int(getattr(c_obj, 'used_count', 0) or 0) - 1)
                    if c_obj.quantity > 0:
                        c_obj.is_active = True
                    for sp in self.spin_prizes:
                        if str(sp.get('code', '')).upper() == cc:
                            sp['quantity'] = c_obj.quantity
                for uv in self.user_vouchers:
                    if isinstance(uv, dict) and uv.get('user_id') == order.user_id and str(uv.get('code', '')).upper() == cc and uv.get('is_used'):
                        uv['is_used'] = False
                        uv['quantity'] = max(1, int(uv.get('quantity', 0) or 0) + 1)
                        break
        order.status = status
        # Kiểm tra và cộng điểm thưởng (10.000đ = 1 điểm) nếu đơn đã hoàn thành (paid + delivered)
        earned_now = self.check_and_award_order_points(order)
        if prev_status != status and status in ("processing", "shipped", "delivered", "cancelled") and earned_now == 0:
            status_vn = {
                "processing": "đã được xác nhận và đang đóng gói xuất kho",
                "shipped": "đang được bàn giao cho đơn vị vận chuyển đến địa chỉ của bạn",
                "delivered": "đã giao hàng thành công",
                "cancelled": "đã được hủy theo yêu cầu",
            }.get(status, status)
            pcode = getattr(order, "payment_code", "") or f"DH{int(order.id):06d}"
            self.create_notification(
                title=f"Cập nhật trạng thái đơn hàng #{order.id}",
                message=f"Đơn hàng #{order.id} ({pcode}) của bạn {status_vn}.",
                noti_type="order",
                user_id=order.user_id,
                link="/orders",
                created_by="system",
                persist_now=False,
            )
        self.persist()
        return order

    # ─────────────────── REVIEW ───────────────────

    def create_review(self, product_id, user_id, user_name, rating, comment) -> Review:
        r = Review(id=next(self._review_id), product_id=product_id, user_id=user_id,
                   user_name=user_name, rating=rating, comment=comment)
        self.reviews[r.id] = r
        self.persist()
        return r

    def get_reviews_for_product(self, product_id: int) -> List[Review]:
        return [r for r in self.reviews.values() if r.product_id == product_id]

    def list_all_reviews(self) -> List[Review]:
        return sorted(list(self.reviews.values()), key=lambda r: r.id, reverse=True)

    def get_review_by_user_product(self, user_id, product_id) -> Review | None:
        return next((r for r in self.reviews.values() if r.user_id == user_id and r.product_id == product_id), None)

    def delete_review(self, review_id: int) -> bool:
        if review_id not in self.reviews:
            return False
        del self.reviews[review_id]
        self.persist()
        return True

    # ─────────────────── COUPON ───────────────────

    def create_coupon(self, code: str, discount_percent: int, min_order: float, description: str, quantity: int = 100) -> Coupon:
        c = Coupon(
            code=code.upper(),
            discount_percent=int(discount_percent),
            min_order=int(round(float(min_order or 0))),
            description=description,
            quantity=max(0, int(quantity)),
            is_active=int(quantity) > 0,
        )
        self.coupons[c.code] = c
        # Đồng bộ số lượng sang Vòng quay nếu mã này đang nằm trên Vòng quay
        for sp in self.spin_prizes:
            if str(sp.get("code", "")).upper() == c.code:
                sp["quantity"] = c.quantity
                sp["discountPercent"] = c.discount_percent
                sp["minOrder"] = c.min_order
        self.persist()
        return c

    def update_coupon(
        self,
        code: str,
        discount_percent: int | None = None,
        min_order: float | None = None,
        description: str | None = None,
        quantity: int | None = None,
        is_active: bool | None = None,
    ) -> Coupon | None:
        c = self.coupons.get(code.upper())
        if not c:
            return None
        if discount_percent is not None:
            c.discount_percent = int(discount_percent)
        if min_order is not None:
            c.min_order = int(round(float(min_order)))
        if description is not None:
            c.description = description
        if quantity is not None:
            c.quantity = max(0, int(quantity))
            if c.quantity > 0 and is_active is None:
                c.is_active = True
        if is_active is not None:
            c.is_active = bool(is_active)
        for sp in self.spin_prizes:
            if str(sp.get("code", "")).upper() == c.code:
                sp["quantity"] = c.quantity
                sp["discountPercent"] = c.discount_percent
                sp["minOrder"] = c.min_order
        self.persist()
        return c

    def get_coupon(self, code: str) -> Coupon | None:
        return self.coupons.get(code.upper())

    def list_coupons(self) -> List[Coupon]:
        return list(self.coupons.values())

    def delete_coupon(self, code: str) -> bool:
        c = code.upper()
        if c in self.coupons:
            del self.coupons[c]
            self.persist()
            return True
        return False

    # ─────────────────── SUPPORT TICKET ───────────────────

    def create_support_ticket(self, user_id: int, user_name: str, order_id: int, subject: str, message: str) -> SupportTicket:
        t = SupportTicket(id=next(self._ticket_id), user_id=user_id, user_name=user_name, order_id=order_id, subject=subject, message=message)
        self.support_tickets[t.id] = t
        self.persist()
        return t

    def list_support_tickets(self) -> List[SupportTicket]:
        return list(self.support_tickets.values())

    def update_ticket_status(self, ticket_id: int, status: str) -> SupportTicket | None:
        t = self.support_tickets.get(ticket_id)
        if t:
            t.status = status
            self.persist()
            return t
        return None

    # ─────────────────── EXTRA ───────────────────

    def add_subscriber(self, email: str) -> None:
        if email not in self.subscribers:
            self.subscribers.append(email)
            self.persist()

    def get_user_notifications(self, user_id: int | None = None) -> List[Dict[str, Any]]:
        items = [
            n for n in self.notifications
            if n.get("user_id") is None or (user_id is not None and int(n.get("user_id")) == int(user_id))
        ]
        return sorted(items, key=lambda x: int(x.get("id") or 0), reverse=True)

    def create_notification(
        self,
        title: str,
        message: str,
        noti_type: str = "system",
        user_id: int | None = None,
        link: str = "",
        created_by: str = "admin@techshop.vn",
        persist_now: bool = True,
    ) -> Dict[str, Any]:
        next_id = max([int(n.get("id") or 0) for n in self.notifications if isinstance(n, dict)] or [0]) + 1
        uid_int = int(user_id) if (user_id is not None and str(user_id).isdigit() and int(user_id) in self.users) else None
        clean_title = (title or "Thông báo từ hệ thống TechShop").strip()
        clean_msg = (message or "").strip()
        clean_type = (noti_type or "system").strip().lower()
        if clean_type not in ("system", "promo", "order", "reward"):
            clean_type = "system"
        noti = {
            "id": next_id,
            "user_id": uid_int,
            "title": clean_title,
            "message": clean_msg,
            "text": clean_msg,
            "type": clean_type,
            "target_type": "user" if uid_int is not None else "all",
            "link": (link or "").strip(),
            "is_read": False,
            "created_by": (created_by or "admin@techshop.vn").strip(),
            "created_at": datetime.now().isoformat(),
        }
        self.notifications.insert(0, noti)
        if persist_now:
            self.persist()
        return noti

    def update_notification(self, noti_id: int, **kwargs) -> Dict[str, Any] | None:
        target = next((n for n in self.notifications if int(n.get("id") or 0) == int(noti_id)), None)
        if not target:
            return None
        if "title" in kwargs and kwargs["title"] is not None:
            target["title"] = str(kwargs["title"]).strip()
        if "message" in kwargs and kwargs["message"] is not None:
            msg_s = str(kwargs["message"]).strip()
            target["message"] = msg_s
            target["text"] = msg_s
        if "type" in kwargs and kwargs["type"] is not None:
            target["type"] = str(kwargs["type"]).strip().lower()
        if "link" in kwargs and kwargs["link"] is not None:
            target["link"] = str(kwargs["link"]).strip()
        if "is_read" in kwargs and kwargs["is_read"] is not None:
            target["is_read"] = bool(kwargs["is_read"])
        if "user_id" in kwargs:
            uid_v = kwargs["user_id"]
            uid_int = int(uid_v) if (uid_v is not None and str(uid_v).isdigit() and int(uid_v) in self.users) else None
            target["user_id"] = uid_int
            target["target_type"] = "user" if uid_int is not None else "all"
        self.persist()
        return target

    def delete_notification(self, noti_id: int) -> bool:
        before = len(self.notifications)
        self.notifications = [n for n in self.notifications if int(n.get("id") or 0) != int(noti_id)]
        if len(self.notifications) < before:
            self.persist()
            return True
        return False

    def add_user_address(self, user_id: int, address: str) -> bool:
        user = self.get_user(user_id)
        if user:
            if address not in user.addresses:
                user.addresses.append(address)
            return True
        return False

    def search_warranty(self, phone_or_order_id: str) -> List[Dict[str, Any]]:
        results = []
        term = str(phone_or_order_id or "").strip()
        if not term:
            return results

        def _mask_phone(ph: str) -> str:
            s = str(ph or "").strip()
            if len(s) >= 7:
                return f"{s[:3]}***{s[-3:]}"
            return "***"

        def _mask_address(addr: str) -> str:
            s = str(addr or "").strip()
            if not s:
                return "Bảo mật địa chỉ khách hàng"
            parts = [p.strip() for p in s.split(",") if p.strip()]
            if len(parts) >= 2:
                return f"***, {', '.join(parts[-2:])}"
            return "Đã xác thực thông tin giao nhận (Bảo mật theo Nghị định 13/2023/NĐ-CP)"

        for order in self.orders.values():
            pcode = (getattr(order, "payment_code", "") or f"DH{order.id:06d}").upper()
            match_order_id = str(order.id) == term or pcode == term.upper()
            match_phone = order.phone == term or (len(term) >= 6 and term in order.phone)
            if match_order_id or match_phone:
                customer = self.get_user(order.user_id)
                customer_name = customer.full_name if customer else "Khách hàng"
                try:
                    created_dt = datetime.fromisoformat(order.created_at) if order.created_at else datetime.now()
                except Exception:
                    created_dt = datetime.now()

                for idx, item in enumerate(order.items):
                    p_name_lower = item.product_name.lower()
                    if "laptop" in p_name_lower or "pc" in p_name_lower:
                        warranty_months = 24
                    elif "vga" in p_name_lower or "rtx" in p_name_lower or "cpu" in p_name_lower or "mainboard" in p_name_lower or "ram" in p_name_lower:
                        warranty_months = 36
                    else:
                        warranty_months = 12

                    expiry_dt = created_dt + timedelta(days=int(warranty_months * 30.4))
                    now = datetime.now()
                    is_active = now <= expiry_dt
                    days_remaining = max(0, (expiry_dt - now).days) if is_active else 0
                    total_days = max(1, (expiry_dt - created_dt).days)
                    days_used = max(0, (now - created_dt).days)
                    percent_used = min(100, max(0, int((days_used / total_days) * 100)))

                    serial = f"SN-LT-{order.id:03d}-{item.product_id:03d}-{idx+1:02d}"

                    results.append({
                        "order_id": order.id,
                        "product_id": item.product_id,
                        "product_name": item.product_name,
                        "unit_price": item.unit_price,
                        "qty": item.qty,
                        "phone": _mask_phone(order.phone),
                        "customer_name": customer_name,
                        "created_at": order.created_at,
                        "start_date": created_dt.strftime("%d/%m/%Y"),
                        "expiry_date": expiry_dt.strftime("%d/%m/%Y"),
                        "warranty_months": warranty_months,
                        "serial_number": serial,
                        "is_active": is_active,
                        "status": "active" if is_active else "expired",
                        "status_label": "Còn hạn bảo hành chính hãng" if is_active else "Hết hạn bảo hành",
                        "remaining_days": days_remaining,
                        "percent_used": percent_used,
                        "warranty_type": "Bảo hành 1 đổi 1 trong 30 ngày & BH hãng " + str(warranty_months) + " tháng",
                        "shipping_address": _mask_address(order.shipping_address),
                    })
        return results

    def create_preorder(self, user_id: int, product_id: int, phone: str) -> PreOrder:
        po = PreOrder(
            id=next(self._preorder_id),
            user_id=user_id,
            product_id=product_id,
            phone=phone
        )
        self.preorders[po.id] = po
        self.persist()
        return po

    def create_appointment(self, user_name: str, phone: str, store_location: str, date: str, time: str) -> StoreAppointment:
        apt = StoreAppointment(
            id=next(self._appointment_id),
            user_name=user_name,
            phone=phone,
            store_location=store_location,
            date=date,
            time=time
        )
        self.appointments[apt.id] = apt
        self.persist()
        return apt

    def get_user_tier(self, user_id: int) -> str:
        total_spent = sum(order.total_price for order in self.orders.values() if order.user_id == user_id and order.status != 'cancelled')
        if total_spent >= 50000000:
            return 'Kim Cương'
        elif total_spent >= 20000000:
            return 'Vàng'
        return 'Bạc'

    def get_analytics_summary(self) -> Dict[str, Any]:
        revenue_by_category = {}
        customer_spending = {}
        
        for order in self.orders.values():
            if order.status != 'cancelled':
                if order.user_id not in customer_spending:
                    customer_spending[order.user_id] = 0
                customer_spending[order.user_id] += order.total_price
                
                for item in order.items:
                    product = self.get_product(item.product_id)
                    if product:
                        cat = product.category
                        if cat not in revenue_by_category:
                            revenue_by_category[cat] = 0
                        revenue_by_category[cat] += item.qty * item.unit_price

        top_customers_ids = sorted(customer_spending.keys(), key=lambda uid: customer_spending[uid], reverse=True)[:5]
        top_customers = []
        for uid in top_customers_ids:
            u = self.get_user(uid)
            top_customers.append({
                "user_id": uid,
                "name": u.full_name if u else "Unknown",
                "total_spent": customer_spending[uid]
            })

        return {
            "revenue_by_category": revenue_by_category,
            "top_customers": top_customers
        }

    # ── Quản lý phiên hội thoại & Memory của từng khách hàng (Tích hợp MongoDB techshop) ──
    def _get_mongo_collection(self, col_name: str):
        try:
            from app.services.pg_sync import _get_mongo_client
            client = _get_mongo_client()
            if client is not None:
                return client["techshop"][col_name]
        except Exception:
            pass
        return None

    def get_user_chat_sessions(self, user_id: int) -> List[Dict[str, Any]]:
        # 1. Ưu tiên đọc từ MongoDB collection chat_sessions
        col = self._get_mongo_collection("chat_sessions")
        if col is not None:
            try:
                cursor = col.find({"$or": [{"user_id": int(user_id)}, {"user_id": str(user_id)}]}).sort("updated_at", -1)
                mongo_sessions = []
                for doc in cursor:
                    s_id = str(doc.get("id") or doc.get("_id"))
                    clean_doc = {
                        "id": s_id,
                        "user_id": user_id,
                        "title": doc.get("title", "Tư vấn phần cứng"),
                        "messages": doc.get("messages", []),
                        "created_at": doc.get("created_at", ""),
                        "updated_at": doc.get("updated_at", "")
                    }
                    mongo_sessions.append(clean_doc)
                    self.chat_sessions[s_id] = clean_doc
                if mongo_sessions:
                    return mongo_sessions
            except Exception as e:
                pass

        # 2. Fallback sang self.chat_sessions
        sessions = [s for s in self.chat_sessions.values() if s.get("user_id") == user_id]
        sessions.sort(key=lambda x: x.get("updated_at", ""), reverse=True)
        return sessions

    def get_chat_session(self, session_id: str, user_id: int) -> Optional[Dict[str, Any]]:
        col = self._get_mongo_collection("chat_sessions")
        if col is not None:
            try:
                doc = col.find_one({"$or": [{"_id": str(session_id)}, {"id": str(session_id)}]})
                if doc:
                    s_uid = doc.get("user_id")
                    if str(s_uid) == str(user_id):
                        clean_doc = {
                            "id": str(session_id),
                            "user_id": user_id,
                            "title": doc.get("title", "Tư vấn phần cứng"),
                            "messages": doc.get("messages", []),
                            "created_at": doc.get("created_at", ""),
                            "updated_at": doc.get("updated_at", "")
                        }
                        self.chat_sessions[session_id] = clean_doc
                        return clean_doc
            except Exception:
                pass

        s = self.chat_sessions.get(session_id)
        if s and str(s.get("user_id")) == str(user_id):
            return s
        return None

    def save_chat_session(self, session_id: str, user_id: int, title: str, messages: List[Dict[str, Any]]) -> Dict[str, Any]:
        now = datetime.now().isoformat()
        existing = self.chat_sessions.get(session_id)
        created_at = existing.get("created_at", now) if existing else now
        session_data = {
            "id": session_id,
            "user_id": user_id,
            "title": title or "Tư vấn phần cứng",
            "messages": messages,
            "created_at": created_at,
            "updated_at": now
        }
        self.chat_sessions[session_id] = session_data

        # Đồng bộ tức thì xuống MongoDB collection chat_sessions
        col = self._get_mongo_collection("chat_sessions")
        if col is not None:
            try:
                mongo_doc = {**session_data, "_id": str(session_id)}
                col.replace_one({"_id": str(session_id)}, mongo_doc, upsert=True)
            except Exception as e:
                print(f"[MONGO_MEMORY] Warning saving chat session to MongoDB: {e}")

        self.persist()
        return session_data

    def delete_chat_session(self, session_id: str, user_id: int) -> bool:
        s = self.chat_sessions.get(session_id)
        is_owner = s and str(s.get("user_id")) == str(user_id)
        
        # Xóa trên MongoDB
        col = self._get_mongo_collection("chat_sessions")
        if col is not None:
            try:
                col.delete_one({"_id": str(session_id)})
            except Exception:
                pass

        if s and is_owner:
            del self.chat_sessions[session_id]
            self.persist()
            return True
        return False

    def get_user_memory(self, user_id: int) -> Dict[str, Any]:
        col = self._get_mongo_collection("user_memories")
        if col is not None:
            try:
                doc = col.find_one({"$or": [{"_id": str(user_id)}, {"user_id": int(user_id)}, {"_id": int(user_id)}]})
                if doc:
                    doc.pop("_id", None)
                    doc["user_id"] = user_id
                    self.user_memories[user_id] = doc
                    return doc
            except Exception:
                pass

        return self.user_memories.get(user_id, {
            "user_id": user_id,
            "owned_components": [],
            "preferred_budget": None,
            "primary_use_case": None,
            "key_insights": [],
            "updated_at": None
        })

    def update_user_memory(self, user_id: int, memory_data: Dict[str, Any]) -> Dict[str, Any]:
        mem = self.get_user_memory(user_id)
        mem.update(memory_data)
        mem["user_id"] = user_id
        mem["updated_at"] = datetime.now().isoformat()
        self.user_memories[user_id] = mem

        # Đồng bộ tức thì xuống MongoDB collection user_memories
        col = self._get_mongo_collection("user_memories")
        if col is not None:
            try:
                mongo_doc = {**mem, "_id": str(user_id)}
                col.replace_one({"_id": str(user_id)}, mongo_doc, upsert=True)
            except Exception as e:
                print(f"[MONGO_MEMORY] Warning updating user memory to MongoDB: {e}")

        self.persist()
        return mem

    # ─────────────────── SEPAY PAYMENTS & AUDIT ───────────────────

    def find_sepay_tx_by_sepay_id(self, sepay_id: int) -> SepayTransaction | None:
        for tx in self.sepay_transactions.values():
            if int(tx.sepay_id) == int(sepay_id):
                return tx
        return None

    def find_order_by_payment_code(self, code_or_id: str | int) -> Order | None:
        if code_or_id is None:
            return None
        raw = str(code_or_id).strip().upper()
        if not raw:
            return None
        for o in self.orders.values():
            if (o.payment_code or "").upper() == raw:
                return o
        m = re.match(r"^(?:DH|LAP)\d{0,8}?0*(\d+)$", raw)
        if m:
            oid = int(m.group(1))
            return self.orders.get(oid)
        if raw.isdigit():
            return self.orders.get(int(raw))
        return None

    def list_sepay_transactions(self, order_id: int | None = None, status: str | None = None) -> List[SepayTransaction]:
        items = list(self.sepay_transactions.values())
        if order_id is not None:
            items = [t for t in items if t.order_id == order_id]
        if status and status != "all":
            items = [t for t in items if t.verification_status == status]
        return sorted(items, key=lambda x: x.id, reverse=True)

    def add_payment_audit_log(
        self,
        event_type: str,
        action: str,
        actor: str = "system",
        sepay_id: int | None = None,
        order_id: int | None = None,
        reason: str = "",
        metadata: Dict[str, Any] | None = None,
    ) -> PaymentAuditLog:
        log = PaymentAuditLog(
            id=next(self._payment_audit_id),
            event_type=event_type,
            sepay_id=sepay_id,
            order_id=order_id,
            actor=actor,
            action=action,
            reason=reason,
            metadata=metadata or {},
        )
        self.payment_audit_logs.append(log)
        if len(self.payment_audit_logs) > 300:
            self.payment_audit_logs = self.payment_audit_logs[-300:]
        self.persist()
        return log

    # ─────────────────── PROMOTIONS & BANNER CAMPAIGNS ───────────────────

    def _seed_default_promotions(self) -> None:
        p1 = Promotion(
            id=next(self._promotion_id),
            title="Siêu Hội Công Nghệ & AI - Giảm Đến 30%",
            subtitle="Sắm Laptop Gaming, Card Đồ Họa RTX 40 Series & Dàn PC AI với giá ưu đãi cực khủng.",
            description="Chào mừng mùa mua sắm công nghệ lớn nhất năm tại TechShop! Giảm ngay tới 30% cho hàng loạt sản phẩm cao cấp, tặng kèm quà tặng độc quyền và hỗ trợ trả góp 0%.",
            badge_text="SIÊU SALE CÔNG NGHỆ • GIẢM ĐẾN 30%",
            image_url="/assets/images/laptop_hero.png",
            cta_text="Săn Deal Laptop & PC Ngay",
            cta_link="/products?category=laptop",
            coupon_code="TECHSHOP30",
            discount_percent=30,
            theme_class="theme-fire",
            accent_color="#f43f5e",
            is_active=True,
            sent_email_count=38,
            created_at=datetime.now().isoformat(),
        )
        p2 = Promotion(
            id=next(self._promotion_id),
            title="Đại Tiệc Linh Kiện PC & Build Máy Tặng Quà",
            subtitle="Tự build cấu hình PC 3D nhận voucher giảm 15% và miễn phí lắp ráp tận nơi.",
            description="Ưu đãi linh kiện chính hãng bảo hành đến 36 tháng. Miễn phí công lắp ráp và gói vệ sinh dàn máy trọn đời khi mua combo CPU, Mainboard, RAM và VGA.",
            badge_text="BUILD PC THẢ GA • NHẬN QUÀ LIỀN TAY",
            image_url="/assets/images/pc_hero.png",
            cta_text="Trải Nghiệm Build PC Ngay",
            cta_link="/builder",
            coupon_code="BUILDPC15",
            discount_percent=15,
            theme_class="theme-builder",
            accent_color="#38bdf8",
            is_active=True,
            sent_email_count=38,
            created_at=datetime.now().isoformat(),
        )
        self.promotions[p1.id] = p1
        self.promotions[p2.id] = p2

    def create_promotion(
        self,
        title: str,
        subtitle: str = "",
        description: str = "",
        badge_text: str = "SIÊU ƯU ĐÃI",
        image_url: str = "",
        cta_text: str = "Săn Deal Ngay",
        cta_link: str = "/products",
        coupon_code: str = "",
        discount_percent: int = 0,
        start_date: str = "",
        end_date: str = "",
        theme_class: str = "theme-fire",
        accent_color: str = "#f43f5e",
        is_active: bool = True,
        sent_email_count: int = 0,
    ) -> Promotion:
        pid = next(self._promotion_id)
        p = Promotion(
            id=pid,
            title=title.strip(),
            subtitle=subtitle.strip(),
            description=description.strip(),
            badge_text=badge_text.strip() or "SIÊU ƯU ĐÃI",
            image_url=image_url.strip(),
            cta_text=cta_text.strip() or "Khám Phá Ngay",
            cta_link=cta_link.strip() or "/products",
            coupon_code=(coupon_code or "").strip().upper(),
            discount_percent=int(discount_percent or 0),
            start_date=start_date.strip(),
            end_date=end_date.strip(),
            theme_class=theme_class or "theme-fire",
            accent_color=accent_color or "#f43f5e",
            is_active=bool(is_active),
            sent_email_count=int(sent_email_count or 0),
        )
        self.promotions[p.id] = p
        self.persist()
        return p

    def update_promotion(self, promo_id: int, **kwargs) -> Optional[Promotion]:
        p = self.promotions.get(promo_id)
        if not p:
            return None
        for key, val in kwargs.items():
            if hasattr(p, key) and val is not None:
                setattr(p, key, val)
        self.persist()
        return p

    def get_promotion(self, promo_id: int) -> Optional[Promotion]:
        return self.promotions.get(promo_id)

    def list_promotions(self, active_only: bool = False) -> List[Promotion]:
        promos = list(self.promotions.values())
        if active_only:
            promos = [p for p in promos if p.is_active]
        return sorted(promos, key=lambda x: x.id, reverse=True)

    def delete_promotion(self, promo_id: int) -> bool:
        if promo_id in self.promotions:
            del self.promotions[promo_id]
            self.persist()
            return True
        return False

store = InMemoryStore()
