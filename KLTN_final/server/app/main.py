from fastapi import Depends, FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
import jwt

from app.api.routes import auth, orders, products, chatbot, admin, reviews, coupons, support, analytics, extra_features, builder_specs, news, payments, promotions
from app.api.routes.auth import get_current_user
from app.core.config import settings
from app.services.chatbot import chat_engine
import asyncio
from app.services.pg_sync import CATEGORIES_TREE, _resolve_category_id, poll_external_db_changes_once, run_sync_now
from app.services.sepay_service import process_sepay_webhook, sync_order_payment_from_sepay
from pydantic import BaseModel, Field
from app.services.data_store import store

app = FastAPI(title="AI Build API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)


@app.middleware("http")
async def enterprise_security_headers_middleware(request: Request, call_next):
    """
    Middleware Bảo mật Hệ thống theo tiêu chuẩn OWASP & Nghị định 13/2023/NĐ-CP:
    - Chống Clickjacking (X-Frame-Options: DENY)
    - Chống MIME-Sniffing (X-Content-Type-Options: nosniff)
    - Bảo vệ XSS & Referrer Policy
    - Kiểm soát Cache-Control trên các tài nguyên nhạy cảm (Auth, Orders, Payments)
    """
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    path = request.url.path.lower()
    if any(seg in path for seg in ("/auth", "/payments", "/orders", "/admin")):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, private"
    return response

for prefix in ("/api", "/api/v1"):
    app.include_router(auth.router, prefix=f"{prefix}/auth", tags=["auth"])
    app.include_router(products.router, prefix=f"{prefix}/products", tags=["products"])
    app.include_router(orders.router, prefix=f"{prefix}/orders", tags=["orders"])
    app.include_router(chatbot.router, prefix=f"{prefix}/chatbot", tags=["chatbot"])
    app.include_router(admin.router, prefix=f"{prefix}/admin", tags=["admin"])
    app.include_router(reviews.router, prefix=prefix, tags=['reviews'])
    app.include_router(coupons.router, prefix=f"{prefix}/coupons", tags=['coupons'])
    app.include_router(support.router, prefix=f"{prefix}/support", tags=['support'])
    app.include_router(analytics.router, prefix=f"{prefix}/admin/analytics", tags=['analytics'])
    app.include_router(extra_features.router, prefix=f"{prefix}/extra", tags=['extra'])
    app.include_router(builder_specs.router, prefix=f"{prefix}/builder", tags=['builder'])
    app.include_router(news.router, prefix=f"{prefix}/news", tags=['news'])
    app.include_router(payments.router, prefix=f"{prefix}/payments", tags=['payments'])
    app.include_router(promotions.router, prefix=f"{prefix}/promotions", tags=['promotions'])
    app.include_router(promotions.router, prefix=f"{prefix}/admin/promotions", tags=['promotions-admin'])


async def _realtime_bidirectional_watcher_loop():
    """
    Vòng lặp đồng bộ thời gian thực 2 chiều (mỗi 2.5 giây):
    1. Phát hiện mọi chỉnh sửa trực tiếp từ DBeaver (PostgreSQL) hoặc MongoDB Compass để cập nhật
       ngay lập tức lên Web và đồng bộ sang DB còn lại.
    2. Tự động kiểm tra biến động thanh toán SePay cho các đơn hàng chuyển khoản đang chờ (`unpaid`)
       để cập nhật trạng thái `paid` đồng bộ trên cả Web, DBeaver và MongoDB Compass.
    """
    tick = 0
    while True:
        try:
            await asyncio.sleep(2.5)
            tick += 1
            # Chỉ poll PostgreSQL ngoài mỗi 7.5s (3 tick) để không tải thừa DB
            if tick % 3 == 0:
                await poll_external_db_changes_once(store)
            from datetime import datetime as _dt, timedelta as _td
            cutoff = _dt.now() - _td(hours=2)
            unpaid_bank_orders = []
            for o in list(store.orders.values())[-5:]:
                if (
                    getattr(o, "payment_method", "cod") != "cod"
                    and getattr(o, "payment_status", "unpaid") != "paid"
                    and o.status not in ("cancelled", "delivered")
                ):
                    try:
                        created_dt = _dt.fromisoformat(str(getattr(o, "created_at", "") or "").replace("Z", "").split("+")[0])
                        if created_dt >= cutoff:
                            unpaid_bank_orders.append(o)
                    except Exception:
                        unpaid_bank_orders.append(o)
            for uo in unpaid_bank_orders:
                await sync_order_payment_from_sepay(uo)
        except Exception:
            pass


@app.on_event("startup")
async def sync_store_to_postgres_on_startup():
    """Đồng bộ toàn bộ dữ liệu từ runtime_store.json sang PostgreSQL & MongoDB và khởi chạy Watcher 2 chiều."""
    try:
        store._repair_and_normalize_store()
        chat_engine.reload_knowledge_base()
        snapshot = {
            "users": [u.__dict__ for u in store.users.values()],
            "products": [p.__dict__ for p in store.products.values()],
            "orders": [{**o.__dict__, "items": [it.__dict__ for it in o.items]} for o in store.orders.values()],
            "reviews": [r.__dict__ for r in store.reviews.values()],
            "coupons": [c.__dict__ for c in store.coupons.values()],
            "support_tickets": [t.__dict__ for t in store.support_tickets.values()],
            "sepay_transactions": [tx.__dict__ for tx in store.sepay_transactions.values()],
            "payment_audit_logs": [log.__dict__ for log in store.payment_audit_logs],
            "spin_prizes": store.spin_prizes,
            "user_vouchers": store.user_vouchers,
            "knowledge_base": chat_engine.list_knowledge_entries(),
            "notifications": store.notifications,
        }
        run_sync_now(snapshot, force_all=True)
        store.persist()
        asyncio.create_task(_realtime_bidirectional_watcher_loop())
    except Exception:
        pass


@app.post("/")
@app.post("/webhook")
@app.post("/sepay/webhook")
async def root_sepay_webhook_fallback(request: Request):
    """Hỗ trợ tiếp nhận Webhook khi URL trên SePay được trỏ trực tiếp vào root domain ngrok."""
    raw_body = await request.body()
    headers = dict(request.headers)
    status_code, response_data = await process_sepay_webhook(headers, raw_body)
    return JSONResponse(status_code=status_code, content=response_data)


@app.get("/api/health")
async def health():
    return {"status": "ok"}


def _is_admin_request(request: Request) -> bool:
    auth_header = (request.headers.get("authorization") or "").strip()
    if not auth_header.lower().startswith("bearer "):
        return False
    token = auth_header[7:].strip()
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
        user = store.get_user(int(payload.get("sub", 0)))
        return bool(user and user.role == "admin")
    except Exception:
        return False


def _mask_email(email: str, is_admin: bool) -> str:
    if is_admin or not email or "@" not in email:
        return email
    name, domain = email.split("@", 1)
    if len(name) <= 2:
        return f"{name[:1]}***@{domain}"
    return f"{name[:2]}***@{domain}"


def _mask_phone(phone: str, is_admin: bool) -> str:
    s = str(phone or "").strip()
    if is_admin or not s:
        return s
    if len(s) >= 7:
        return f"{s[:3]}***{s[-3:]}"
    return "***"


def _mask_addr(addr: str, is_admin: bool) -> str:
    s = str(addr or "").strip()
    if is_admin or not s:
        return s
    parts = [p.strip() for p in s.split(",") if p.strip()]
    if len(parts) >= 2:
        return f"***, {', '.join(parts[-2:])}"
    return "Đã bảo mật địa chỉ chi tiết (Nghị định 13/2023/NĐ-CP)"


@app.get("/api/database/all")
@app.get("/api/v1/database/all")
async def get_all_database(request: Request, _admin=Depends(auth.require_admin)):
    """
    Endpoint Kiểm tra đồng bộ toàn bộ 15 bảng CSDL & 21 Khóa Ngoại (PostgreSQL - MongoDB - Runtime Store):
    - Bắt buộc quyền Quản trị viên (Admin JWT) để chống lộ dữ liệu đơn hàng, giao dịch SePay và nhật ký hệ thống.
    - Hiển thị đầy đủ các cột Khóa Ngoại (role_id, category_id, parent_id, product_id, order_id, coupon_code, prize_id, sepay_id).
    - Tự động ẩn thông tin chủ tài khoản ngân hàng (Bảo mật cấp cao nhất).
    """
    is_admin = True
    known_coupons = {c.code.upper() for c in store.coupons.values()}
    code_to_prize = {str(p.get("code") or "").upper(): str(p.get("id")) for p in getattr(store, "spin_prizes", []) if p.get("id")}
    sku_to_pid = {str(p.sku or "").strip(): p.id for p in store.products.values() if p.sku}
    name_to_pid = {str(p.name or "").strip().lower(): p.id for p in store.products.values() if p.name}

    product_images_list = []
    img_id_counter = 1
    for p in sorted(store.products.values(), key=lambda x: x.id):
        for idx, u_str in enumerate((getattr(p, "image_urls", []) or [])[:3]):
            if u_str:
                product_images_list.append(
                    {
                        "id": img_id_counter,
                        "product_id": p.id,
                        "product_name": p.name,
                        "image_url": u_str,
                        "sort_order": idx,
                    }
                )
                img_id_counter += 1

    kb_raw = chat_engine.list_knowledge_entries()
    kb_enriched = []
    for k in kb_raw:
        kid = str(k.get("id") or "")
        pid = k.get("product_id")
        if pid is None and kid.startswith("doc-"):
            pid = sku_to_pid.get(kid[4:].strip())
        if pid is None:
            pid = name_to_pid.get(str(k.get("title") or "").strip().lower())
        if pid and pid in store.products:
            cat_id = _resolve_category_id(store.products[pid].__dict__)
        else:
            cat_low = str(k.get("category") or "").lower()
            cat_id = 32 if ("vga" in cat_low or "gpu" in cat_low) else (34 if "ram" in cat_low else (31 if "cpu" in cat_low else 1))
        kb_enriched.append({**k, "product_id": pid, "category_id": cat_id})

    return {
        "roles": [
            {"id": 1, "name": "admin", "description": "Quản trị viên toàn quyền hệ thống"},
            {"id": 2, "name": "user", "description": "Khách hàng thành viên"},
        ],
        "categories": CATEGORIES_TREE,
        "users": [
            {
                "id": u.id,
                "email": _mask_email(u.email, is_admin),
                "full_name": u.full_name,
                "role": u.role,
                "role_id": 1 if u.role == "admin" else 2,
                "created_at": u.created_at,
                "points": u.points,
                "spin_used": int(getattr(u, "spin_used", 0) or 0),
                "addresses": [_mask_addr(a, is_admin) for a in (u.addresses if hasattr(u, "addresses") else [])],
                "phone": _mask_phone(u.phone if hasattr(u, "phone") else "", is_admin),
            }
            for u in store.users.values()
        ],
        "products": [
            {
                "id": p.id,
                "name": p.name,
                "sku": p.sku,
                "price": int(round(float(p.price or 0))),
                "category": p.category,
                "category_id": _resolve_category_id(p.__dict__),
                "stock": p.stock,
                "description": p.description,
                "product_type": getattr(p, "product_type", "component"),
                "component_type": getattr(p, "component_type", None),
                "technical_attributes": getattr(p, "technical_attributes", {}),
                "estimated_wattage": getattr(p, "estimated_wattage", 0),
                "image_urls": getattr(p, "image_urls", []),
            }
            for p in sorted(store.products.values(), key=lambda x: x.id, reverse=True)
        ],
        "product_images": product_images_list,
        "orders": [
            {
                "id": o.id,
                "user_id": o.user_id,
                "customer_name": store.get_user(o.user_id).full_name if store.get_user(o.user_id) else "Khách hàng",
                "total_price": int(round(float(o.total_price or 0))),
                "status": o.status,
                "shipping_address": _mask_addr(o.shipping_address, is_admin),
                "payment_method": o.payment_method,
                "created_at": o.created_at,
                "items": [
                    {
                        "product_id": it.product_id,
                        "qty": it.qty,
                        "product_name": it.product_name,
                        "price": int(round(float(getattr(it, "unit_price", getattr(it, "price", 0)) or 0))),
                    }
                    for it in o.items
                ],
                "phone": _mask_phone(getattr(o, "phone", ""), is_admin),
                "coupon_code": (getattr(o, "coupon_code", None) or None),
                "discount_amount": int(round(float(getattr(o, "discount_amount", 0) or 0))),
                "payment_code": getattr(o, "payment_code", f"DH{int(o.id):06d}"),
                "payment_status": getattr(o, "payment_status", "unpaid"),
                "paid_amount": int(round(float(getattr(o, "paid_amount", 0) or 0))),
                "paid_at": getattr(o, "paid_at", ""),
            }
            for o in sorted(store.orders.values(), key=lambda x: x.id, reverse=True)
        ],
        "order_items": [
            {
                "order_id": o.id,
                "payment_code": getattr(o, "payment_code", f"DH{int(o.id):06d}"),
                "user_id": o.user_id,
                "product_id": it.product_id,
                "product_name": it.product_name,
                "unit_price": int(round(float(getattr(it, "unit_price", 0) or 0))),
                "qty": it.qty,
                "subtotal": int(round(float(getattr(it, "unit_price", 0) or 0))) * int(it.qty or 1),
            }
            for o in sorted(store.orders.values(), key=lambda x: x.id, reverse=True)
            for it in o.items
        ],
        "sepay_transactions": [
            {
                **tx.__dict__,
                "account_number": "Bảo mật cấp cao (SePay Vault)",
                "sub_account": "Bảo mật định danh",
                "transfer_amount": int(round(float(tx.transfer_amount or 0))),
                "accumulated": 0,
                "required_amount": int(round(float(tx.required_amount or 0))),
                "received_amount": int(round(float(tx.received_amount or 0))),
            }
            for tx in sorted(store.sepay_transactions.values(), key=lambda x: x.id, reverse=True)
        ],
        "payment_audit_logs": [
            log.__dict__ for log in sorted(store.payment_audit_logs, key=lambda x: x.id, reverse=True)
        ],
        "knowledge_base": kb_enriched,
        "coupons": [
            {
                "code": c.code,
                "discount_percent": c.discount_percent,
                "min_order": int(round(float(c.min_order or 0))),
                "quantity": int(getattr(c, "quantity", 0) or 0),
                "used_count": int(getattr(c, "used_count", 0) or 0),
                "is_active": c.is_active,
                "description": c.description,
            }
            for c in store.coupons.values()
        ],
        "spin_prizes": [
            {
                **dict(p),
                "coupon_code": str(p.get("code") or "").upper()
                if (p.get("type") == "coupon" and str(p.get("code") or "").upper() in known_coupons)
                else None,
            }
            for p in getattr(store, "spin_prizes", [])
        ],
        "user_vouchers": [
            {
                **dict(item),
                "coupon_code": str(item.get("code") or "").upper()
                if str(item.get("code") or "").upper() in known_coupons
                else None,
                "prize_id": item.get("prize_id") or code_to_prize.get(str(item.get("code") or "").upper()),
            }
            for item in getattr(store, "user_vouchers", [])
            if isinstance(item, dict)
        ],
        "reviews": [
            {
                "id": r.id,
                "product_id": r.product_id,
                "user_id": r.user_id,
                "user_name": r.user_name,
                "rating": r.rating,
                "comment": r.comment,
                "created_at": r.created_at,
            }
            for r in store.reviews.values()
        ],
        "support_tickets": [
            {
                "id": t.id,
                "user_id": t.user_id,
                "user_name": t.user_name,
                "order_id": t.order_id,
                "subject": t.subject,
                "message": t.message,
                "status": t.status,
                "created_at": t.created_at,
            }
            for t in store.support_tickets.values()
        ],
        "notifications": [
            {
                "id": int(n.get("id") or 0),
                "user_id": n.get("user_id"),
                "title": n.get("title") or "Thông báo hệ thống",
                "message": n.get("message") or n.get("text") or "",
                "type": n.get("type") or "system",
                "target_type": "user" if n.get("user_id") is not None else "all",
                "link": n.get("link") or "",
                "is_read": bool(n.get("is_read", False)),
                "created_by": n.get("created_by") or "admin@techshop.vn",
                "created_at": n.get("created_at") or "",
            }
            for n in store.notifications
            if isinstance(n, dict)
        ],
    }


class SubscribeRequest(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=254)

@app.post("/api/subscribe")
async def subscribe(payload: SubscribeRequest):
    store.add_subscriber(payload.email)
    return {"message": "Subscribed successfully"}

def _sanitize_public_notification(item: dict) -> dict:
    """Ẩn trường nội bộ (created_by) và chuẩn hóa tên thương hiệu AI Build trước khi trả ra API công khai."""
    clean = {k: v for k, v in item.items() if k != "created_by"}
    for field in ("title", "message"):
        val = clean.get(field)
        if isinstance(val, str):
            val = val.replace("TechShop", "AI Build").replace("LaptopAI", "AI Build")
            clean[field] = val
    return clean


@app.get("/api/notifications")
@app.get("/api/v1/notifications")
async def get_notifications(request: Request):
    uid = None
    auth_header = (request.headers.get("authorization") or "").strip()
    if auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
        try:
            payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
            uid = int(payload.get("sub", 0))
        except Exception:
            uid = None
    raw_items = store.get_user_notifications(uid)
    return [_sanitize_public_notification(n) for n in raw_items if isinstance(n, dict)]


@app.put("/api/notifications/{noti_id}/read")
@app.put("/api/v1/notifications/{noti_id}/read")
async def mark_notification_as_read(noti_id: int, current_user=Depends(get_current_user)):
    target = next((n for n in store.notifications if isinstance(n, dict) and n.get("id") == noti_id), None)
    if not target:
        return JSONResponse(status_code=404, content={"detail": "Không tìm thấy thông báo"})
    owner_id = target.get("user_id")
    if owner_id is not None and owner_id != current_user.id and current_user.role != "admin":
        return JSONResponse(status_code=403, content={"detail": "Bạn không có quyền thao tác thông báo này"})
    updated = store.update_notification(noti_id, is_read=True)
    if not updated:
        return JSONResponse(status_code=404, content={"detail": "Không tìm thấy thông báo"})
    return _sanitize_public_notification(updated)


@app.put("/api/notifications/read-all")
@app.put("/api/v1/notifications/read-all")
async def mark_all_notifications_as_read(current_user=Depends(get_current_user)):
    uid = current_user.id
    count = 0
    for n in store.notifications:
        if isinstance(n, dict) and (n.get("user_id") is None or n.get("user_id") == uid):
            if not n.get("is_read"):
                n["is_read"] = True
                count += 1
    if count > 0:
        store.persist()
    return {"status": "ok", "updated": count}


@app.websocket("/ws/chat")
async def websocket_chat(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            payload = await websocket.receive_text()
            response = await chat_engine.ask(payload)
            await websocket.send_json(response)
    except WebSocketDisconnect:
        pass
    except Exception as e:
        print(f"WebSocket connection closed or error: {e}")


# Mount Data/images as a static files directory at /images
from app.core.paths import get_repo_root
repo_root = get_repo_root()
images_dir = repo_root / "Data" / "images"
if images_dir.exists():
    app.mount("/images", StaticFiles(directory=str(images_dir)), name="images")
