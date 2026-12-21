from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Request, UploadFile, File
from pydantic import BaseModel, Field
from typing import Optional, List, Any, Dict
from datetime import datetime
from pathlib import Path
import shutil
import uuid

from app.api.routes.auth import require_admin
from app.core.paths import get_repo_root
from app.services.data_store import store, Promotion
from app.services.email_service import send_promotional_broadcast, generate_promotional_html, is_deliverable_email

router = APIRouter()


class CreatePromotionRequest(BaseModel):
    title: str = Field(min_length=2, max_length=150, description="Tên chương trình khuyến mãi")
    subtitle: Optional[str] = Field(default="", max_length=255, description="Mô tả phụ ngắn gọn")
    description: Optional[str] = Field(default="", description="Chi tiết nội dung khuyến mãi")
    badgeText: Optional[str] = Field(default="SIÊU ƯU ĐÃI", max_length=60)
    imageUrl: Optional[str] = Field(default="")
    ctaText: Optional[str] = Field(default="Săn Deal Ngay", max_length=50)
    ctaLink: Optional[str] = Field(default="/products", max_length=200)
    couponCode: Optional[str] = Field(default="", max_length=30)
    discountPercent: Optional[int] = Field(default=0, ge=0, le=100)
    startDate: Optional[str] = ""
    endDate: Optional[str] = ""
    themeClass: Optional[str] = "theme-fire"
    accentColor: Optional[str] = "#f43f5e"
    isActive: Optional[bool] = True
    sendEmail: Optional[bool] = False


class UpdatePromotionRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=150)
    subtitle: Optional[str] = Field(default=None, max_length=255)
    description: Optional[str] = None
    badgeText: Optional[str] = Field(default=None, max_length=60)
    imageUrl: Optional[str] = None
    ctaText: Optional[str] = Field(default=None, max_length=50)
    ctaLink: Optional[str] = Field(default=None, max_length=200)
    couponCode: Optional[str] = Field(default=None, max_length=30)
    discountPercent: Optional[int] = Field(default=None, ge=0, le=100)
    startDate: Optional[str] = None
    endDate: Optional[str] = None
    themeClass: Optional[str] = None
    accentColor: Optional[str] = None
    isActive: Optional[bool] = None


def _serialize_promotion(p: Promotion, include_stats: bool = False) -> Dict[str, Any]:
    data = {
        "id": p.id,
        "title": p.title,
        "subtitle": p.subtitle,
        "description": p.description,
        "badgeText": p.badge_text,
        "imageUrl": p.image_url,
        "ctaText": p.cta_text,
        "ctaLink": p.cta_link,
        "couponCode": p.coupon_code,
        "discountPercent": p.discount_percent,
        "startDate": p.start_date,
        "endDate": p.end_date,
        "themeClass": p.theme_class,
        "accentColor": p.accent_color,
        "isActive": p.is_active,
        "createdAt": p.created_at,
    }
    if include_stats:
        data["sentEmailCount"] = p.sent_email_count
    return data


def _get_customer_recipients() -> List[str]:
    """Lấy danh sách tất cả email khách hàng hợp lệ (user đăng ký + subscribers), loại bỏ mock domains."""
    users_emails = [u.email.strip() for u in store.list_users() if getattr(u, "email", None) and "@" in u.email]
    sub_emails = [s.strip() for s in store.subscribers if s and "@" in s]
    all_targets = list(dict.fromkeys(users_emails + sub_emails))
    return [e for e in all_targets if is_deliverable_email(e)]


def _purge_test_promotions() -> None:
    """Tự động dọn bỏ các banner test nội bộ (như 'Test Promo Admin') khỏi runtime store."""
    to_delete = [
        p.id
        for p in store.list_promotions(active_only=False)
        if "test promo" in (getattr(p, "title", "") or "").lower()
    ]
    for pid in to_delete:
        store.delete_promotion(pid)


# ─────────────────── Public Endpoint (Cho Trang Chủ Banner) ───────────────────

@router.get("")
@router.get("/")
async def get_active_promotions():
    """Lấy danh sách các chương trình khuyến mãi đang hoạt động để chạy banner trang chủ."""
    _purge_test_promotions()
    promos = store.list_promotions(active_only=True)
    return [_serialize_promotion(p) for p in promos]


# ─────────────────── Admin Endpoints ───────────────────

@router.get("/admin/all")
@router.get("/admin-list")
async def list_admin_promotions(_admin=Depends(require_admin)):
    """Admin lấy danh sách toàn bộ chương trình khuyến mãi kèm số liệu thống kê."""
    _purge_test_promotions()
    promos = store.list_promotions(active_only=False)
    recipients_count = len(_get_customer_recipients())
    return {
        "promotions": [_serialize_promotion(p, include_stats=True) for p in promos],
        "total": len(promos),
        "activeCount": len([p for p in promos if p.is_active]),
        "totalCustomerEmails": recipients_count,
    }


@router.post("")
@router.post("/")
async def create_promotion(
    payload: CreatePromotionRequest,
    background_tasks: BackgroundTasks,
    _admin=Depends(require_admin)
):
    """
    Tạo chương trình khuyến mãi:
    1. Lưu thông tin chương trình và kích hoạt banner chạy ở trang chủ.
    2. Tự động liên kết hoặc tạo mã Coupon nếu có khai báo mã.
    3. Tự động gửi email quảng cáo tới toàn bộ danh sách khách hàng có email qua Background Task.
    """
    coupon_clean = (payload.couponCode or "").strip().upper()
    if coupon_clean:
        # Nếu coupon chưa tồn tại trong kho mã, tự động tạo mới để khách hàng dùng được ngay
        existing_coupon = store.get_coupon(coupon_clean)
        if not existing_coupon:
            store.create_coupon(
                code=coupon_clean,
                discount_percent=payload.discountPercent or 10,
                min_order=0,
                description=f"Ưu đãi từ chiến dịch: {payload.title}",
                quantity=1000,
            )

    recipients = _get_customer_recipients()
    sent_count = len(recipients) if payload.sendEmail else 0

    promo = store.create_promotion(
        title=payload.title,
        subtitle=payload.subtitle or "",
        description=payload.description or "",
        badge_text=payload.badgeText or "SIÊU ƯU ĐÃI",
        image_url=payload.imageUrl or "",
        cta_text=payload.ctaText or "Săn Deal Ngay",
        cta_link=payload.ctaLink or "/products",
        coupon_code=coupon_clean,
        discount_percent=payload.discountPercent or 0,
        start_date=payload.startDate or "",
        end_date=payload.endDate or "",
        theme_class=payload.themeClass or "theme-fire",
        accent_color=payload.accentColor or "#f43f5e",
        is_active=bool(payload.isActive if payload.isActive is not None else True),
        sent_email_count=sent_count,
    )

    # Tự động gửi email quảng cáo cho danh sách khách hàng có email
    if payload.sendEmail and recipients:
        cta_url = payload.ctaLink or "http://localhost:5173/products"
        if cta_url.startswith("/"):
            cta_url = f"http://localhost:5173{cta_url}"

        discount_text = (
            f"Giảm ngay {payload.discountPercent}% cho toàn bộ đơn hàng khi nhập mã voucher!"
            if payload.discountPercent
            else "Ưu đãi đặc biệt khi mua sắm tại cửa hàng!"
        )

        email_content = payload.description.strip() if payload.description else (
            f"Chào mừng bạn đến với chương trình ưu đãi đặc biệt: {payload.title}!\n\n"
            f"{payload.subtitle or 'Hàng trăm sản phẩm công nghệ, laptop gaming và linh kiện PC đỉnh cao đang được giảm giá kịch sàn.'}\n"
            f"Hãy ghé ngay cửa hàng hoặc website TechShop để khám phá các sản phẩm hot nhất."
        )

        background_tasks.add_task(
            send_promotional_broadcast,
            recipients=recipients,
            campaign_title=payload.title,
            headline=payload.subtitle or payload.title,
            content=email_content,
            coupon_code=coupon_clean if coupon_clean else None,
            discount_text=discount_text,
            cta_url=cta_url,
        )

    return {
        "status": "success",
        "message": f"Tạo chương trình khuyến mãi '{promo.title}' thành công! Bạn có thể nhấn 'Gửi mail' bất kỳ lúc nào để phát sóng tới khách hàng.",
        "promotion": _serialize_promotion(promo),
        "sentEmailCount": sent_count,
        "isBannerActive": promo.is_active,
    }


@router.put("/{promo_id}")
async def update_promotion(
    promo_id: int,
    payload: UpdatePromotionRequest,
    _admin=Depends(require_admin)
):
    """Cập nhật chương trình khuyến mãi (sửa thông tin, bật/tắt banner trang chủ)."""
    update_data = {}
    if payload.title is not None:
        update_data["title"] = payload.title.strip()
    if payload.subtitle is not None:
        update_data["subtitle"] = payload.subtitle.strip()
    if payload.description is not None:
        update_data["description"] = payload.description.strip()
    if payload.badgeText is not None:
        update_data["badge_text"] = payload.badgeText.strip()
    if payload.imageUrl is not None:
        update_data["image_url"] = payload.imageUrl.strip()
    if payload.ctaText is not None:
        update_data["cta_text"] = payload.ctaText.strip()
    if payload.ctaLink is not None:
        update_data["cta_link"] = payload.ctaLink.strip()
    if payload.couponCode is not None:
        update_data["coupon_code"] = payload.couponCode.strip().upper()
    if payload.discountPercent is not None:
        update_data["discount_percent"] = payload.discountPercent
    if payload.startDate is not None:
        update_data["start_date"] = payload.startDate.strip()
    if payload.endDate is not None:
        update_data["end_date"] = payload.endDate.strip()
    if payload.themeClass is not None:
        update_data["theme_class"] = payload.themeClass.strip()
    if payload.accentColor is not None:
        update_data["accent_color"] = payload.accentColor.strip()
    if payload.isActive is not None:
        update_data["is_active"] = bool(payload.isActive)

    updated = store.update_promotion(promo_id, **update_data)
    if not updated:
        raise HTTPException(status_code=404, detail="Không tìm thấy chương trình khuyến mãi")

    return {
        "status": "success",
        "message": "Cập nhật chương trình khuyến mãi thành công!",
        "promotion": _serialize_promotion(updated),
    }


@router.delete("/{promo_id}")
async def delete_promotion(promo_id: int, _admin=Depends(require_admin)):
    """Xóa chương trình khuyến mãi."""
    ok = store.delete_promotion(promo_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Không tìm thấy chương trình khuyến mãi")
    return {"status": "success", "message": "Đã xóa chương trình khuyến mãi thành công"}


@router.post("/{promo_id}/broadcast")
async def broadcast_existing_promotion(
    promo_id: int,
    background_tasks: BackgroundTasks,
    _admin=Depends(require_admin)
):
    """Gửi hoặc phát lại email quảng cáo chương trình này cho toàn bộ khách hàng."""
    promo = store.get_promotion(promo_id)
    if not promo:
        raise HTTPException(status_code=404, detail="Không tìm thấy chương trình khuyến mãi")

    recipients = _get_customer_recipients()
    if not recipients:
        return {"status": "warning", "message": "Không tìm thấy địa chỉ email người nhận nào trong hệ thống.", "count": 0}

    cta_url = promo.cta_link or "http://localhost:5173/products"
    if cta_url.startswith("/"):
        cta_url = f"http://localhost:5173{cta_url}"

    discount_text = (
        f"Giảm ngay {promo.discount_percent}% cho toàn bộ đơn hàng khi nhập mã voucher!"
        if promo.discount_percent
        else "Ưu đãi độc quyền"
    )

    email_content = promo.description.strip() if promo.description else (
        f"Chào mừng bạn đến với chương trình ưu đãi đặc biệt: {promo.title}!\n\n"
        f"{promo.subtitle or 'Hàng trăm sản phẩm công nghệ đang được giảm giá cực sâu.'}\n"
        f"Ghé ngay TechShop để không bỏ lỡ cơ hội săn deal!"
    )

    background_tasks.add_task(
        send_promotional_broadcast,
        recipients=recipients,
        campaign_title=promo.title,
        headline=promo.subtitle or promo.title,
        content=email_content,
        coupon_code=promo.coupon_code if promo.coupon_code else None,
        discount_text=discount_text,
        cta_url=cta_url,
    )

    store.update_promotion(promo_id, sent_email_count=len(recipients))

    return {
        "status": "success",
        "message": f"Đã kích hoạt gửi email quảng cáo tới {len(recipients)} khách hàng!",
        "recipientsCount": len(recipients),
    }


@router.get("/{promo_id}/email-preview")
async def get_promotion_email_preview(promo_id: int, _admin=Depends(require_admin)):
    """Admin xem trước mẫu email HTML của chiến dịch khuyến mãi."""
    promo = store.get_promotion(promo_id)
    if not promo:
        raise HTTPException(status_code=404, detail="Không tìm thấy chương trình khuyến mãi")

    cta_url = promo.cta_link or "http://localhost:5173/products"
    if cta_url.startswith("/"):
        cta_url = f"http://localhost:5173{cta_url}"

    discount_text = (
        f"Giảm ngay {promo.discount_percent}% cho toàn bộ đơn hàng"
        if promo.discount_percent
        else "Ưu đãi đặc quyền"
    )

    html = generate_promotional_html(
        campaign_title=promo.title,
        headline=promo.subtitle or promo.title,
        content=promo.description or f"Nội dung khuyến mãi chiến dịch {promo.title}.",
        coupon_code=promo.coupon_code if promo.coupon_code else None,
        discount_text=discount_text,
        cta_url=cta_url,
    )

    return {"html": html, "campaign": promo.title}


_ALLOWED_BANNER_MIMES = {"image/png", "image/jpeg", "image/jpg", "image/webp", "image/gif"}


def _detect_banner_ext(header: bytes) -> str | None:
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if header.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if header.startswith(b"RIFF") and header[8:12] == b"WEBP":
        return ".webp"
    if header.startswith((b"GIF87a", b"GIF89a")):
        return ".gif"
    return None


@router.post("/upload-banner")
async def upload_banner_image(
    file: UploadFile = File(...),
    _admin=Depends(require_admin)
):
    """Tải lên hình ảnh banner tùy chỉnh từ máy tính cho chương trình khuyến mãi (chỉ chấp nhận ảnh raster hợp lệ)."""
    ctype = (file.content_type or "").lower().split(";")[0].strip()
    if ctype not in _ALLOWED_BANNER_MIMES:
        raise HTTPException(status_code=400, detail="Chỉ chấp nhận tệp ảnh PNG, JPG, WEBP, GIF (không hỗ trợ SVG)")

    content = await file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Kích thước ảnh banner tối đa là 10MB")
    safe_ext = _detect_banner_ext(content[:16])
    if not safe_ext:
        raise HTTPException(status_code=400, detail="Nội dung tệp không phải hình ảnh PNG/JPG/WEBP/GIF hợp lệ")

    repo_root = get_repo_root()
    banners_dir = repo_root / "Data" / "images" / "banners"
    banners_dir.mkdir(parents=True, exist_ok=True)

    safe_name = f"banner_{uuid.uuid4().hex[:10]}{safe_ext}"
    dest_path = banners_dir / safe_name

    try:
        with open(dest_path, "wb") as buffer:
            buffer.write(content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Không thể lưu hình ảnh: {str(e)}")

    image_url = f"/images/banners/{safe_name}"
    return {
        "status": "success",
        "imageUrl": image_url,
        "filename": safe_name
    }
