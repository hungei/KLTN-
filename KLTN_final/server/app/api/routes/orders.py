import asyncio
import re
from typing import Any, Optional
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel

from app.api.routes.auth import get_current_user
from app.api.routes.admin import _notify_ai_advisor_product_sync
from app.services.data_store import OrderItem, store
from app.services.email_service import send_order_confirmation, send_vat_invoice_email

router = APIRouter()


from typing import Any, Optional

from pydantic import Field

class OrderItemRequest(BaseModel):
    productId: Any
    qty: int = Field(gt=0, le=1000)
    reservedQty: int = Field(default=0, ge=0)


class OrderRequest(BaseModel):
    fullName: Optional[str] = None
    customerName: Optional[str] = None
    phone: str = Field(min_length=8, max_length=15)
    shippingAddress: str = Field(min_length=1)
    items: list[OrderItemRequest] = Field(min_length=1)
    paymentMethod: str = 'cod'
    note: str = ''
    notes: Optional[str] = None
    usePoints: Any = 0
    couponCode: Optional[str] = None
    giftCode: Optional[str] = None



def serialize_order(order, products_map: dict | None = None):
    items_out = []
    for i in order.items:
        unit_p = int(round(float(i.unit_price or 0)))
        prod = (products_map.get(i.product_id) if products_map else None) or store.get_product(i.product_id)
        img_url = ""
        if prod and getattr(prod, "image_urls", None):
            img_url = prod.image_urls[0] or ""
        item_data = {
            "productId": i.product_id,
            "qty": i.qty,
            "productName": i.product_name,
            "unitPrice": unit_p,
            "subtotal": unit_p * i.qty,
            "imageUrl": img_url,
            "category": getattr(prod, "category", "") if prod else "",
        }
        items_out.append(item_data)

    payment_code = getattr(order, 'payment_code', '') or f"DH{int(order.id):06d}"
    user_obj = store.get_user(order.user_id)
    return {
        "id": order.id,
        "userId": order.user_id,
        "customerName": user_obj.full_name if user_obj else "",
        "customerEmail": getattr(user_obj, "email", "") if user_obj else "",
        "phone": order.phone,
        "shippingAddress": order.shipping_address,
        "status": order.status,
        "totalPrice": int(round(float(order.total_price or 0))),
        "paymentMethod": order.payment_method,
        "paymentCode": payment_code,
        "transferContent": f"THANHTOAN {payment_code}",
        "paymentStatus": getattr(order, 'payment_status', 'unpaid') or 'unpaid',
        "paidAmount": int(round(float(getattr(order, 'paid_amount', 0) or 0))),
        "paidAt": getattr(order, 'paid_at', '') or '',
        "createdAt": order.created_at,
        "note": getattr(order, 'note', ''),
        "couponCode": getattr(order, 'coupon_code', ''),
        "discountAmount": int(round(float(getattr(order, 'discount_amount', 0) or 0))),
        "pointsUsed": getattr(order, 'points_used', 0),
        "pointsEarned": getattr(order, 'points_earned', 0),
        "items": items_out,
    }


@router.post("")
async def create_order(
    payload: OrderRequest, 
    background_tasks: BackgroundTasks,
    current_user=Depends(get_current_user)
):
    # Kiểm tra mã giảm giá hoặc quà tặng đính kèm (nếu có) trước khi đụng tới tồn kho
    coupon = None
    effective_code = (payload.couponCode or payload.giftCode or "").strip().upper()
    if effective_code:
        coupon = store.get_coupon(effective_code)
        if not coupon and payload.couponCode:
            raise HTTPException(status_code=400, detail='Mã giảm giá không tồn tại')
        if coupon and payload.couponCode and (not coupon.is_active or int(getattr(coupon, 'quantity', 100)) <= 0):
            raise HTTPException(status_code=400, detail='Mã giảm giá đã hết lượt sử dụng hoặc hết hạn')
    # Gộp các dòng trùng sản phẩm và phân giải ID linh hoạt (hỗ trợ int, string ID, SKU từ 3D Builder)
    merged: dict[int, int] = {}
    merged_reserved: dict[int, int] = {}
    for item in payload.items:
        prod = store.get_product(item.productId)
        if not prod:
            raise HTTPException(status_code=400, detail=f"Sản phẩm ID '{item.productId}' không tồn tại hoặc đã ngừng kinh doanh")
        merged[prod.id] = merged.get(prod.id, 0) + int(item.qty)
        merged_reserved[prod.id] = merged_reserved.get(prod.id, 0) + int(getattr(item, "reservedQty", 0) or 0)

    # Bước 1: kiểm tra phần tồn kho chưa được giữ chỗ bởi giỏ hàng (tránh trừ kho 2 lần khi giỏ hàng đã trừ trực tiếp)
    for product_id, qty in merged.items():
        product = store.get_product(product_id)
        if not product:
            raise HTTPException(status_code=400, detail=f"Sản phẩm {product_id} không tồn tại")
        already_reserved = min(qty, max(0, merged_reserved.get(product_id, 0)))
        unreserved_need = max(0, qty - already_reserved)
        if product.stock < unreserved_need:
            raise HTTPException(status_code=400, detail=f"Sản phẩm '{product.name}' không đủ tồn kho (Còn {product.stock})")

    if coupon and payload.couponCode:
        subtotal = sum(store.get_product(pid).price * qty for pid, qty in merged.items())
        if subtotal < coupon.min_order:
            raise HTTPException(status_code=400, detail=f"Đơn hàng tối thiểu {int(coupon.min_order):,}đ để dùng mã này")

    # Bước 2: trừ phần tồn kho chưa giữ chỗ (nếu đặt trực tiếp không qua giỏ) và tạo dòng đơn hàng
    items = []
    for product_id, qty in merged.items():
        product = store.get_product(product_id)
        already_reserved = min(qty, max(0, merged_reserved.get(product_id, 0)))
        unreserved_need = max(0, qty - already_reserved)
        product.stock = max(0, int(product.stock) - unreserved_need)
        items.append(OrderItem(
            product_id=product_id,
            qty=qty,
            product_name=product.name,
            unit_price=product.price,
        ))
        # Tự động đồng bộ số lượng tồn kho mới sang AI Advisor (Neo4j)
        prod_dict = {
            "id": product.id,
            "name": product.name,
            "sku": product.sku,
            "price": product.price,
            "category": product.category,
            "stock": product.stock,
            "description": product.description,
            "productType": product.product_type,
            "component_type": getattr(product, "component_type", None),
            "technical_attributes": getattr(product, "technical_attributes", {}),
        }
        background_tasks.add_task(_notify_ai_advisor_product_sync, prod_dict)

    final_note = payload.note or payload.notes or ""
    points_to_use = 0
    if isinstance(payload.usePoints, bool):
        points_to_use = getattr(current_user, 'points', 0) if payload.usePoints else 0
    elif isinstance(payload.usePoints, (int, float)):
        points_to_use = int(payload.usePoints)

    clean_addr = payload.shippingAddress.strip()
    if not clean_addr:
        raise HTTPException(status_code=400, detail="Địa chỉ nhận hàng không được để trống")
    
    clean_phone = re.sub(r"\s+", "", payload.phone.strip())
    norm_phone = ("0" + clean_phone[3:]) if clean_phone.startswith("+84") else clean_phone
    if not re.match(r"^0\d{9}$", norm_phone):
        raise HTTPException(status_code=400, detail="Số điện thoại phải đủ 10 chữ số (VD: 0912345678)")

    # Tự động đồng bộ thông tin người đặt (Họ tên, Số điện thoại, Địa chỉ giao hàng) vào hồ sơ của chính khách hàng đó trong DB
    customer_full_name = (payload.fullName or payload.customerName or "").strip() or None
    store.update_user_profile(
        current_user.id,
        full_name=customer_full_name,
        phone=norm_phone,
        address=clean_addr,
    )

    order = store.create_order(
        current_user.id, 
        norm_phone, 
        clean_addr, 
        items, 
        payment_method=payload.paymentMethod,
        note=final_note,
        use_points=max(0, points_to_use),
        coupon=coupon,
    )

    # Tự động gửi email xác nhận đơn hàng trong background
    if getattr(current_user, "email", None):
        background_tasks.add_task(
            send_order_confirmation,
            recipient_email=current_user.email,
            order=order,
            user_name=getattr(current_user, "full_name", None) or current_user.email,
        )

    return serialize_order(order)


@router.put("/{order_id}/cancel")
async def cancel_order(
    order_id: int,
    background_tasks: BackgroundTasks,
    current_user=Depends(get_current_user),
):
    order = store.get_order(order_id)
    if not order:
        raise HTTPException(status_code=404, detail='Không tìm thấy đơn hàng')
    if order.user_id != current_user.id:
        raise HTTPException(status_code=403, detail='Bạn không có quyền hủy đơn này')
    if getattr(order, 'payment_status', 'unpaid') in ('paid', 'partially_paid'):
        raise HTTPException(
            status_code=400,
            detail='Đơn hàng đã ghi nhận thanh toán qua SePay không thể tự hủy trực tiếp. Vui lòng liên hệ CSKH để được hỗ trợ hoàn tiền.',
        )
    if order.status not in ('pending', 'processing'):
        raise HTTPException(status_code=400, detail='Chỉ có thể hủy đơn đang chờ xử lý hoặc đang xử lý')
    updated = store.update_order_status(order_id, 'cancelled')
    # Đồng bộ lại tồn kho sau khi hoàn kho do hủy đơn
    for item in (getattr(updated, 'items', None) or []):
        prod = store.get_product(item.product_id)
        if prod and getattr(prod, 'sku', None):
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
    return serialize_order(updated)


@router.get("/my")
async def list_my_orders(current_user=Depends(get_current_user)):
    orders = store.list_orders_for_user(current_user.id)
    return [serialize_order(o) for o in orders]

@router.get("/warranty/search")
async def search_warranty(q: str):
    return store.search_warranty(q)


class SendInvoiceEmailRequest(BaseModel):
    email: Optional[str] = None


_INVOICE_EMAIL_LAST_SENT: dict[str, float] = {}
_INVOICE_EMAIL_COOLDOWN_SEC = 60


@router.post("/{order_id}/send-invoice-email")
async def send_invoice_email_endpoint(
    order_id: int,
    payload: Optional[SendInvoiceEmailRequest] = None,
    current_user=Depends(get_current_user),
):
    import time
    order = store.get_order(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn hàng")
    is_admin = getattr(current_user, "role", "") == "admin"
    if not is_admin and order.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Bạn không có quyền thao tác trên hóa đơn này")

    # Chống spam gửi lại email hóa đơn liên tục
    rl_key = f"{current_user.id}:{order_id}"
    now_ts = time.time()
    last_sent = _INVOICE_EMAIL_LAST_SENT.get(rl_key, 0.0)
    if now_ts - last_sent < _INVOICE_EMAIL_COOLDOWN_SEC:
        wait_sec = max(1, int(_INVOICE_EMAIL_COOLDOWN_SEC - (now_ts - last_sent)))
        raise HTTPException(
            status_code=429,
            detail=f"Vui lòng chờ {wait_sec} giây trước khi gửi lại hóa đơn cho đơn hàng #{order_id} để tránh spam email.",
        )

    user_obj = store.get_user(order.user_id)
    # Bảo mật: User thường chỉ được gửi hóa đơn về đúng email tài khoản chủ đơn (chỉ Admin mới được chỉ định email khác)
    if is_admin and payload and payload.email and payload.email.strip():
        target_email = payload.email.strip()
    else:
        target_email = getattr(user_obj, "email", None) or getattr(current_user, "email", None)

    if not target_email or "@" not in target_email:
        raise HTTPException(status_code=400, detail="Vui lòng cung cấp địa chỉ email hợp lệ để nhận hóa đơn điện tử")

    user_name = getattr(user_obj, "full_name", None) or getattr(current_user, "full_name", None) or getattr(current_user, "username", None) or target_email

    _INVOICE_EMAIL_LAST_SENT[rl_key] = now_ts
    res = await asyncio.to_thread(
        send_vat_invoice_email,
        recipient_email=target_email,
        order=order,
        user_name=user_name,
    )

    return {
        "success": True,
        "message": f"Hóa đơn điện tử VAT kiêm Phiếu xuất kho cho đơn hàng #{order_id} đã được gửi thành công tới {target_email}!",
        "recipient": target_email,
        "previewFile": res.get("preview_file"),
        "mode": res.get("mode"),
    }

