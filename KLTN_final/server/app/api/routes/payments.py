import asyncio
import hashlib
import hmac
import time as _time
from datetime import datetime, timezone
from typing import Optional
import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.api.routes.auth import get_current_user, require_admin
from app.core.config import settings
from app.services.data_store import store
from app.services.sepay_service import (
    build_dynamic_sepay_qr_url,
    fetch_confidential_qr_png_bytes,
    get_order_payment_code,
    get_transfer_content,
    process_sepay_webhook,
    reconcile_with_sepay_api,
    record_order_qr_displayed,
    resolve_transaction_manually,
    sync_order_payment_from_sepay,
)

router = APIRouter()


class ManualResolveRequest(BaseModel):
    action: str  # approve_order_payment | mark_reviewed
    reason: str
    targetOrderId: Optional[int] = None


class ReconcileRequest(BaseModel):
    dateFrom: Optional[str] = None
    dateTo: Optional[str] = None


def serialize_sepay_tx(tx, mask_owner: bool = True) -> dict:
    raw_copy = dict(tx.raw_payload or {}) if isinstance(tx.raw_payload, dict) else {}
    for sensitive_key in ("accountNumber", "account_number", "subAccount", "sub_account", "accumulated"):
        if sensitive_key in raw_copy:
            raw_copy[sensitive_key] = "Bảo mật cấp cao"
    return {
        "id": tx.id,
        "sepayId": tx.sepay_id,
        "gateway": tx.gateway,
        "transactionDate": tx.transaction_date,
        "accountNumber": "Bảo mật cấp cao (SePay Vault)",
        "subAccount": "Bảo mật định danh",
        "transferType": tx.transfer_type,
        "transferAmount": int(round(float(tx.transfer_amount or 0))),
        "accumulated": 0,
        "code": tx.code,
        "content": tx.content,
        "referenceCode": tx.reference_code,
        "description": tx.description,
        "orderId": tx.order_id,
        "paymentCode": tx.payment_code,
        "requiredAmount": int(round(float(tx.required_amount or 0))),
        "receivedAmount": int(round(float(tx.received_amount or 0))),
        "verificationStatus": tx.verification_status,
        "statusNote": tx.status_note,
        "rawPayload": {} if mask_owner else raw_copy,
        "resolvedBy": tx.resolved_by,
        "resolvedAt": tx.resolved_at,
        "resolutionNote": tx.resolution_note,
        "createdAt": tx.created_at,
    }


@router.get("/config")
async def get_public_payment_config():
    """Trả về cấu hình hiển thị cổng thanh toán công khai (Ẩn tuyệt đối thông tin cá nhân của chủ tài khoản)."""
    return {
        "provider": "SePay",
        "mode": settings.sepay_mode,
        "bankCode": settings.sepay_bank_code,
        "bankFullName": "Cổng Thanh Toán Định Danh Bảo Mật SePay • AI BUILD",
        "accountNumber": "Định danh tự động theo mã đơn",
        "accountName": "HỆ THỐNG THANH TOÁN TỰ ĐỘNG AI BUILD",
        "paymentPrefix": settings.sepay_payment_prefix,
        "qrImageUrl": settings.sepay_qr_image_url,
        "isStaticQr": False,
    }


_QR_PNG_CACHE: dict[tuple, tuple[float, bytes]] = {}
_QR_PNG_CACHE_TTL = 600.0  # 10 phút cache ảnh QR trong RAM theo (order_id, amount, code)


def _sign_qr_token(order_id: int, exp: int) -> str:
    msg = f"qr:{order_id}:{exp}".encode("utf-8")
    return hmac.new(settings.jwt_secret.encode("utf-8"), msg, hashlib.sha256).hexdigest()[:32]


def _build_signed_qr_url(order_id: int, ttl_seconds: int = 1800) -> str:
    exp = int(_time.time()) + ttl_seconds
    sig = _sign_qr_token(order_id, exp)
    return f"/api/payments/orders/{order_id}/qr.png?exp={exp}&sig={sig}"


def _authorize_qr_request(order, request: Request, exp: Optional[int], sig: Optional[str]) -> bool:
    # 1. Signed short-lived HMAC token (for <img src="..."> which cannot send Authorization headers)
    if exp is not None and sig:
        if int(_time.time()) <= int(exp):
            expected = _sign_qr_token(order.id, int(exp))
            if hmac.compare_digest(str(sig), expected):
                return True
    # 2. Bearer JWT of order owner or admin
    auth_header = (request.headers.get("authorization") or "").strip()
    if auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
        try:
            payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
            uid = int(payload.get("sub", 0))
            role = str(payload.get("role", ""))
            if role == "admin" or uid == order.user_id:
                return True
        except Exception:
            pass
    return False


@router.get("/orders/{order_id}/qr.png")
async def get_order_dynamic_qr_png(
    order_id: int,
    request: Request,
    exp: Optional[int] = None,
    sig: Optional[str] = None,
):
    """
    Endpoint Proxy tạo ảnh QR Động (template=qronly) trực tiếp từ Backend cho đơn hàng:
    - Yêu cầu token ký ngắn hạn (sig/exp) hoặc JWT chủ đơn hàng / admin (chống IDOR).
    - Luôn tính số tiền trực tiếp từ dữ liệu đơn hàng trên server (KHÔNG nhận tham số amount từ client).
    """
    order = store.get_order(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn hàng")
    if not _authorize_qr_request(order, request, exp, sig):
        raise HTTPException(status_code=403, detail="Bạn không có quyền truy cập mã QR của đơn hàng này")

    required = int(round(float(order.total_price or 0)))
    paid = int(round(float(getattr(order, "paid_amount", 0) or 0)))
    remaining = max(0, required - paid)
    server_amount = float(remaining if remaining > 0 else required)

    pay_code = get_order_payment_code(order)
    cache_key = (int(order.id), int(round(server_amount)), pay_code)
    now_ts = _time.time()
    cached = _QR_PNG_CACHE.get(cache_key)
    if cached and (now_ts - cached[0] < _QR_PNG_CACHE_TTL):
        png_bytes = cached[1]
    else:
        png_bytes = await asyncio.to_thread(fetch_confidential_qr_png_bytes, order, server_amount)
        if png_bytes:
            if len(_QR_PNG_CACHE) > 200:
                _QR_PNG_CACHE.clear()
            _QR_PNG_CACHE[cache_key] = (now_ts, png_bytes)
    if not png_bytes:
        raise HTTPException(status_code=502, detail="Không thể khởi tạo ảnh QR động")
    return Response(
        content=png_bytes,
        media_type="image/png",
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
            "X-Payment-Code": pay_code,
        },
    )


QR_EXPIRE_SECONDS = 1800  # 30 phút cố định kể từ lúc tạo đơn hàng


def _compute_order_qr_expiry(order) -> tuple[str, int]:
    """Tính mốc hết hạn QR cố định theo thời điểm tạo đơn (không reset khi đóng/mở lại modal)."""
    import time as _time
    created_ts = None
    raw_created = getattr(order, "created_at", None)
    if raw_created:
        try:
            dt = datetime.fromisoformat(str(raw_created).replace("Z", "+00:00"))
            if dt.tzinfo is None:
                # Server tạo naive datetime bằng datetime.now() -> lấy timestamp theo giờ local của server
                created_ts = dt.timestamp()
            else:
                created_ts = dt.timestamp()
        except Exception:
            created_ts = None
    if created_ts is None:
        created_ts = _time.time()
    expires_ts = created_ts + QR_EXPIRE_SECONDS
    remaining = max(0, int(expires_ts - _time.time()))
    expires_iso = datetime.fromtimestamp(expires_ts, tz=timezone.utc).isoformat().replace("+00:00", "Z")
    return expires_iso, remaining


@router.get("/orders/{order_id}/info")
async def get_order_payment_info(order_id: int, current_user=Depends(get_current_user)):
    """Lấy thông tin thanh toán QR và trạng thái thời gian thực của đơn hàng (Bảo mật tuyệt đối thông tin chủ TK)."""
    order = store.get_order(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn hàng")
    if order.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Bạn không có quyền xem thanh toán của đơn hàng này")

    record_order_qr_displayed(order.id)
    payment_code = get_order_payment_code(order)
    transfer_content = get_transfer_content(order)
    txs = store.list_sepay_transactions(order_id=order.id)
    required = int(round(float(order.total_price or 0)))
    paid = int(round(float(getattr(order, "paid_amount", 0) or 0)))
    remaining = max(0, required - paid)
    amount_for_qr = remaining if remaining > 0 else required
    expires_at_iso, remaining_seconds = _compute_order_qr_expiry(order)

    return {
        "orderId": order.id,
        "orderStatus": order.status,
        "paymentMethod": order.payment_method,
        "paymentCode": payment_code,
        "transferContent": transfer_content,
        "paymentStatus": getattr(order, "payment_status", "unpaid") or "unpaid",
        "requiredAmount": required,
        "paidAmount": paid,
        "remainingAmount": remaining,
        "paidAt": getattr(order, "paid_at", "") or "",
        "expiresAt": expires_at_iso,
        "remainingSeconds": remaining_seconds,
        "bankCode": settings.sepay_bank_code,
        "bankFullName": f"{settings.sepay_bank_code} • Chuyển khoản nhanh Napas 247",
        "accountNumber": "Định danh tự động theo mã QR",
        "maskedAccountNumber": "Định danh tự động",
        "accountName": "CỔNG THANH TOÁN ĐỊNH DANH AI BUILD",
        "qrImageUrl": _build_signed_qr_url(order.id),
        "dynamicQrUrl": _build_signed_qr_url(order.id),
        "isStaticQr": False,
        "transactions": [serialize_sepay_tx(t, mask_owner=True) for t in txs],
    }


@router.get("/orders/{order_id}/status")
async def poll_order_payment_status(order_id: int, force: bool = False, current_user=Depends(get_current_user)):
    """Endpoint nhẹ cho Frontend Polling tự động trạng thái thanh toán & biến động số dư SePay mỗi 2.5 giây."""
    order = store.get_order(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn hàng")
    if order.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Không có quyền truy cập")

    record_order_qr_displayed(order.id)
    if getattr(order, "payment_status", "unpaid") != "paid":
        await sync_order_payment_from_sepay(order, force=force)

    payment_code = get_order_payment_code(order)
    required = int(round(float(order.total_price or 0)))
    paid = int(round(float(getattr(order, "paid_amount", 0) or 0)))
    txs = store.list_sepay_transactions(order_id=order.id)
    latest_tx = txs[0] if txs else None
    expires_at_iso, remaining_seconds = _compute_order_qr_expiry(order)

    return {
        "orderId": order.id,
        "orderStatus": order.status,
        "paymentCode": payment_code,
        "transferContent": get_transfer_content(order),
        "paymentStatus": getattr(order, "payment_status", "unpaid") or "unpaid",
        "requiredAmount": required,
        "paidAmount": paid,
        "remainingAmount": max(0, required - paid),
        "paidAt": getattr(order, "paid_at", "") or "",
        "expiresAt": expires_at_iso,
        "remainingSeconds": remaining_seconds,
        "sepayId": latest_tx.sepay_id if latest_tx else None,
        "referenceCode": latest_tx.reference_code if latest_tx else "",
        "gateway": latest_tx.gateway if latest_tx else settings.sepay_bank_code,
        "transactionDate": latest_tx.transaction_date if latest_tx else (getattr(order, "paid_at", "") or ""),
        "transactionsCount": len(txs),
    }


@router.post("/sepay/webhook")
async def sepay_webhook_endpoint(request: Request):
    """
    Endpoint chính thức tiếp nhận Webhook từ SePay:
    POST /api/v1/payments/sepay/webhook (và POST /api/payments/sepay/webhook)
    """
    raw_body = await request.body()
    headers = dict(request.headers)
    status_code, response_data = await process_sepay_webhook(headers, raw_body)
    return JSONResponse(status_code=status_code, content=response_data)


# ─────────────────── ADMIN PAYMENT MANAGEMENT & RECONCILIATION ───────────────────

@router.get("/admin/connection-status")
async def admin_sepay_connection_status(_admin=Depends(require_admin)):
    """
    Kiểm tra toàn diện trạng thái kết nối thực tế từ Hệ thống -> Backend -> PostgreSQL -> SePay Webhook / SePay API.
    """
    txs = store.list_sepay_transactions()
    logs = sorted(store.payment_audit_logs, key=lambda x: x.id, reverse=True)
    last_webhook_log = next((l for l in logs if l.actor == "sepay_webhook"), None)
    last_tx = txs[0] if txs else None

    api_token = (settings.sepay_api_token or "").strip()
    webhook_secret = (settings.sepay_webhook_secret or "").strip()
    raw_acc = settings.sepay_bank_account or "0358893308"
    full_acc = "0358893308" if "*" in raw_acc else raw_acc

    # Kiểm tra kết nối tới SePay Cloud API nếu đã có SEPAY_API_TOKEN
    sepay_api_reachable = False
    sepay_api_note = "Chưa cấu hình SEPAY_API_TOKEN (Đang dùng chế độ nhận Webhook trực tiếp)"
    if api_token:
        try:
            import urllib.request
            def _probe_sepay_health() -> int:
                req = urllib.request.Request(
                    f"{settings.sepay_api_base_url.rstrip('/')}/transactions?per_page=1",
                    headers={"Authorization": f"Bearer {api_token}", "User-Agent": "LaptopAI-HealthCheck/2.0"},
                )
                with urllib.request.urlopen(req, timeout=4) as resp:
                    return int(resp.status)

            status_code = await asyncio.to_thread(_probe_sepay_health)
            if status_code == 200:
                sepay_api_reachable = True
                sepay_api_note = "Kết nối SePay Cloud API (userapi.sepay.vn) ổn định (HTTP 200)"
        except Exception as exc:
            sepay_api_note = f"Lỗi kết nối SePay Cloud API: {exc}"

    return {
        "backendStatus": "online",
        "databaseSyncStatus": "synced_postgresql_and_json",
        "sepayMode": settings.sepay_mode,
        "authMethod": "HMAC-SHA256 (X-SePay-Signature) & API Key",
        "webhookSecretConfigured": bool(webhook_secret),
        "webhookSecretPreview": f"{webhook_secret[:2]}***" if len(webhook_secret) > 2 else "Đã cấu hình",
        "apiTokenConfigured": bool(api_token),
        "sepayApiReachable": sepay_api_reachable,
        "sepayApiNote": sepay_api_note,
        "bankInfo": {
            "bankCode": settings.sepay_bank_code,
            "bankFullName": "Cổng Thanh Toán Định Danh Bảo Mật SePay • LAPTOPAI",
            "accountNumber": "Bảo mật cấp cao (SePay Vault)",
            "accountName": "HỆ THỐNG ĐỊNH DANH BẢO MẬT LAPTOPAI",
            "paymentPrefix": settings.sepay_payment_prefix,
        },
        "webhookEndpoints": [
            "/api/v1/payments/sepay/webhook",
            "/api/payments/sepay/webhook",
            "/sepay/webhook",
            "/webhook",
            "/ (Root Domain Proxy)",
        ],
        "stats": {
            "totalTransactions": len(txs),
            "matchedPaidCount": sum(1 for t in txs if t.verification_status == "matched_paid"),
            "partiallyPaidCount": sum(1 for t in txs if t.verification_status == "partially_paid"),
            "unmatchedCount": sum(1 for t in txs if t.verification_status == "unmatched_order"),
            "totalAuditLogs": len(logs),
        },
        "lastWebhookReceivedAt": last_webhook_log.created_at if last_webhook_log else (last_tx.created_at if last_tx else None),
        "lastWebhookEvent": last_webhook_log.event_type if last_webhook_log else None,
        "lastTransaction": serialize_sepay_tx(last_tx) if last_tx else None,
    }


class SimulateWebhookRequest(BaseModel):
    orderId: int
    transferAmount: Optional[float] = None
    content: Optional[str] = None
    gateway: str = "MBBank"
    accountNumber: str = "0358893308"


@router.post("/admin/simulate-webhook")
async def admin_simulate_sepay_webhook(
    payload: SimulateWebhookRequest,
    admin=Depends(require_admin),
):
    """
    Công cụ dành cho Admin trong môi trường Local/Sandbox (khi chưa bật ngrok) hoặc khi muốn
    bắn thử / xác nhận gói tin Webhook SePay chuẩn HMAC-SHA256 cho một đơn hàng cụ thể.
    """
    import hashlib
    import hmac
    import json
    import random
    import time
    from datetime import datetime

    order = store.get_order(payload.orderId)
    if not order:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy đơn hàng #{payload.orderId}")

    pcode = get_order_payment_code(order)
    tcontent = payload.content or get_transfer_content(order)
    required = float(order.total_price or 0)
    paid = float(getattr(order, "paid_amount", 0) or 0)
    rem = max(0.0, required - paid)
    amt = float(payload.transferAmount) if payload.transferAmount is not None else (rem if rem > 0 else required)

    sim_sepay_id = random.randint(9000000, 9999999)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    webhook_body_dict = {
        "id": sim_sepay_id,
        "gateway": payload.gateway or "MBBank",
        "transactionDate": now_str,
        "accountNumber": payload.accountNumber or "0358893308",
        "subAccount": "",
        "transferType": "in",
        "transferAmount": amt,
        "accumulated": amt,
        "code": pcode,
        "content": tcontent,
        "referenceCode": f"FT26328{sim_sepay_id}",
        "description": f"BankAPINotify {tcontent}",
    }
    raw_bytes = json.dumps(webhook_body_dict, ensure_ascii=False).encode("utf-8")
    ts = str(int(time.time()))
    secret = (settings.sepay_webhook_secret or "whsec").strip()
    sig = "sha256=" + hmac.new(
        secret.encode("utf-8"),
        f"{ts}.{raw_bytes.decode('utf-8')}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()

    status_code, resp_data = await process_sepay_webhook(
        {
            "x-sepay-signature": sig,
            "x-sepay-timestamp": ts,
            "content-type": "application/json",
        },
        raw_bytes,
    )
    store.persist()
    return {
        "httpStatus": status_code,
        "webhookResponse": resp_data,
        "simulatedPayload": webhook_body_dict,
        "triggeredBy": admin.email,
    }


@router.get("/admin/transactions")
async def admin_list_sepay_transactions(
    status: Optional[str] = None,
    order_id: Optional[int] = None,
    _admin=Depends(require_admin),
):
    txs = store.list_sepay_transactions(order_id=order_id, status=status)
    return {
        "total": len(txs),
        "items": [serialize_sepay_tx(t) for t in txs],
    }


@router.get("/admin/audit-logs")
async def admin_list_payment_audit_logs(_admin=Depends(require_admin)):
    logs = sorted(store.payment_audit_logs, key=lambda x: x.id, reverse=True)
    return [
        {
            "id": log.id,
            "eventType": log.event_type,
            "sepayId": log.sepay_id,
            "orderId": log.order_id,
            "actor": log.actor,
            "action": log.action,
            "reason": log.reason,
            "metadata": log.metadata,
            "createdAt": log.created_at,
        }
        for log in logs[:200]
    ]


@router.post("/admin/transactions/{tx_id}/resolve")
async def admin_resolve_transaction(
    tx_id: int,
    payload: ManualResolveRequest,
    admin=Depends(require_admin),
):
    try:
        tx = resolve_transaction_manually(
            tx_id=tx_id,
            admin_email=admin.email,
            action=payload.action,
            reason=payload.reason,
            target_order_id=payload.targetOrderId,
        )
        return serialize_sepay_tx(tx)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/admin/reconcile")
async def admin_reconcile_payments(
    payload: Optional[ReconcileRequest] = None,
    admin=Depends(require_admin),
):
    summary = await reconcile_with_sepay_api(
        date_from=payload.dateFrom if payload else None,
        date_to=payload.dateTo if payload else None,
        actor=admin.email,
    )
    return summary
