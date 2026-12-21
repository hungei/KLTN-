from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, UploadFile, File
from pydantic import BaseModel, Field
from typing import Optional
from pathlib import Path
import shutil
import uuid
import csv
import io
import httpx
from fastapi.responses import StreamingResponse

from app.api.routes.auth import require_admin
from app.services.data_store import store
from app.services.email_service import send_promotional_broadcast, is_deliverable_email
from app.core.paths import get_repo_root

router = APIRouter()

VALID_ORDER_STATUSES = ["pending", "processing", "shipped", "delivered", "cancelled"]


# ─────────────────── Schemas ───────────────────

class UpdateOrderStatusRequest(BaseModel):
    status: str


class CreateProductRequest(BaseModel):
    name: str = Field(min_length=3, max_length=255)
    sku: str = Field(min_length=2, max_length=100)
    price: float = Field(ge=1_000, le=500_000_000)
    category: str = Field(min_length=1)
    stock: int = Field(ge=0, le=100_000)
    description: str
    productType: str = "laptop"
    componentType: Optional[str] = None
    estimatedWattage: Optional[int] = 0
    imageUrl: Optional[str] = None
    imageUrls: Optional[list[str]] = None
    brand: Optional[str] = None
    technicalAttributes: Optional[dict] = None


class UpdateProductRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=3, max_length=255)
    price: Optional[float] = Field(default=None, ge=1_000, le=500_000_000)
    stock: Optional[int] = Field(default=None, ge=0, le=100_000)
    description: Optional[str] = None
    category: Optional[str] = None
    productType: Optional[str] = None
    componentType: Optional[str] = None
    estimatedWattage: Optional[int] = None
    imageUrl: Optional[str] = None
    imageUrls: Optional[list[str]] = None
    brand: Optional[str] = None
    technicalAttributes: Optional[dict] = None


class UpdateUserRoleRequest(BaseModel):
    role: str


# ─────────────────── Users ───────────────────

@router.get("/users")
async def list_users(_admin=Depends(require_admin)):
    return [
        {
            "id": user.id,
            "email": user.email,
            "fullName": user.full_name,
            "role": user.role,
            "points": int(getattr(user, "points", 0) or 0),
            "phone": getattr(user, "phone", "") or "",
            "createdAt": user.created_at,
        }
        for user in store.list_users()
    ]


@router.put("/users/{user_id}/role")
async def update_user_role(user_id: int, payload: UpdateUserRoleRequest, admin=Depends(require_admin)):
    if payload.role not in ("admin", "user"):
        raise HTTPException(status_code=400, detail="Vai trò không hợp lệ. Chỉ chấp nhận 'admin' hoặc 'user'.")
    if user_id == admin.id and payload.role != "admin":
        raise HTTPException(status_code=400, detail="Không thể tự hạ quyền tài khoản admin đang đăng nhập")
    user = store.update_user(user_id, role=payload.role)
    if not user:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng")
    return {"id": user.id, "email": user.email, "fullName": user.full_name, "role": user.role}


@router.delete("/users/{user_id}")
async def delete_user(user_id: int, admin=Depends(require_admin)):
    if user_id == admin.id:
        raise HTTPException(status_code=400, detail="Không thể xóa tài khoản admin đang đăng nhập")
    ok = store.delete_user(user_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng")
    return {"message": "Xóa người dùng thành công"}


# ─────────────────── Orders ───────────────────

@router.get('/orders/export-csv')
async def export_orders_csv(_admin=Depends(require_admin)):
    orders = store.list_orders()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', 'User ID', 'SĐT', 'Địa chỉ', 'Tổng tiền', 'PTTT', 'Trạng thái', 'Ngày tạo', 'Sản phẩm'])
    for o in orders:
        items_str = '; '.join(f"{i.product_name} x{i.qty}" for i in o.items)
        writer.writerow([o.id, o.user_id, o.phone, o.shipping_address,
                         o.total_price, getattr(o, 'payment_method', 'cod'),
                         o.status, o.created_at, items_str])
    output.seek(0)
    bom = '\ufeff'
    return StreamingResponse(
        iter([bom + output.getvalue()]),
        media_type='text/csv',
        headers={'Content-Disposition': f'attachment; filename=orders_{__import__("datetime").date.today()}.csv'}
    )


@router.get("/orders")
async def list_orders(_admin=Depends(require_admin)):
    users_map = {u.id: u for u in store.list_users()}
    return [
        {
            "id": order.id,
            "userId": order.user_id,
            "userFullName": users_map[order.user_id].full_name if order.user_id in users_map else "Khách hàng",
            "phone": order.phone,
            "shippingAddress": order.shipping_address,
            "status": order.status,
            "totalPrice": order.total_price,
            "paymentMethod": getattr(order, 'payment_method', 'cod'),
            "paymentCode": getattr(order, 'payment_code', '') or f"DH{int(order.id):06d}",
            "paymentStatus": getattr(order, 'payment_status', 'unpaid') or 'unpaid',
            "paidAmount": getattr(order, 'paid_amount', 0.0) or 0.0,
            "paidAt": getattr(order, 'paid_at', '') or '',
            "note": getattr(order, 'note', ''),
            "createdAt": order.created_at,
            "items": [
                {
                    "productId": i.product_id,
                    "qty": i.qty,
                    "productName": i.product_name,
                    "unitPrice": i.unit_price,
                    "subtotal": i.unit_price * i.qty,
                }
                for i in order.items
            ],
        }
        for order in store.list_orders()
    ]


@router.put("/orders/{order_id}/status")
async def update_order_status(
    order_id: int,
    payload: UpdateOrderStatusRequest,
    background_tasks: BackgroundTasks,
    _admin=Depends(require_admin),
):
    if payload.status not in VALID_ORDER_STATUSES:
        raise HTTPException(
            status_code=400,
            detail=f"Trạng thái không hợp lệ. Chỉ chấp nhận: {', '.join(VALID_ORDER_STATUSES)}"
        )
    existing = store.get_order(order_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn hàng")
    if existing.status == "cancelled" and payload.status != "cancelled":
        raise HTTPException(status_code=400, detail="Đơn đã hủy không thể mở lại. Vui lòng tạo đơn mới.")
    was_cancelled = existing.status == "cancelled"
    order = store.update_order_status(order_id, payload.status)
    if not order:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn hàng")
    if payload.status == "cancelled" and not was_cancelled:
        for item in (getattr(order, "items", None) or []):
            prod = store.get_product(item.product_id)
            if prod and getattr(prod, "sku", None):
                background_tasks.add_task(_notify_ai_advisor_product_sync, {
                    "id": prod.id,
                    "name": prod.name,
                    "sku": prod.sku,
                    "price": prod.price,
                    "category": prod.category,
                    "stock": int(prod.stock),
                    "description": prod.description,
                    "productType": prod.product_type,
                    "component_type": getattr(prod, "component_type", None),
                    "technical_attributes": getattr(prod, "technical_attributes", {}),
                    "stock_only": True,
                })
    return {
        "id": order.id,
        "status": order.status,
        "paymentStatus": getattr(order, "payment_status", "unpaid"),
        "pointsEarned": int(getattr(order, "points_earned", 0) or 0),
    }


# ─────────────────── Products (Admin) ───────────────────

def _sync_headers(settings) -> dict:
    token = getattr(settings, "internal_sync_token", "")
    return {"X-Internal-Sync-Token": token} if token else {}


async def _notify_ai_advisor_product_sync(product_data: dict):
    """Thông báo bất đồng bộ sang AI Advisor để cập nhật sản phẩm vào Neo4j Knowledge Graph."""
    from app.core.config import settings
    advisor_url = getattr(settings, "ai_advisor_url", "http://127.0.0.1:8000")
    if not advisor_url:
        return
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            await client.post(
                f"{advisor_url.rstrip('/')}/api/v1/sync/product",
                json=product_data,
                headers=_sync_headers(settings),
            )
    except Exception as e:
        print(f"[AdminSync] Warning: Failed to sync product to AI Advisor: {e}")


async def _notify_ai_advisor_product_delete(sku: str):
    """Thông báo bất đồng bộ sang AI Advisor để xóa sản phẩm khỏi Neo4j Knowledge Graph."""
    from app.core.config import settings
    advisor_url = getattr(settings, "ai_advisor_url", "http://127.0.0.1:8000")
    if not advisor_url or not sku:
        return
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            await client.delete(
                f"{advisor_url.rstrip('/')}/api/v1/sync/product/{sku}",
                headers=_sync_headers(settings),
            )
    except Exception as e:
        print(f"[AdminSync] Warning: Failed to delete product from AI Advisor: {e}")


_ALLOWED_IMAGE_MIMES = {"image/png", "image/jpeg", "image/jpg", "image/webp", "image/gif"}


def _detect_safe_image_ext(header: bytes) -> str | None:
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if header.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if header.startswith(b"RIFF") and header[8:12] == b"WEBP":
        return ".webp"
    if header.startswith((b"GIF87a", b"GIF89a")):
        return ".gif"
    return None


@router.post("/products/upload-image")
async def upload_product_image(
    file: UploadFile = File(...),
    _admin=Depends(require_admin)
):
    """Tải lên hình ảnh sản phẩm trực tiếp từ máy tính lên máy chủ (chỉ chấp nhận ảnh raster an toàn, kiểm tra magic bytes)."""
    ctype = (file.content_type or "").lower().split(";")[0].strip()
    if ctype not in _ALLOWED_IMAGE_MIMES:
        raise HTTPException(status_code=400, detail="Chỉ chấp nhận tệp ảnh PNG, JPG, WEBP, GIF (không hỗ trợ SVG/tệp nhị phân)")

    content = await file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Kích thước ảnh tối đa là 10MB")
    safe_ext = _detect_safe_image_ext(content[:16])
    if not safe_ext:
        raise HTTPException(status_code=400, detail="Nội dung tệp không phải hình ảnh PNG/JPG/WEBP/GIF hợp lệ")

    repo_root = get_repo_root()
    products_dir = repo_root / "Data" / "images" / "products"
    products_dir.mkdir(parents=True, exist_ok=True)

    safe_name = f"prod_{uuid.uuid4().hex[:12]}{safe_ext}"
    dest_path = products_dir / safe_name

    try:
        with open(dest_path, "wb") as buffer:
            buffer.write(content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Không thể lưu hình ảnh: {str(e)}")

    image_url = f"/images/products/{safe_name}"
    return {
        "status": "success",
        "imageUrl": image_url,
        "filename": safe_name
    }


@router.post("/products")
async def create_product(payload: CreateProductRequest, background_tasks: BackgroundTasks, _admin=Depends(require_admin)):
    # Check duplicate SKU
    existing = next((p for p in store.products.values() if p.sku == payload.sku), None)
    if existing:
        raise HTTPException(status_code=400, detail=f"SKU '{payload.sku}' đã tồn tại")
    imgs = list(payload.imageUrls or [])
    if payload.imageUrl and payload.imageUrl.strip() and payload.imageUrl.strip() not in imgs:
        imgs.insert(0, payload.imageUrl.strip())
    tech_attrs = {}
    if isinstance(payload.technicalAttributes, dict):
        for k, v in payload.technicalAttributes.items():
            if v is not None and str(v).strip() != "":
                tech_attrs[k] = v
    if payload.brand and payload.brand.strip():
        tech_attrs["brand"] = payload.brand.strip()

    product = store.create_product(
        name=payload.name,
        sku=payload.sku,
        price=payload.price,
        category=payload.category,
        stock=payload.stock,
        description=payload.description,
        product_type=payload.productType,
        component_type=payload.componentType,
        estimated_wattage=payload.estimatedWattage or 0,
        image_urls=imgs,
        technical_attributes=tech_attrs,
    )

    # Tự động đồng bộ sản phẩm mới sang AI Advisor Neo4j qua BackgroundTasks
    prod_dict = {
        "id": product.id,
        "name": product.name,
        "sku": product.sku,
        "price": product.price,
        "category": product.category,
        "stock": product.stock,
        "description": product.description,
        "component_type": getattr(product, "component_type", None) or payload.componentType,
        "technical_attributes": getattr(product, "technical_attributes", {}),
    }
    background_tasks.add_task(_notify_ai_advisor_product_sync, prod_dict)

    return {
        "id": product.id,
        "name": product.name,
        "sku": product.sku,
        "price": product.price,
        "category": product.category,
        "stock": product.stock,
        "description": product.description,
        "productType": product.product_type,
        "componentType": product.component_type,
        "estimatedWattage": product.estimated_wattage,
        "imageUrls": product.image_urls,
    }


@router.put("/products/{product_id}")
async def update_product(product_id: int, payload: UpdateProductRequest, background_tasks: BackgroundTasks, _admin=Depends(require_admin)):
    imgs = None
    if payload.imageUrls is not None:
        imgs = list(payload.imageUrls)
    elif payload.imageUrl is not None:
        imgs = [payload.imageUrl.strip()] if payload.imageUrl.strip() else []
    tech_attrs = None
    if isinstance(payload.technicalAttributes, dict) or payload.brand is not None:
        tech_attrs = {}
        if isinstance(payload.technicalAttributes, dict):
            for k, v in payload.technicalAttributes.items():
                if v is not None and str(v).strip() != "":
                    tech_attrs[k] = v
        if payload.brand is not None and payload.brand.strip():
            tech_attrs["brand"] = payload.brand.strip()
    product = store.update_product(
        product_id,
        name=payload.name,
        price=payload.price,
        stock=payload.stock,
        description=payload.description,
        category=payload.category,
        product_type=payload.productType,
        component_type=payload.componentType,
        estimated_wattage=payload.estimatedWattage,
        image_urls=imgs,
        technical_attributes=tech_attrs,
    )
    if not product:
        raise HTTPException(status_code=404, detail="Không tìm thấy sản phẩm")

    # Tự động cập nhật sản phẩm sang AI Advisor Neo4j
    prod_dict = {
        "id": product.id,
        "name": product.name,
        "sku": product.sku,
        "price": product.price,
        "category": product.category,
        "stock": product.stock,
        "description": product.description,
        "component_type": getattr(product, "component_type", None),
        "technical_attributes": getattr(product, "technical_attributes", {}),
    }
    background_tasks.add_task(_notify_ai_advisor_product_sync, prod_dict)

    return {
        "id": product.id,
        "name": product.name,
        "sku": product.sku,
        "price": product.price,
        "category": product.category,
        "stock": product.stock,
        "description": product.description,
        "productType": product.product_type,
        "componentType": product.component_type,
        "estimatedWattage": product.estimated_wattage,
        "imageUrls": product.image_urls,
    }


@router.delete("/products/{product_id}")
async def delete_product(product_id: int, background_tasks: BackgroundTasks, _admin=Depends(require_admin)):
    prod = store.products.get(product_id)
    sku = prod.sku if prod else None
    ok = store.delete_product(product_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Không tìm thấy sản phẩm")
    if sku:
        background_tasks.add_task(_notify_ai_advisor_product_delete, sku)
    return {"message": "Xóa sản phẩm thành công"}


@router.get("/ai-telemetry")
async def get_ai_inference_telemetry(_admin=Depends(require_admin)):
    """Proxy lấy thông số Groq LPU Inference Telemetry thật từ AI Advisor cho trang AI Observatory."""
    from app.core.config import settings
    advisor_url = getattr(settings, "ai_advisor_url", "http://127.0.0.1:8000").rstrip("/")
    try:
        async with httpx.AsyncClient(timeout=4.0) as client:
            resp = await client.get(f"{advisor_url}/api/v1/telemetry/llm")
            if resp.status_code == 200:
                return resp.json()
    except Exception:
        pass
    return {
        "provider": "Groq LPU Cloud",
        "activeModels": [
            {"role": "Semantic Router & Safety", "model": "openai/gpt-oss-120b", "contextLength": 131072, "temperature": 0.0, "reasoningEffort": "low"},
            {"role": "Fast Synthesizer & Auditor", "model": "openai/gpt-oss-20b", "contextLength": 131072, "temperature": 0.2, "reasoningEffort": "low"},
        ],
        "totalCalls": 0,
        "avgPromptTokens": 0,
        "avgCompletionTokens": 0,
        "avgPromptEvalMs": 0.0,
        "avgEvalMs": 0.0,
        "avgEvalTokensPerSec": 0.0,
        "avgPromptTokensPerSec": 0.0,
        "avgTotalMs": 0.0,
        "latest": None,
        "recentCalls": [],
    }


@router.post("/sync-neo4j")
async def trigger_full_neo4j_sync(_admin=Depends(require_admin)):
    """Kích hoạt đồng bộ toàn bộ danh mục sản phẩm từ Web Store sang Neo4j Knowledge Graph."""
    from app.core.config import settings
    advisor_url = getattr(settings, "ai_advisor_url", "http://localhost:8000")
    all_products = [
        {
            "id": p.id,
            "name": p.name,
            "sku": p.sku,
            "price": p.price,
            "category": p.category,
            "stock": p.stock,
            "description": p.description,
            "component_type": getattr(p, "component_type", None),
            "technical_attributes": getattr(p, "technical_attributes", {}),
        }
        for p in store.products.values()
    ]
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                f"{advisor_url.rstrip('/')}/api/v1/sync/catalog",
                json={"products": all_products},
                headers=_sync_headers(settings),
            )
            return resp.json()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Không thể kết nối AI Advisor để đồng bộ: {e}")


# ─────────────────── Email Marketing / Promotions Broadcast ───────────────────

class BroadcastPromotionRequest(BaseModel):
    campaignTitle: str = Field(min_length=1, default="Chương trình ưu đãi đặc biệt từ TechShop")
    headline: str = Field(default="Ưu Đãi Đặc Quyền Dành Cho Bạn")
    content: str = Field(min_length=1)
    couponCode: Optional[str] = None
    discountText: Optional[str] = None
    ctaUrl: Optional[str] = None
    target: str = Field(default="subscribers", description="'subscribers' or 'all_users'")


@router.post("/promotions/broadcast")
async def broadcast_promotions(
    payload: BroadcastPromotionRequest,
    background_tasks: BackgroundTasks,
    _admin=Depends(require_admin),
):
    """
    Gửi email chiến dịch khuyến mãi hoặc thông báo marketing đến khách hàng.
    Hỗ trợ gửi tới 'subscribers' (khách đăng ký nhận tin) hoặc 'all_users' (toàn bộ thành viên).
    """
    if payload.target == "all_users":
        recipients = [u.email for u in store.list_users() if is_deliverable_email(getattr(u, "email", None))]
    else:
        recipients = [s for s in store.subscribers if is_deliverable_email(s)]
        if not recipients:
            recipients = [u.email for u in store.list_users() if is_deliverable_email(getattr(u, "email", None))]

    recipients = list(dict.fromkeys(recipients))
    if not recipients:
        return {
            "status": "warning",
            "message": "Không tìm thấy địa chỉ email người nhận nào.",
            "count": 0,
        }

    background_tasks.add_task(
        send_promotional_broadcast,
        recipients=recipients,
        campaign_title=payload.campaignTitle,
        headline=payload.headline,
        content=payload.content,
        coupon_code=payload.couponCode,
        discount_text=payload.discountText,
        cta_url=payload.ctaUrl or "http://localhost:5173",
    )

    return {
        "status": "success",
        "message": f"Đã lên lịch gửi chiến dịch '{payload.campaignTitle}' đến {len(recipients)} người nhận.",
        "recipients_count": len(recipients),
        "target": payload.target,
    }


# ─────────────────── Customer Notifications Management (Admin) ───────────────────

class CreateNotificationRequest(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    message: str = Field(min_length=1)
    type: str = Field(default="system", description="system | promo | order | reward")
    targetType: str = Field(default="all", description="all | user")
    userId: Optional[int] = None
    link: Optional[str] = ""


class UpdateNotificationRequest(BaseModel):
    title: Optional[str] = None
    message: Optional[str] = None
    type: Optional[str] = None
    targetType: Optional[str] = None
    userId: Optional[int] = None
    link: Optional[str] = None
    isRead: Optional[bool] = None


def _serialize_admin_notification(n: dict, users_map: dict) -> dict:
    uid = n.get("user_id")
    u_obj = users_map.get(int(uid)) if (uid is not None and int(uid) in users_map) else None
    return {
        "id": int(n.get("id") or 0),
        "userId": uid,
        "userEmail": u_obj.email if u_obj else ("Toàn bộ khách hàng" if uid is None else f"User #{uid}"),
        "userFullName": u_obj.full_name if u_obj else ("Tất cả thành viên" if uid is None else f"Khách #{uid}"),
        "title": n.get("title") or "Thông báo hệ thống",
        "message": n.get("message") or n.get("text") or "",
        "text": n.get("message") or n.get("text") or "",
        "type": n.get("type") or "system",
        "targetType": "user" if uid is not None else "all",
        "link": n.get("link") or "",
        "isRead": bool(n.get("is_read", False)),
        "createdBy": n.get("created_by") or "admin@techshop.vn",
        "createdAt": n.get("created_at") or "",
    }


@router.get("/notifications")
async def list_admin_notifications(_admin=Depends(require_admin)):
    users_map = {u.id: u for u in store.list_users()}
    items = [
        _serialize_admin_notification(n, users_map)
        for n in sorted(store.notifications, key=lambda x: int(x.get("id") or 0), reverse=True)
        if isinstance(n, dict)
    ]
    return {
        "items": items,
        "total": len(items),
        "broadcastCount": sum(1 for x in items if x["userId"] is None),
        "personalCount": sum(1 for x in items if x["userId"] is not None),
        "unreadCount": sum(1 for x in items if not x["isRead"]),
    }


@router.post("/notifications")
async def create_admin_notification(payload: CreateNotificationRequest, admin=Depends(require_admin)):
    target_uid = None
    if payload.targetType == "user" and payload.userId is not None:
        u = store.get_user(int(payload.userId))
        if not u:
            raise HTTPException(status_code=404, detail=f"Không tìm thấy khách hàng ID #{payload.userId}")
        target_uid = u.id

    noti = store.create_notification(
        title=payload.title,
        message=payload.message,
        noti_type=payload.type,
        user_id=target_uid,
        link=payload.link or "",
        created_by=getattr(admin, "email", "admin@techshop.vn"),
        persist_now=True,
    )
    users_map = {u.id: u for u in store.list_users()}
    return _serialize_admin_notification(noti, users_map)


@router.put("/notifications/{noti_id}")
async def update_admin_notification(noti_id: int, payload: UpdateNotificationRequest, _admin=Depends(require_admin)):
    kwargs = {}
    if payload.title is not None:
        kwargs["title"] = payload.title
    if payload.message is not None:
        kwargs["message"] = payload.message
    if payload.type is not None:
        kwargs["type"] = payload.type
    if payload.link is not None:
        kwargs["link"] = payload.link
    if payload.isRead is not None:
        kwargs["is_read"] = payload.isRead
    if payload.targetType == "all":
        kwargs["user_id"] = None
    elif payload.targetType == "user" and payload.userId is not None:
        kwargs["user_id"] = int(payload.userId)

    updated = store.update_notification(noti_id, **kwargs)
    if not updated:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông báo")
    users_map = {u.id: u for u in store.list_users()}
    return _serialize_admin_notification(updated, users_map)


@router.delete("/notifications/{noti_id}")
async def delete_admin_notification(noti_id: int, _admin=Depends(require_admin)):
    ok = store.delete_notification(noti_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông báo")
    return {"message": "Đã xóa thông báo thành công"}
