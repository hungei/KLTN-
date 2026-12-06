from datetime import datetime
import random
import uuid
from typing import Any, Dict, List, Optional
import jwt
from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel, Field
from app.core.config import settings
from app.services.data_store import Coupon, store
from app.api.routes.auth import get_current_user, require_admin

router = APIRouter()


def _try_get_optional_user(request: Request):
    auth_header = request.headers.get("authorization") or ""
    if not auth_header.lower().startswith("bearer "):
        return None
    token = auth_header[7:].strip()
    if not token:
        return None
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
        return store.get_user(int(payload["sub"]))
    except Exception:
        return None


def _get_user_spin_summary(user) -> Dict[str, int]:
    max_spins = int(store.spin_config.get("max_spins_per_user", 3) or 0)
    target_user = user or store.get_user(1)
    if not target_user:
        return {
            "maxSpinsPerUser": max_spins,
            "userSpinsUsed": 0,
            "userSpinsBonus": 0,
            "userSpinsRemaining": max_spins,
        }
    used = int(getattr(target_user, "spin_used", 0) or 0)
    bonus = int(getattr(target_user, "spin_bonus", 0) or 0)
    rem = max(0, max_spins + bonus - used)
    return {
        "maxSpinsPerUser": max_spins,
        "userSpinsUsed": used,
        "userSpinsBonus": bonus,
        "userSpinsRemaining": rem,
    }


def _get_user_wallet(user_id: int) -> List[Dict[str, Any]]:
    items = [
        uv
        for uv in store.user_vouchers
        if uv.get("user_id") == user_id and not uv.get("is_used", False) and int(uv.get("quantity", 1)) > 0
    ]
    # Đồng bộ số lượng tồn kho tổng của mã coupon tương ứng
    for uv in items:
        c_obj = store.get_coupon(str(uv.get("code", "")))
        if c_obj:
            uv["stockRemaining"] = int(getattr(c_obj, "quantity", 0))
            uv["discountPercent"] = c_obj.discount_percent
            uv["minOrder"] = int(round(c_obj.min_order))
    return sorted(items, key=lambda x: x.get("won_at", ""), reverse=True)


class ValidateCouponRequest(BaseModel):
    code: str
    orderTotal: float = Field(ge=0)


class ClaimSpinRewardRequest(BaseModel):
    rewardType: str  # 'coupon' | 'points' | 'gift'
    code: str
    points: int = 0
    label: str = ""
    description: str = ""


class CreateCouponRequest(BaseModel):
    code: str = Field(min_length=2, max_length=30, pattern=r"^[A-Za-z0-9_-]+$")
    discountPercent: int = Field(ge=1, le=100)
    minOrder: float = Field(ge=0)
    quantity: int = Field(default=100, ge=0)
    description: str = ""


class UpdateCouponRequest(BaseModel):
    discountPercent: Optional[int] = Field(default=None, ge=1, le=100)
    minOrder: Optional[float] = Field(default=None, ge=0)
    quantity: Optional[int] = Field(default=None, ge=0)
    description: Optional[str] = None
    isActive: Optional[bool] = None


class SpinConfigUpdateRequest(BaseModel):
    maxSpinsPerUser: int = Field(ge=0, le=1000)
    isEnabled: bool = True
    title: Optional[str] = None
    resetAllUsersSpins: bool = False
    resetAllUserSpins: bool = False


class SpinPrizeInput(BaseModel):
    type: str = "coupon"  # 'coupon' | 'gift' | 'points'
    code: str = Field(min_length=2, max_length=30)
    shortLabel: str = Field(min_length=1, max_length=30)
    subLabel: str = Field(default="", max_length=40)
    title: str = Field(min_length=2, max_length=160)
    description: str = ""
    discountPercent: int = Field(default=0, ge=0, le=100)
    minOrder: float = Field(default=0, ge=0)
    points: int = Field(default=0, ge=0, le=10000)
    quantity: int = Field(default=50, ge=0)
    color: str = "#4f46e5"
    isActive: bool = True


def _serialize_coupon(c: Coupon) -> Dict[str, Any]:
    return {
        "code": c.code,
        "discountPercent": c.discount_percent,
        "minOrder": int(round(c.min_order)),
        "quantity": int(getattr(c, "quantity", 100)),
        "usedCount": int(getattr(c, "used_count", 0)),
        "isActive": bool(c.is_active and int(getattr(c, "quantity", 100)) > 0),
        "description": c.description,
    }


def _sync_prize_with_coupon_store(prize: Dict[str, Any]) -> None:
    """
    Khi Admin thêm/sửa một phần quà trên Vòng Quay May Mắn,
    tự động đồng bộ mã đó cùng Số lượng (quantity), % Giảm, Đơn tối thiểu vào Kho Voucher chung (store.coupons)
    để liên kết 100% Khóa Ngoại giữa spin_prizes, coupons, user_vouchers và orders.
    """
    code = str(prize.get("code") or "").strip().upper()
    if not code:
        return
    p_type = str(prize.get("type") or "coupon")
    disc = max(0, int(prize.get("discountPercent") or (5 if p_type == "coupon" else 0)))
    min_ord = int(round(float(prize.get("minOrder") or 0)))
    qty = max(0, int(prize.get("quantity") or 0))
    desc = str(prize.get("description") or prize.get("title") or f"Ưu đãi {code}")
    existing = store.get_coupon(code)
    if existing:
        existing.discount_percent = disc
        existing.min_order = min_ord
        existing.quantity = qty
        existing.description = desc
        existing.is_active = qty > 0 and bool(prize.get("isActive", True))
    else:
        store.coupons[code] = Coupon(
            code=code,
            discount_percent=disc,
            min_order=min_ord,
            is_active=qty > 0 and bool(prize.get("isActive", True)),
            description=desc,
            quantity=qty,
            used_count=0,
        )


@router.get("/spin-wheel")
async def get_spin_wheel_state(request: Request):
    """
    Lấy cấu hình Vòng Quay May Mắn, danh sách các ô phần quà hiện có (kèm số lượng tồn),
    số lượt quay còn lại của khách hàng và Kho Voucher & Quà tặng cá nhân đã quay trúng.
    """
    user = _try_get_optional_user(request)
    # Đồng bộ số lượng các ô coupon trên vòng quay với store.coupons
    for sp in store.spin_prizes:
        if sp.get("type") == "coupon":
            c_obj = store.get_coupon(str(sp.get("code", "")))
            if c_obj:
                sp["quantity"] = int(getattr(c_obj, "quantity", sp.get("quantity", 0)))
                sp["discountPercent"] = c_obj.discount_percent
                sp["minOrder"] = int(round(c_obj.min_order))

    active_prizes = [p for p in store.spin_prizes if p.get("isActive", True)]
    target_user = user or store.get_user(1)
    spin_info = _get_user_spin_summary(target_user)
    return {
        "config": {
            "maxSpinsPerUser": spin_info["maxSpinsPerUser"],
            "isEnabled": bool(store.spin_config.get("is_enabled", True)),
            "title": store.spin_config.get("title") or "Vòng Quay May Mắn & Săn Voucher",
        },
        **spin_info,
        "prizes": active_prizes,
        "allPrizes": store.spin_prizes,
        "myWallet": _get_user_wallet(target_user.id) if target_user else [],
    }


@router.post("/spin")
async def execute_spin_wheel(request: Request):
    """
    Thực hiện 1 lượt quay Vòng Quay May Mắn trực tiếp trên CSDL Backend (kể cả khi khách quay trước khi đăng nhập):
    - Kiểm tra giới hạn số lượt quay do Admin cài đặt (`max_spins_per_user`).
    - Chọn ngẫu nhiên một phần quà còn số lượng (`quantity > 0`).
    - Trừ 1 lượt quay, trừ 1 số lượng của phần quà (đồng bộ tức thì xuống `spin_prizes` & `coupons` trong PostgreSQL và MongoDB).
    - Lưu / cộng dồn phần quà trúng thưởng vào bảng `user_vouchers` với đầy đủ Khóa Ngoại (`user_id`, `prize_id`, `coupon_code`).
    """
    current_user = _try_get_optional_user(request) or store.get_user(1)
    if not current_user:
        raise HTTPException(status_code=400, detail="Không tìm thấy hồ sơ người dùng để ghi nhận lượt quay.")

    if not store.spin_config.get("is_enabled", True):
        raise HTTPException(status_code=400, detail="Vòng quay may mắn hiện đang tạm đóng bởi Quản trị viên.")

    spin_info = _get_user_spin_summary(current_user)
    if spin_info["userSpinsRemaining"] <= 0:
        raise HTTPException(
            status_code=400,
            detail=f"Bạn đã sử dụng hết số lượt quay cho phép ({spin_info['userSpinsUsed']}/{spin_info['maxSpinsPerUser']} lượt).",
        )

    active_prizes = [p for p in store.spin_prizes if p.get("isActive", True)]
    if not active_prizes:
        raise HTTPException(status_code=400, detail="Hiện chưa có phần quà nào trên vòng quay.")

    eligible_indices = [idx for idx, p in enumerate(active_prizes) if int(p.get("quantity", 0)) > 0]
    if not eligible_indices:
        raise HTTPException(status_code=400, detail="Tất cả phần quà trên vòng quay đã hết số lượng.")

    chosen_idx = random.choice(eligible_indices)
    prize = active_prizes[chosen_idx]

    # 1. Trừ số lượng phần quà trên vòng quay & đồng bộ với Kho Voucher (store.coupons)
    prize["quantity"] = max(0, int(prize.get("quantity", 0)) - 1)
    prize["wonCount"] = int(prize.get("wonCount", 0) or 0) + 1
    code_upper = str(prize.get("code") or "").strip().upper()
    if code_upper:
        c_obj = store.get_coupon(code_upper)
        if c_obj:
            c_obj.quantity = prize["quantity"]
        else:
            _sync_prize_with_coupon_store(prize)

    # 2. Cộng lượt đã quay của khách hàng
    current_user.spin_used = int(getattr(current_user, "spin_used", 0) or 0) + 1

    # 3. Nếu trúng điểm thưởng -> cộng trực tiếp vào điểm tích lũy của khách
    added_points = 0
    if prize.get("type") == "points" and int(prize.get("points", 0)) > 0:
        added_points = int(prize["points"])
        current_user.points = int(getattr(current_user, "points", 0) or 0) + added_points

    # 4. Lưu và đồng bộ số lượng vào Kho Voucher & Quà cá nhân (`store.user_vouchers`) kèm đầy đủ FK
    now_iso = datetime.now().isoformat()
    existing_wallet_item = next(
        (
            uv
            for uv in store.user_vouchers
            if uv.get("user_id") == current_user.id
            and str(uv.get("code", "")).upper() == code_upper
            and not uv.get("is_used", False)
        ),
        None,
    )
    if existing_wallet_item:
        existing_wallet_item["quantity"] = int(existing_wallet_item.get("quantity", 1)) + 1
        existing_wallet_item["won_at"] = now_iso
        existing_wallet_item["prize_id"] = prize.get("id")
        existing_wallet_item["coupon_code"] = code_upper
        existing_wallet_item["title"] = prize.get("title")
        existing_wallet_item["description"] = prize.get("description")
    else:
        max_uv_id = max([int(u.get("id") or 0) for u in store.user_vouchers if isinstance(u, dict)] or [0])
        store.user_vouchers.insert(
            0,
            {
                "id": max_uv_id + 1,
                "user_id": current_user.id,
                "prize_id": prize.get("id"),
                "coupon_code": code_upper,
                "code": code_upper,
                "type": prize.get("type", "coupon"),
                "shortLabel": prize.get("shortLabel", ""),
                "title": prize.get("title", ""),
                "description": prize.get("description", ""),
                "discountPercent": int(prize.get("discountPercent") or 0),
                "minOrder": int(round(float(prize.get("minOrder") or 0))),
                "points": int(prize.get("points") or 0),
                "quantity": 1,
                "is_used": False,
                "used_order_id": None,
                "won_at": now_iso,
            },
        )

    store.notifications.insert(
        0,
        {
            "id": len(store.notifications) + 1,
            "user_id": current_user.id,
            "message": f"Chúc mừng! Bạn vừa quay trúng '{prize.get('title')}' — Đã lưu vào Kho Voucher & Quà của bạn!",
            "created_at": now_iso,
        },
    )
    store.persist()

    updated_spin = _get_user_spin_summary(current_user)
    return {
        "success": True,
        "prizeIndex": chosen_idx,
        "prize": prize,
        "addedPoints": added_points,
        "userPoints": int(getattr(current_user, "points", 0) or 0),
        **updated_spin,
        "prizes": active_prizes,
        "myWallet": _get_user_wallet(current_user.id),
    }


@router.put("/admin/spin-config")
async def admin_update_spin_config(payload: SpinConfigUpdateRequest, _admin=Depends(require_admin)):
    """Cài đặt giới hạn số lượt quay tối đa cho mỗi tài khoản từ trang Quản trị Admin."""
    store.spin_config["max_spins_per_user"] = int(payload.maxSpinsPerUser)
    store.spin_config["is_enabled"] = bool(payload.isEnabled)
    if payload.title is not None and payload.title.strip():
        store.spin_config["title"] = payload.title.strip()
    if payload.resetAllUsersSpins or payload.resetAllUserSpins:
        for u in store.users.values():
            u.spin_used = 0
    store.persist()
    return {
        "success": True,
        "config": {
            "maxSpinsPerUser": store.spin_config["max_spins_per_user"],
            "isEnabled": store.spin_config["is_enabled"],
            "title": store.spin_config["title"],
        },
    }


@router.post("/admin/spin-prizes")
async def admin_create_spin_prize(payload: SpinPrizeInput, _admin=Depends(require_admin)):
    """Thêm mới một phần quà vào Vòng Quay May Mắn từ trang Quản trị Admin."""
    code_upper = payload.code.strip().upper()
    new_prize = {
        "id": f"PRIZE_{uuid.uuid4().hex[:8].upper()}",
        "type": payload.type,
        "code": code_upper,
        "shortLabel": payload.shortLabel.strip(),
        "subLabel": payload.subLabel.strip(),
        "title": payload.title.strip(),
        "description": payload.description.strip(),
        "discountPercent": int(payload.discountPercent or 0),
        "minOrder": int(round(float(payload.minOrder or 0))),
        "points": int(payload.points or 0),
        "quantity": int(payload.quantity or 0),
        "color": payload.color or "#4f46e5",
        "isActive": bool(payload.isActive),
    }
    store.spin_prizes.append(new_prize)
    _sync_prize_with_coupon_store(new_prize)
    store.persist()
    return new_prize


@router.put("/admin/spin-prizes/{prize_id}")
async def admin_update_spin_prize(prize_id: str, payload: SpinPrizeInput, _admin=Depends(require_admin)):
    """Chỉnh sửa thông tin, số lượng, giá trị hoặc màu sắc của một phần quà trên Vòng Quay May Mắn."""
    target = next((p for p in store.spin_prizes if p.get("id") == prize_id), None)
    if not target:
        raise HTTPException(status_code=404, detail="Không tìm thấy phần quà trên vòng quay")
    target.update(
        {
            "type": payload.type,
            "code": payload.code.strip().upper(),
            "shortLabel": payload.shortLabel.strip(),
            "subLabel": payload.subLabel.strip(),
            "title": payload.title.strip(),
            "description": payload.description.strip(),
            "discountPercent": int(payload.discountPercent or 0),
            "minOrder": int(round(float(payload.minOrder or 0))),
            "points": int(payload.points or 0),
            "quantity": int(payload.quantity or 0),
            "color": payload.color or target.get("color", "#4f46e5"),
            "isActive": bool(payload.isActive),
        }
    )
    _sync_prize_with_coupon_store(target)
    store.persist()
    return target


@router.delete("/admin/spin-prizes/{prize_id}")
async def admin_delete_spin_prize(prize_id: str, _admin=Depends(require_admin)):
    """Xóa một phần quà khỏi Vòng Quay May Mắn."""
    before = len(store.spin_prizes)
    store.spin_prizes = [p for p in store.spin_prizes if p.get("id") != prize_id]
    if len(store.spin_prizes) == before:
        raise HTTPException(status_code=404, detail="Không tìm thấy phần quà cần xóa")
    store.persist()
    return {"success": True, "deletedId": prize_id}


@router.post('/validate')
async def validate_coupon(payload: ValidateCouponRequest):
    coupon = store.get_coupon(payload.code)
    if not coupon:
        raise HTTPException(status_code=404, detail='Mã giảm giá không tồn tại')
    if not coupon.is_active or int(getattr(coupon, "quantity", 100)) <= 0:
        raise HTTPException(status_code=400, detail='Mã giảm giá đã hết lượt sử dụng hoặc hết hạn')
    if payload.orderTotal < coupon.min_order:
        raise HTTPException(
            status_code=400,
            detail=f'Đơn hàng tối thiểu {int(coupon.min_order):,}đ để dùng mã này'
        )
    discount_amount = int(round(payload.orderTotal * coupon.discount_percent / 100))
    return {
        'code': coupon.code,
        'discountPercent': coupon.discount_percent,
        'discountAmount': discount_amount,
        'minOrder': int(round(coupon.min_order)),
        'quantity': int(getattr(coupon, "quantity", 100)),
        'description': coupon.description,
        'finalTotal': int(round(payload.orderTotal - discount_amount)),
    }


@router.post('/claim-reward')
async def claim_spin_reward(
    payload: ClaimSpinRewardRequest,
    current_user=Depends(get_current_user),
):
    """
    Chỉ đọc/đồng bộ trạng thái điểm và ví voucher hiện có của người dùng.
    (Chặn hoàn toàn lỗ hổng client tự gửi số điểm để cộng vô hạn — điểm chỉ được cộng
    trực tiếp trên server bên trong POST /api/coupons/spin sau khi xác thực lượt quay hợp lệ.)
    """
    return {
        "success": True,
        "rewardType": payload.rewardType,
        "code": payload.code,
        "addedPoints": 0,
        "userPoints": int(getattr(current_user, "points", 0) or 0),
        "myWallet": _get_user_wallet(current_user.id),
    }


@router.get('')
async def list_active_coupons():
    return [_serialize_coupon(c) for c in store.list_coupons() if c.is_active and int(getattr(c, "quantity", 100)) > 0]


@router.get('/admin/all')
async def admin_list_all_coupons(_=Depends(require_admin)):
    return [_serialize_coupon(c) for c in store.list_coupons()]


@router.post('')
async def create_coupon(payload: CreateCouponRequest, _=Depends(require_admin)):
    if store.get_coupon(payload.code):
        raise HTTPException(status_code=400, detail='Mã giảm giá đã tồn tại')
    c = store.create_coupon(
        payload.code,
        payload.discountPercent,
        payload.minOrder,
        payload.description,
        quantity=payload.quantity,
    )
    return _serialize_coupon(c)


@router.put('/{code}')
async def update_coupon(code: str, payload: UpdateCouponRequest, _=Depends(require_admin)):
    c = store.update_coupon(
        code=code,
        discount_percent=payload.discountPercent,
        min_order=payload.minOrder,
        description=payload.description,
        quantity=payload.quantity,
        is_active=payload.isActive,
    )
    if not c:
        raise HTTPException(status_code=404, detail="Không tìm thấy mã giảm giá")
    return _serialize_coupon(c)


@router.delete('/{code}')
async def delete_coupon(code: str, _=Depends(require_admin)):
    if store.delete_coupon(code):
        return {"message": "Đã xóa mã giảm giá"}
    raise HTTPException(status_code=404, detail="Không tìm thấy mã giảm giá")
