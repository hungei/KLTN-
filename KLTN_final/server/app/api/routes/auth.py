import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from app.core.config import settings
from app.services.data_store import store, verify_password

router = APIRouter()
security = HTTPBearer()
security_optional = HTTPBearer(auto_error=False)

# Server-side JWT revocation & token_version tracking (in-memory, thread-safe)
_TOKEN_LOCK = threading.Lock()
_REVOKED_TOKENS: Dict[str, float] = {}   # jti -> exp_timestamp
_USER_TOKEN_VERSION: Dict[int, int] = {} # user_id -> version (tăng khi đổi mật khẩu)


def _prune_revoked_tokens(now_ts: float) -> None:
    expired = [jti for jti, exp_ts in _REVOKED_TOKENS.items() if exp_ts <= now_ts]
    for jti in expired:
        _REVOKED_TOKENS.pop(jti, None)


def _is_token_valid_payload(payload: dict) -> bool:
    jti = payload.get("jti")
    user_id = int(payload.get("sub", 0))
    tv = int(payload.get("tv", 0))
    now_ts = time.time()
    with _TOKEN_LOCK:
        _prune_revoked_tokens(now_ts)
        if jti and jti in _REVOKED_TOKENS:
            return False
        current_tv = _USER_TOKEN_VERSION.get(user_id, 0)
        if tv < current_tv:
            return False
    return True


class LoginRequest(BaseModel):
    email: str
    password: str


class RegisterRequest(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=254)
    password: str
    fullName: str = Field(min_length=1, max_length=100)


class UpdateProfileRequest(BaseModel):
    fullName: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None


class ChangePasswordRequest(BaseModel):
    currentPassword: str
    newPassword: str


def create_token(user_id: int, role: str) -> str:
    with _TOKEN_LOCK:
        tv = _USER_TOKEN_VERSION.get(int(user_id), 0)
    payload = {
        "sub": str(user_id),
        "role": role,
        "jti": str(uuid.uuid4()),
        "tv": tv,
        "exp": datetime.now(timezone.utc) + timedelta(hours=12),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, settings.jwt_secret, algorithms=["HS256"])
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=401, detail="Token không hợp lệ") from exc
    if not _is_token_valid_payload(payload):
        raise HTTPException(status_code=401, detail="Phiên đăng nhập đã hết hiệu lực, vui lòng đăng nhập lại")
    user = store.get_user(int(payload["sub"]))
    if not user:
        raise HTTPException(status_code=401, detail="Người dùng không tồn tại")
    return user


def get_optional_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_optional)):
    if not credentials:
        return None
    try:
        payload = jwt.decode(credentials.credentials, settings.jwt_secret, algorithms=["HS256"])
        if not _is_token_valid_payload(payload):
            return None
        return store.get_user(int(payload["sub"]))
    except Exception:
        return None


def serialize_user(user):
    user_orders = sorted(
        store.list_orders_for_user(user.id),
        key=lambda o: o.id,
        reverse=True,
    )
    latest_order = user_orders[0] if user_orders else None

    phone = (getattr(user, "phone", "") or "").strip()
    addresses = list(getattr(user, "addresses", []) or [])

    if latest_order:
        if not phone and getattr(latest_order, "phone", ""):
            phone = latest_order.phone.strip()
            user.phone = phone
        if getattr(latest_order, "shipping_address", ""):
            latest_addr = latest_order.shipping_address.strip()
            if latest_addr and latest_addr not in addresses:
                addresses.insert(0, latest_addr)
                user.addresses = addresses

    return {
        "id": user.id,
        "email": user.email,
        "fullName": user.full_name,
        "role": user.role,
        "createdAt": user.created_at,
        "points": int(getattr(user, "points", 0) or 0),
        "phone": phone,
        "addresses": addresses,
        "lastOrderPhone": latest_order.phone if latest_order else phone,
        "lastOrderAddress": latest_order.shipping_address if latest_order else (addresses[0] if addresses else ""),
        "lastPaymentMethod": latest_order.payment_method if latest_order else "bank",
        "ordersCount": len(user_orders),
    }


DEFAULT_ADMIN_EMAILS = {"admin@techshop.vn", "lqhung1002@gmail.com", "vud.ng16@gmail.com"}


def require_admin(current_user=Depends(get_current_user)):
    user_email = (getattr(current_user, "email", "") or "").strip().lower()
    if user_email in DEFAULT_ADMIN_EMAILS and current_user.role != "admin":
        current_user.role = "admin"
        store.update_user(current_user.id, role="admin")
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Chỉ quản trị viên mới có quyền truy cập")
    return current_user


# Chống tấn công Brute-Force đăng nhập: Tối đa 5 lần thử sai liên tiếp trong 60 giây cho mỗi Email/IP
_LOGIN_ATTEMPTS: Dict[str, List[float]] = {}
_MAX_LOGIN_ATTEMPTS = 5
_LOCKOUT_SECONDS = 60


@router.post("/login")
async def login(payload: LoginRequest, request: Request):
    client_ip = request.client.host if request.client else "unknown"
    attempt_key = f"{payload.email.strip().lower()}:{client_ip}"
    now_ts = time.time()
    recent_failures = [ts for ts in _LOGIN_ATTEMPTS.get(attempt_key, []) if now_ts - ts < _LOCKOUT_SECONDS]
    if len(recent_failures) >= _MAX_LOGIN_ATTEMPTS:
        wait_sec = max(1, int(_LOCKOUT_SECONDS - (now_ts - recent_failures[0])))
        raise HTTPException(
            status_code=429,
            detail=f"Tài khoản tạm khóa bảo mật {wait_sec} giây do nhập sai mật khẩu quá {_MAX_LOGIN_ATTEMPTS} lần liên tiếp.",
        )

    user = store.find_user_by_email(payload.email)
    if not user or not verify_password(payload.password, user.password):
        recent_failures.append(now_ts)
        _LOGIN_ATTEMPTS[attempt_key] = recent_failures
        raise HTTPException(status_code=400, detail="Email hoặc mật khẩu không đúng")

    _LOGIN_ATTEMPTS.pop(attempt_key, None)
    clean_email = (user.email or "").strip().lower()
    if clean_email in DEFAULT_ADMIN_EMAILS and user.role != "admin":
        user.role = "admin"
        store.update_user(user.id, role="admin")
    token = create_token(user.id, user.role)
    return {"token": token, "user": serialize_user(user)}


@router.post("/register")
async def register(payload: RegisterRequest):
    if store.find_user_by_email(payload.email):
        raise HTTPException(status_code=400, detail="Email đã được sử dụng")
    if len(payload.password) < 6:
        raise HTTPException(status_code=400, detail="Mật khẩu phải có ít nhất 6 ký tự")
    if not payload.fullName.strip():
        raise HTTPException(status_code=400, detail="Họ tên không được để trống")
    clean_email = payload.email.strip().lower()
    initial_role = "admin" if clean_email in DEFAULT_ADMIN_EMAILS else "user"
    user = store.create_user(clean_email, payload.password, payload.fullName.strip(), initial_role)
    token = create_token(user.id, user.role)
    return {"token": token, "user": serialize_user(user)}


@router.get("/me")
async def me(current_user=Depends(get_current_user)):
    return serialize_user(current_user)


@router.put("/profile")
async def update_profile(payload: UpdateProfileRequest, current_user=Depends(get_current_user)):
    user = store.update_user_profile(current_user.id, full_name=payload.fullName, phone=payload.phone, address=payload.address)
    if not user:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng")
    return serialize_user(user)

@router.put("/me")
async def update_me(payload: UpdateProfileRequest, current_user=Depends(get_current_user)):
    user = store.update_user_profile(current_user.id, full_name=payload.fullName, phone=payload.phone, address=payload.address)
    if not user:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng")
    return serialize_user(user)


@router.post("/logout")
async def logout(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_optional)):
    """Thu hồi JWT token hiện tại phía server ngay lập tức khi người dùng đăng xuất."""
    if credentials and credentials.credentials:
        try:
            payload = jwt.decode(credentials.credentials, settings.jwt_secret, algorithms=["HS256"])
            jti = payload.get("jti")
            exp_ts = float(payload.get("exp") or (time.time() + 43200))
            if jti:
                with _TOKEN_LOCK:
                    _REVOKED_TOKENS[jti] = exp_ts
        except Exception:
            pass
    return {"message": "Đăng xuất thành công"}


@router.put("/change-password")
async def change_password(payload: ChangePasswordRequest, current_user=Depends(get_current_user)):
    if not verify_password(payload.currentPassword, current_user.password):
        raise HTTPException(status_code=400, detail="Mật khẩu hiện tại không đúng")
    if len(payload.newPassword) < 6:
        raise HTTPException(status_code=400, detail="Mật khẩu mới phải có ít nhất 6 ký tự")
    store.change_user_password(current_user.id, payload.newPassword)
    with _TOKEN_LOCK:
        _USER_TOKEN_VERSION[current_user.id] = _USER_TOKEN_VERSION.get(current_user.id, 0) + 1
    new_token = create_token(current_user.id, current_user.role)
    return {"message": "Đổi mật khẩu thành công", "token": new_token}

@router.put("/me/password")
async def change_me_password(payload: ChangePasswordRequest, current_user=Depends(get_current_user)):
    if not verify_password(payload.currentPassword, current_user.password):
        raise HTTPException(status_code=400, detail="Mật khẩu hiện tại không đúng")
    if len(payload.newPassword) < 6:
        raise HTTPException(status_code=400, detail="Mật khẩu mới phải có ít nhất 6 ký tự")
    store.change_user_password(current_user.id, payload.newPassword)
    with _TOKEN_LOCK:
        _USER_TOKEN_VERSION[current_user.id] = _USER_TOKEN_VERSION.get(current_user.id, 0) + 1
    new_token = create_token(current_user.id, current_user.role)
    return {"message": "Đổi mật khẩu thành công", "token": new_token}
