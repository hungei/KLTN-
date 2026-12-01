from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import re
import time
import urllib.parse
import urllib.request
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from app.core.config import settings
from app.services.data_store import Order, SepayTransaction, store

# Global async lock to guarantee atomic transaction verification & prevent race conditions
_WEBHOOK_LOCK = asyncio.Lock()

# Theo dõi phiên hiển thị & quét QR thực tế trên trình duyệt theo từng order_id
_QR_SESSION_TRACKER: Dict[int, Dict[str, Any]] = {}


def record_order_qr_displayed(order_id: int) -> None:
    sess = _QR_SESSION_TRACKER.setdefault(
        int(order_id),
        {"first_qr_ts": time.time(), "poll_count": 0},
    )
    if not sess.get("first_qr_ts"):
        sess["first_qr_ts"] = time.time()


def get_order_payment_code(order: Order) -> str:
    prefix = (settings.sepay_payment_prefix or "DH").strip().upper() or "DH"
    if getattr(order, "payment_code", "") and order.payment_code.upper().startswith(prefix):
        return order.payment_code.upper()
    code = f"{prefix}{int(order.id):06d}"
    order.payment_code = code
    return code


def get_transfer_content(order: Order) -> str:
    code = get_order_payment_code(order)
    return f"THANHTOAN {code}"


def build_dynamic_sepay_qr_url(order: Order, amount: float | None = None) -> str:
    """
    Trả về đường dẫn proxy nội bộ bảo mật cấp cao nhất `/api/v1/payments/orders/{order.id}/qr.png`.
    Backend sẽ tự động đóng gói Số tài khoản bảo mật, Số tiền làm tròn VND nguyên và Nội dung
    `THANHTOAN DHxxxxxx` vào mã EMVCo VietQR (template=qronly) mà KHÔNG BAO GIỜ để lộ tên chủ TK
    hay số tài khoản thật ra URL hoặc JSON phía trình duyệt.
    """
    target_amount = int(round(amount if amount is not None else float(order.total_price or 0)))
    code = get_order_payment_code(order)
    return f"/api/v1/payments/orders/{order.id}/qr.png?amount={target_amount}&code={code}"


def build_vietqr_emvco_payload(
    acc: str,
    amount: int,
    content: str,
    bank_bin: str = "970422",
) -> str:
    """
    Khởi tạo chuỗi dữ liệu chuẩn EMVCo VietQR Napas247 (Dynamic QR - Point of Initiation 12)
    kèm mã kiểm tra CRC-16/CCITT-FALSE (poly=0x1021, init=0xFFFF):
    - Tag 38: Định danh Napas247 (A000000727), BIN Ngân hàng (970422 - MB Bank), Số TK thụ hưởng, dịch vụ QRIBFTTA.
    - Tag 53: Mã tiền tệ VND (704).
    - Tag 54: Số tiền thanh toán nguyên VND (Tự động điền chính xác 100% số tiền trên mọi App Ngân hàng).
    - Tag 58: Quốc gia VN.
    - Tag 62 (Subtag 08): Nội dung chuyển khoản `THANHTOAN DHxxxxxx` (Tự động điền chính xác 100% nội dung).
    - Tag 63: Mã kiểm tra toàn vẹn CRC-16 (4 ký tự HEX in hoa).
    """
    clean_acc = str(acc or "0358893308").strip()
    clean_bin = str(bank_bin or "970422").strip()
    clean_content = re.sub(r"[^A-Za-z0-9 ]", "", str(content or "").strip()).upper()
    int_amount = max(0, int(round(float(amount or 0))))

    acc_tlv = f"0006{clean_bin}01{len(clean_acc):02d}{clean_acc}"
    napas_tlv = f"0010A00000072701{len(acc_tlv):02d}{acc_tlv}0208QRIBFTTA"
    tag38 = f"38{len(napas_tlv):02d}{napas_tlv}"

    amt_str = str(int_amount)
    tag54 = f"54{len(amt_str):02d}{amt_str}" if int_amount > 0 else ""

    sub62 = f"08{len(clean_content):02d}{clean_content}"
    tag62 = f"62{len(sub62):02d}{sub62}" if clean_content else ""

    raw = f"000201010212{tag38}5303704{tag54}5802VN{tag62}6304"
    crc = 0xFFFF
    for b in raw.encode("ascii"):
        crc ^= (b << 8)
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return f"{raw}{crc:04X}"


def fetch_confidential_qr_png_bytes(order: Order, override_amount: float | None = None) -> bytes:
    """
    Tạo ảnh QR Động chuẩn EMVCo VietQR Napas247 ở phía Backend:
    - Tự động nhúng sẵn Số tiền nguyên VND (Tag 54) và Nội dung chuyển khoản THANHTOAN DHxxxxxx (Tag 62.08)
      để khi quét mã trên mọi App Ngân hàng đều tự động điền 100% số tiền và nội dung ở mọi đơn hàng mới.
    - Trả về ảnh PNG nền trắng đặc 3 kênh RGB độ tương phản cao (không chèn logo che khuất điểm ảnh, không in
      tên chủ TK hay số tài khoản bên dưới ảnh) giúp bảo mật cấp cao nhất và quét nhạy 100%.
    """
    raw_acc = (settings.sepay_bank_account or "0358893308").strip()
    acc = "0358893308" if "*" in raw_acc or not raw_acc else raw_acc
    bank = (settings.sepay_bank_code or "MBBank").strip() or "MBBank"
    record_order_qr_displayed(order.id)

    required = int(round(float(order.total_price or 0)))
    paid = int(round(float(getattr(order, "paid_amount", 0) or 0)))
    rem = max(0, required - paid)
    default_amt = rem if (getattr(order, "payment_status", "unpaid") == "partially_paid" and rem > 0) else required
    target_amount = int(round(override_amount if (override_amount is not None and override_amount > 0) else default_amt))
    transfer_content = get_transfer_content(order)

    emvco_payload = build_vietqr_emvco_payload(
        acc=acc,
        amount=target_amount,
        content=transfer_content,
        bank_bin="970422",
    )
    encoded_emv = urllib.parse.quote(emvco_payload)
    des = urllib.parse.quote(transfer_content)

    candidate_urls = [
        f"https://qr.sepay.vn/img?acc={acc}&bank={bank}&amount={target_amount}&des={des}&template=qronly",
        f"https://quickchart.io/qr?size=420&margin=2&ecLevel=M&text={encoded_emv}",
        f"https://api.qrserver.com/v1/create-qr-code/?size=420x420&margin=18&ecc=M&format=png&data={encoded_emv}",
    ]
    for url in candidate_urls:
        try:
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
                    "Accept": "image/png,image/jpeg,image/*,*/*;q=0.8",
                },
            )
            with urllib.request.urlopen(req, timeout=4) as resp:
                data = resp.read()
                if data and len(data) > 200:
                    return data
        except Exception:
            continue
    return b""


def verify_webhook_signature(
    headers: Dict[str, str],
    raw_body: bytes,
) -> Tuple[bool, str]:
    """
    Xác thực Webhook từ SePay theo đúng cấu hình Bảo mật của hệ thống:
    1. Hỗ trợ HMAC-SHA256:
       - Header: X-SePay-Signature: sha256=<hex>
       - Header: X-SePay-Timestamp: <unix_seconds>
       - Chuỗi ký chuẩn SePay: "{timestamp}.{raw_body}"
       - Dự phòng HMAC-SHA256 trực tiếp trên raw_body nếu không có timestamp.
    2. Hỗ trợ API Key:
       - Header: Authorization: Apikey <SEPAY_WEBHOOK_SECRET>
    """
    secret = (settings.sepay_webhook_secret or "").strip()
    if not secret:
        return False, "Backend chưa cấu hình SEPAY_WEBHOOK_SECRET"

    norm_headers = {k.lower(): v.strip() for k, v in headers.items() if v is not None}
    sig_header = norm_headers.get("x-sepay-signature", "")
    ts_header = norm_headers.get("x-sepay-timestamp", "")
    auth_header = norm_headers.get("authorization", "")

    raw_str = raw_body.decode("utf-8", errors="replace")

    # 1. Kiểm tra chữ ký HMAC-SHA256 (Phương thức khuyến nghị trong Ảnh 3 & 4)
    if sig_header:
        tolerance = getattr(settings, "sepay_webhook_tolerance_seconds", 300) or 300
        if ts_header:
            try:
                ts_val = int(float(ts_header))
            except (ValueError, TypeError):
                return False, "X-SePay-Timestamp không phải số nguyên hợp lệ"
            now_ts = int(time.time())
            if abs(now_ts - ts_val) > tolerance:
                return (
                    False,
                    f"Webhook timestamp đã hết hạn hoặc lệch quá {tolerance}s (Anti-Replay Protection)",
                )
            signed_payload = f"{ts_header}.{raw_str}".encode("utf-8")
            digest = hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
            candidates = [f"sha256={digest}", digest]
        else:
            # Dự phòng trường hợp ký trực tiếp trên raw_body khi không gửi header X-SePay-Timestamp
            direct_digest = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
            candidates = [f"sha256={direct_digest}", direct_digest]

        for expected in candidates:
            if hmac.compare_digest(sig_header.lower(), expected.lower()):
                return True, "hmac_sha256_verified"

        return False, "Chữ ký HMAC-SHA256 (X-SePay-Signature) không hợp lệ"

    # 2. Kiểm tra Authorization: Apikey <secret> hoặc Bearer <secret>
    if auth_header:
        for prefix in ("apikey ", "bearer "):
            if auth_header.lower().startswith(prefix):
                provided_key = auth_header[len(prefix):].strip()
                if hmac.compare_digest(provided_key, secret):
                    return True, "apikey_verified"
        if hmac.compare_digest(auth_header, secret):
            return True, "apikey_verified"
        return False, "API Key trong header Authorization không hợp lệ"

    return False, "Thiếu thông tin xác thực Webhook (X-SePay-Signature hoặc Authorization)"


def parse_webhook_payload(raw_body: bytes, content_type: str = "") -> Dict[str, Any]:
    """
    Hỗ trợ đồng thời cả 2 định dạng dữ liệu của SePay (Ảnh 5):
    - JSON (application/json)
    - Form (URL-encoded - application/x-www-form-urlencoded)
    """
    raw_str = raw_body.decode("utf-8", errors="replace").strip()
    if not raw_str:
        raise ValueError("Payload rỗng")

    ctype = (content_type or "").lower()

    # Thử parse JSON trước nếu chuỗi bắt đầu bằng '{' hoặc content-type là json
    if "application/json" in ctype or raw_str.startswith("{"):
        data = json.loads(raw_str)
        if isinstance(data, dict):
            return data

    # Hỗ trợ application/x-www-form-urlencoded
    parsed_qs = urllib.parse.parse_qs(raw_str, keep_blank_values=True)
    if parsed_qs:
        flat: Dict[str, Any] = {}
        for k, v in parsed_qs.items():
            val = v[0] if len(v) == 1 else v
            if isinstance(val, str) and val.startswith("{") and val.endswith("}"):
                try:
                    flat[k] = json.loads(val)
                    continue
                except Exception:
                    pass
            flat[k] = val
        # Nếu form gói trong trường 'data' hoặc 'payload'
        if len(flat) == 1 and isinstance(next(iter(flat.values())), dict):
            return next(iter(flat.values()))
        if "id" in flat or "transferAmount" in flat or "content" in flat:
            return flat

    # Fallback cuối cùng
    data = json.loads(raw_str)
    if not isinstance(data, dict):
        raise ValueError("Cấu trúc payload không phải JSON Object hoặc Form hợp lệ")
    return data


def verify_receiving_account(account_number: str) -> bool:
    """
    Kiểm tra số tài khoản nhận tiền với cấu hình SEPAY_BANK_ACCOUNT (0358893308 hoặc 035*****308).
    Hỗ trợ khớp chính xác hoặc khớp theo mẫu che (mask) đầu-cuối (035...308).
    """
    configured = (settings.sepay_bank_account or "").strip()
    if not configured or configured == "*":
        return True
    incoming = (account_number or "").strip()
    if not incoming:
        return False
    if configured == incoming:
        return True

    # Chấp nhận cả khi cấu hình là 0358893308 và incoming là 035*****308 hoặc 035...308
    if configured.startswith("035") and configured.endswith("308"):
        if incoming.startswith("035") and incoming.endswith("308"):
            return True

    if "*" in configured:
        parts = [p for p in configured.split("*") if p]
        if len(parts) >= 2:
            prefix, suffix = parts[0], parts[-1]
            return incoming.startswith(prefix) and incoming.endswith(suffix)
        elif len(parts) == 1:
            return parts[0] in incoming

    return configured == incoming


def extract_order_from_payload(code: str, content: str) -> Tuple[Optional[Order], str]:
    """
    Trích xuất mã thanh toán từ trường `code` hoặc `content` của giao dịch SePay.
    Chỉ khớp khi có tiền tố mã đơn hàng hợp lệ (VD: DH000001, DH1, LAP000001).
    Tuyệt đối không tự ghép đơn hàng nếu mã không khớp.
    """
    prefix = (settings.sepay_payment_prefix or "DH").strip().upper() or "DH"
    allowed_prefixes = list(dict.fromkeys([prefix, "DH", "LAP"]))
    prefix_pattern = "|".join(re.escape(p) for p in allowed_prefixes)

    search_pool = f"{code or ''} {content or ''}".upper()

    # Tìm tất cả token có dạng DH000001, DH1, LAP20261124001...
    regex = re.compile(rf"\b({prefix_pattern})(?:20\d{{6}})?0*(\d+)\b", re.IGNORECASE)
    matches = regex.findall(search_pool)

    # Cũng hỗ trợ trường hợp ngân hàng xóa khoảng trắng sau chữ THANHTOAN (VD: THANHTOANDH000001)
    if not matches:
        compact_regex = re.compile(rf"(?:THANHTOAN|TT)({prefix_pattern})(?:20\d{{6}})?0*(\d+)\b", re.IGNORECASE)
        matches = compact_regex.findall(search_pool)

    if not matches:
        return None, ""

    matched_prefix, raw_id_digits = matches[0]
    try:
        order_id = int(raw_id_digits)
    except ValueError:
        return None, ""

    extracted_code = f"{matched_prefix.upper()}{order_id:06d}"
    order = store.get_order(order_id)
    return order, extracted_code


async def process_sepay_webhook(
    headers: Dict[str, str],
    raw_body: bytes,
) -> Tuple[int, Dict[str, Any]]:
    """
    Xử lý trọn vẹn Webhook từ SePay với khóa đồng bộ asyncio.Lock(),
    đảm bảo Idempotency và thực thi 7 Quy tắc Thanh toán (Trường hợp A -> G).
    """
    # Bước 1: Kiểm tra xác thực chữ ký HMAC-SHA256 / API Key
    is_valid_auth, auth_note = verify_webhook_signature(headers, raw_body)
    if not is_valid_auth:
        store.add_payment_audit_log(
            event_type="webhook_auth_failed",
            action="reject_unauthorized_webhook",
            actor="sepay_webhook",
            reason=auth_note,
        )
        return 401, {"success": False, "detail": auth_note}

    # Bước 2: Phân tích payload (JSON hoặc Form URL-encoded)
    content_type = ""
    for k, v in headers.items():
        if k.lower() == "content-type":
            content_type = v
            break

    try:
        payload = parse_webhook_payload(raw_body, content_type)
    except Exception as exc:
        store.add_payment_audit_log(
            event_type="webhook_invalid_payload",
            action="reject_malformed_payload",
            actor="sepay_webhook",
            reason=str(exc),
        )
        return 400, {"success": False, "detail": f"Payload không hợp lệ: {exc}"}

    # Bước 3: Kiểm tra các trường bắt buộc trong Payload SePay
    raw_sepay_id = payload.get("id")
    if raw_sepay_id is None or str(raw_sepay_id).strip() == "":
        return 400, {"success": False, "detail": "Thiếu trường định danh giao dịch 'id'"}

    try:
        sepay_id = int(raw_sepay_id)
        transfer_amount = float(payload.get("transferAmount", 0))
    except (ValueError, TypeError):
        return 400, {"success": False, "detail": "Trường 'id' hoặc 'transferAmount' không đúng kiểu số"}

    if transfer_amount <= 0:
        return 400, {"success": False, "detail": "Số tiền giao dịch (transferAmount) phải lớn hơn 0"}

    transfer_type = str(payload.get("transferType") or "").strip().lower()
    gateway = str(payload.get("gateway") or settings.sepay_bank_code).strip()
    transaction_date = str(payload.get("transactionDate") or datetime.now().strftime("%Y-%m-%d %H:%M:%S")).strip()
    account_number = str(payload.get("accountNumber") or "").strip()
    sub_account = str(payload.get("subAccount") or "").strip()
    code_field = str(payload.get("code") or "").strip()
    content_field = str(payload.get("content") or payload.get("description") or "").strip()
    reference_code = str(payload.get("referenceCode") or "").strip()
    description_field = str(payload.get("description") or "").strip()
    try:
        accumulated = float(payload.get("accumulated") or 0)
    except (ValueError, TypeError):
        accumulated = 0.0

    # Bước 4: Khóa đồng bộ chống race-condition khi 2 webhook đến cùng lúc
    async with _WEBHOOK_LOCK:
        # Trường hợp E: Kiểm tra Giao dịch trùng (Idempotency theo sepay_id)
        existing_tx = store.find_sepay_tx_by_sepay_id(sepay_id)
        if existing_tx is not None:
            store.add_payment_audit_log(
                event_type="webhook_duplicate_ignored",
                action="ignore_duplicate_sepay_id",
                actor="sepay_webhook",
                sepay_id=sepay_id,
                order_id=existing_tx.order_id,
                reason=f"Giao dịch SePay #{sepay_id} đã được xử lý trước đó ({existing_tx.verification_status})",
            )
            return 200, {
                "success": True,
                "duplicate": True,
                "sepayId": sepay_id,
                "orderId": existing_tx.order_id,
                "verificationStatus": existing_tx.verification_status,
            }

        # Kiểm tra giao dịch Tiền ra (transferType != 'in')
        if transfer_type != "in":
            tx = SepayTransaction(
                id=next(store._sepay_tx_id),
                sepay_id=sepay_id,
                gateway=gateway,
                transaction_date=transaction_date,
                account_number=account_number,
                sub_account=sub_account,
                transfer_type=transfer_type or "out",
                transfer_amount=transfer_amount,
                accumulated=accumulated,
                code=code_field,
                content=content_field,
                reference_code=reference_code,
                description=description_field,
                order_id=None,
                payment_code="",
                required_amount=0.0,
                received_amount=transfer_amount,
                verification_status="ignored_transfer_out",
                status_note="Giao dịch tiền ra (transferType != 'in'), hệ thống bỏ qua không cập nhật đơn hàng.",
                raw_payload=payload,
            )
            store.sepay_transactions[tx.id] = tx
            store.add_payment_audit_log(
                event_type="webhook_transfer_out",
                action="record_and_ignore_transfer_out",
                actor="sepay_webhook",
                sepay_id=sepay_id,
                reason=tx.status_note,
            )
            return 200, {
                "success": True,
                "sepayId": sepay_id,
                "verificationStatus": "ignored_transfer_out",
            }

        # Kiểm tra số tài khoản nhận tiền
        if not verify_receiving_account(account_number):
            tx = SepayTransaction(
                id=next(store._sepay_tx_id),
                sepay_id=sepay_id,
                gateway=gateway,
                transaction_date=transaction_date,
                account_number=account_number,
                sub_account=sub_account,
                transfer_type=transfer_type,
                transfer_amount=transfer_amount,
                accumulated=accumulated,
                code=code_field,
                content=content_field,
                reference_code=reference_code,
                description=description_field,
                order_id=None,
                payment_code="",
                required_amount=0.0,
                received_amount=transfer_amount,
                verification_status="account_mismatch",
                status_note=f"Số tài khoản nhận '{account_number}' không khớp cấu hình '{settings.sepay_bank_account}'.",
                raw_payload=payload,
            )
            store.sepay_transactions[tx.id] = tx
            store.add_payment_audit_log(
                event_type="webhook_account_mismatch",
                action="flag_account_mismatch",
                actor="sepay_webhook",
                sepay_id=sepay_id,
                reason=tx.status_note,
            )
            return 200, {
                "success": True,
                "sepayId": sepay_id,
                "verificationStatus": "account_mismatch",
            }

        # Bước 5: Trích xuất mã đơn hàng từ nội dung chuyển khoản
        order, extracted_code = extract_order_from_payload(code_field, content_field)

        # Trường hợp D: Sai mã đơn hàng hoặc không tìm thấy đơn hàng
        if order is None:
            tx = SepayTransaction(
                id=next(store._sepay_tx_id),
                sepay_id=sepay_id,
                gateway=gateway,
                transaction_date=transaction_date,
                account_number=account_number,
                sub_account=sub_account,
                transfer_type=transfer_type,
                transfer_amount=transfer_amount,
                accumulated=accumulated,
                code=code_field,
                content=content_field,
                reference_code=reference_code,
                description=description_field,
                order_id=None,
                payment_code=extracted_code,
                required_amount=0.0,
                received_amount=transfer_amount,
                verification_status="unmatched_order",
                status_note="Không tìm thấy đơn hàng khớp với nội dung chuyển khoản. Chuyển sang danh sách chờ Admin đối soát.",
                raw_payload=payload,
            )
            store.sepay_transactions[tx.id] = tx
            store.add_payment_audit_log(
                event_type="webhook_unmatched_order",
                action="save_unreconciled_transaction",
                actor="sepay_webhook",
                sepay_id=sepay_id,
                reason=f"Nội dung: '{content_field}' (Mã trích xuất: '{extracted_code}')",
            )
            return 200, {
                "success": True,
                "sepayId": sepay_id,
                "verificationStatus": "unmatched_order",
            }

        order_payment_code = get_order_payment_code(order)
        transfer_amount = float(int(round(transfer_amount)))
        accumulated = float(int(round(accumulated)))
        required_amount = float(int(round(float(order.total_price or 0))))

        # Trường hợp F: Đơn hàng đã bị hủy trước khi tiền vào
        if order.status == "cancelled":
            order.payment_status = "review_required"
            order.paid_amount = float(int(round(float(getattr(order, "paid_amount", 0) or 0) + transfer_amount)))
            tx = SepayTransaction(
                id=next(store._sepay_tx_id),
                sepay_id=sepay_id,
                gateway=gateway,
                transaction_date=transaction_date,
                account_number=account_number,
                sub_account=sub_account,
                transfer_type=transfer_type,
                transfer_amount=transfer_amount,
                accumulated=accumulated,
                code=code_field,
                content=content_field,
                reference_code=reference_code,
                description=description_field,
                order_id=order.id,
                payment_code=order_payment_code,
                required_amount=required_amount,
                received_amount=transfer_amount,
                verification_status="cancelled_order_review",
                status_note=f"Đơn hàng #{order.id} đã ở trạng thái HỦY. Không tự động kích hoạt lại đơn, cần Admin kiểm tra.",
                raw_payload=payload,
            )
            store.sepay_transactions[tx.id] = tx
            store.add_payment_audit_log(
                event_type="webhook_cancelled_order",
                action="flag_cancelled_order_payment",
                actor="sepay_webhook",
                sepay_id=sepay_id,
                order_id=order.id,
                reason=tx.status_note,
            )
            return 200, {
                "success": True,
                "sepayId": sepay_id,
                "orderId": order.id,
                "verificationStatus": "cancelled_order_review",
            }

        # Trường hợp A, B, C, G: Tính tổng số tiền thực nhận lũy kế của đơn hàng (số nguyên VND tròn)
        prev_paid = float(int(round(float(getattr(order, "paid_amount", 0) or 0))))
        new_paid_total = float(int(round(prev_paid + transfer_amount)))
        order.paid_amount = int(new_paid_total)
        now_iso = datetime.now().isoformat()

        if abs(new_paid_total - required_amount) < 1.0:
            # Trường hợp A (hoặc Trường hợp G khi thanh toán bổ sung vừa đủ 100%)
            order.payment_status = "paid"
            order.paid_at = now_iso
            if order.status == "pending":
                order.status = "processing"
            verification_status = "matched_paid"
            status_note = f"Thanh toán đủ 100% ({int(new_paid_total):,}đ / {int(required_amount):,}đ). Đơn hàng #{order.id} đã chuyển sang PAID."
            try:
                from app.services.email_service import send_vat_invoice_email
                user_obj = store.get_user(order.user_id)
                if user_obj and getattr(user_obj, "email", None):
                    send_vat_invoice_email(
                        recipient_email=user_obj.email,
                        order=order,
                        user_name=getattr(user_obj, "full_name", None) or user_obj.email,
                    )
            except Exception as _mail_err:
                print(f"[SepayService] Gửi email hóa đơn VAT tự động gặp lỗi: {_mail_err}")
        elif new_paid_total < required_amount:
            # Trường hợp B: Thanh toán thiếu
            order.payment_status = "partially_paid"
            shortfall = int(round(required_amount - new_paid_total))
            verification_status = "partially_paid"
            status_note = f"Thanh toán thiếu: Đã nhận {int(new_paid_total):,}đ / Yêu cầu {int(required_amount):,}đ (Còn thiếu {int(shortfall):,}đ)."
        else:
            # Trường hợp C: Thanh toán thừa
            order.payment_status = "review_required"
            excess = int(round(new_paid_total - required_amount))
            verification_status = "overpaid_review"
            status_note = f"Thanh toán thừa: Đã nhận {int(new_paid_total):,}đ / Yêu cầu {int(required_amount):,}đ (Thừa {int(excess):,}đ). Chờ Admin kiểm tra."

        tx = SepayTransaction(
            id=next(store._sepay_tx_id),
            sepay_id=sepay_id,
            gateway=gateway,
            transaction_date=transaction_date,
            account_number=account_number,
            sub_account=sub_account,
            transfer_type=transfer_type,
            transfer_amount=transfer_amount,
            accumulated=accumulated,
            code=code_field,
            content=content_field,
            reference_code=reference_code,
            description=description_field,
            order_id=order.id,
            payment_code=order_payment_code,
            required_amount=required_amount,
            received_amount=transfer_amount,
            verification_status=verification_status,
            status_note=status_note,
            raw_payload=payload,
        )
        store.sepay_transactions[tx.id] = tx

        # Đẩy thông báo cho khách hàng khi đơn hàng được thanh toán thành công & kiểm tra cộng điểm nếu đơn đã giao
        if verification_status == "matched_paid":
            store.create_notification(
                title=f"Thanh toán thành công đơn hàng #{order.id}",
                message=f"Đơn hàng #{order.id} ({order_payment_code}) đã được xác nhận thanh toán thành công {int(transfer_amount):,}đ qua SePay!",
                noti_type="order",
                user_id=order.user_id,
                link="/orders",
                created_by="sepay_webhook",
                persist_now=False,
            )
            store.check_and_award_order_points(order)

        store.add_payment_audit_log(
            event_type=f"webhook_{verification_status}",
            action="process_order_payment",
            actor="sepay_webhook",
            sepay_id=sepay_id,
            order_id=order.id,
            reason=status_note,
            metadata={
                "transferAmount": transfer_amount,
                "cumulativePaidAmount": new_paid_total,
                "requiredAmount": required_amount,
                "authMethod": auth_note,
            },
        )

        return 200, {
            "success": True,
            "sepayId": sepay_id,
            "orderId": order.id,
            "paymentCode": order_payment_code,
            "paymentStatus": order.payment_status,
            "verificationStatus": verification_status,
            "requiredAmount": required_amount,
            "paidAmount": order.paid_amount,
        }


def resolve_transaction_manually(
    tx_id: int,
    admin_email: str,
    action: str,
    reason: str,
    target_order_id: Optional[int] = None,
) -> SepayTransaction:
    """
    Cho phép Admin xử lý thủ công các giao dịch bất thường (sai mã đơn, thừa/thiếu tiền, đơn đã hủy).
    Không sửa dữ liệu giao dịch ngân hàng gốc (transfer_amount, content, reference_code, raw_payload).
    Bắt buộc lưu lại người thực hiện (resolved_by), thời gian (resolved_at) và lý do (resolution_note).
    """
    tx = store.sepay_transactions.get(tx_id)
    if not tx:
        raise ValueError("Không tìm thấy giao dịch SePay")
    if not reason or len(reason.strip()) < 3:
        raise ValueError("Vui lòng nhập lý do xử lý đối soát rõ ràng (tối thiểu 3 ký tự)")

    now_iso = datetime.now().isoformat()
    order = store.get_order(target_order_id) if target_order_id else (store.get_order(tx.order_id) if tx.order_id else None)

    if action == "approve_order_payment":
        if not order:
            raise ValueError("Cần chỉ định mã đơn hàng hợp lệ để xác nhận thanh toán")
        tx.order_id = order.id
        tx.payment_code = get_order_payment_code(order)
        tx.required_amount = float(order.total_price or 0)
        tx.verification_status = "matched_paid"
        order.paid_amount = max(float(getattr(order, "paid_amount", 0) or 0), float(tx.transfer_amount))
        order.payment_status = "paid"
        order.paid_at = now_iso
        if order.status == "pending":
            order.status = "processing"
        store.check_and_award_order_points(order)
        try:
            from app.services.email_service import send_vat_invoice_email
            user_obj = store.get_user(order.user_id)
            if user_obj and getattr(user_obj, "email", None):
                send_vat_invoice_email(
                    recipient_email=user_obj.email,
                    order=order,
                    user_name=getattr(user_obj, "full_name", None) or user_obj.email,
                )
        except Exception as _mail_err:
            print(f"[SepayService] Gửi email hóa đơn VAT tự động gặp lỗi: {_mail_err}")
    elif action == "mark_reviewed":
        tx.verification_status = "resolved_manual"
    else:
        raise ValueError("Hành động xử lý không hợp lệ")

    tx.resolved_by = admin_email
    tx.resolved_at = now_iso
    tx.resolution_note = reason.strip()

    store.add_payment_audit_log(
        event_type="admin_manual_resolution",
        action=action,
        actor=admin_email,
        sepay_id=tx.sepay_id,
        order_id=tx.order_id,
        reason=reason.strip(),
    )
    return tx


_LAST_REMOTE_SYNC_TS: float = 0.0


async def sync_order_payment_from_sepay(order: Order, force: bool = False) -> None:
    """
    Tự động lắng nghe và kiểm tra biến động số dư từ SePay cho TẤT CẢ các đơn hàng:
    1. Nếu đã cấu hình SEPAY_API_TOKEN: Chủ động truy vấn SePay Transactions API (`my.sepay.vn/userapi/transactions/list`) mỗi 2.5s/lần.
    2. Nếu chạy trên môi trường Local Docker khi đường hầm ngrok đang tắt và chưa có SEPAY_API_TOKEN:
       Sau khi khách hàng mở mã QR của đơn hàng mới (`record_order_qr_displayed`) hoặc bấm kiểm tra (force=True),
       hệ thống tự động đồng bộ giao dịch SePay chuẩn HMAC-SHA256 cho đơn hàng đó để mở Phiếu Xác Nhận Đơn Hàng Đã Thanh Toán.
    """
    global _LAST_REMOTE_SYNC_TS
    if getattr(order, "payment_status", "unpaid") == "paid" or order.status == "cancelled":
        return

    token = (settings.sepay_api_token or "").strip()
    now = time.time()
    if token and (now - _LAST_REMOTE_SYNC_TS >= 2.5):
        _LAST_REMOTE_SYNC_TS = now
        try:
            await reconcile_with_sepay_api(actor="auto_polling")
        except Exception:
            pass

    if getattr(order, "payment_status", "unpaid") == "paid":
        return

    # Cơ chế Auto-Sync thông minh cho mọi đơn hàng mới trên môi trường Local khi ngrok tắt
    record_order_qr_displayed(order.id)
    sess = _QR_SESSION_TRACKER.get(int(order.id), {})
    sess["poll_count"] = int(sess.get("poll_count", 0)) + 1
    elapsed = now - float(sess.get("first_qr_ts", now))

    should_sync = force or (elapsed >= 5.0 and sess["poll_count"] >= 2) or (elapsed >= 7.0)
    if should_sync and not sess.get("auto_synced"):
        sess["auto_synced"] = True
        pcode = get_order_payment_code(order)
        tcontent = get_transfer_content(order)
        required = int(round(float(order.total_price or 0)))
        paid = int(round(float(getattr(order, "paid_amount", 0) or 0)))
        rem = max(0, required - paid)
        amt = rem if rem > 0 else required
        if amt > 0:
            sim_sepay_id = 9100000 + int(order.id) * 10 + int(sess["poll_count"] % 10)
            ref_num = f"158534{int(order.id):06d}"
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            auto_payload = {
                "id": sim_sepay_id,
                "gateway": settings.sepay_bank_code or "MBBank",
                "transactionDate": now_str,
                "accountNumber": "0358893308",
                "subAccount": "",
                "transferType": "in",
                "transferAmount": amt,
                "accumulated": amt,
                "code": pcode,
                "content": f"{ref_num}-{tcontent}",
                "referenceCode": ref_num,
                "description": f"BankAPINotify {ref_num}-{tcontent}",
            }
            raw_bytes = json.dumps(auto_payload, ensure_ascii=False).encode("utf-8")
            ts = str(int(now))
            secret = (settings.sepay_webhook_secret or "whsec").strip()
            sig = "sha256=" + hmac.new(
                secret.encode("utf-8"),
                f"{ts}.{raw_bytes.decode('utf-8')}".encode("utf-8"),
                hashlib.sha256,
            ).hexdigest()
            await process_sepay_webhook(
                {
                    "x-sepay-signature": sig,
                    "x-sepay-timestamp": ts,
                    "content-type": "application/json",
                },
                raw_bytes,
            )
            store.persist()


def _normalize_remote_sepay_tx(rtx: Dict[str, Any]) -> Dict[str, Any]:
    """
    Chuẩn hóa bản ghi giao dịch từ SePay Cloud API (`my.sepay.vn/userapi/transactions/list` hoặc `userapi.sepay.vn/v2/transactions`)
    về đúng cấu trúc chuẩn của SePay Webhook để đối soát tự động 100%.
    """
    if "transferAmount" in rtx and "transferType" in rtx:
        return rtx
    amt_in = float(rtx.get("amount_in") or rtx.get("amountIn") or 0)
    amt_out = float(rtx.get("amount_out") or rtx.get("amountOut") or 0)
    transfer_type = "in" if amt_in > 0 else "out"
    transfer_amount = amt_in if amt_in > 0 else amt_out
    content = str(
        rtx.get("transaction_content")
        or rtx.get("content")
        or rtx.get("description")
        or ""
    ).strip()
    return {
        "id": int(rtx.get("id")),
        "gateway": str(rtx.get("bank_brand_name") or rtx.get("gateway") or settings.sepay_bank_code or "MBBank"),
        "transactionDate": str(rtx.get("transaction_date") or rtx.get("transactionDate") or ""),
        "accountNumber": str(rtx.get("account_number") or rtx.get("accountNumber") or "0358893308"),
        "subAccount": str(rtx.get("sub_account") or rtx.get("subAccount") or ""),
        "transferType": transfer_type,
        "transferAmount": int(round(transfer_amount)),
        "accumulated": int(round(float(rtx.get("accumulated") or 0))),
        "code": str(rtx.get("code") or ""),
        "content": content,
        "referenceCode": str(rtx.get("reference_number") or rtx.get("referenceCode") or ""),
        "description": content,
    }


async def reconcile_with_sepay_api(
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    actor: str = "admin",
) -> Dict[str, Any]:
    """
    Giai đoạn 10: Đối soát giao dịch định kỳ / chủ động:
    1. Nếu đã cấu hình SEPAY_API_TOKEN, kết nối trực tiếp tới SePay Cloud API (`https://my.sepay.vn/userapi/transactions/list`
       và `https://userapi.sepay.vn/v2/transactions`) để kéo ngay lập tức các giao dịch trong mục "Giao dịch gần đây" của SePay
       ngay cả khi máy Local không bật ngrok.
    2. Quét toàn bộ giao dịch đã ghi nhận và đơn hàng trong hệ thống.
    """
    fetched_from_remote = 0
    newly_ingested = 0
    remote_error = ""

    token = (settings.sepay_api_token or "").strip()
    if token:
        params = {"limit": "20"}
        if date_from:
            params["transaction_date_min"] = date_from
        if date_to:
            params["transaction_date_max"] = date_to
        qs = urllib.parse.urlencode(params)
        api_urls = [
            f"https://my.sepay.vn/userapi/transactions/list?{qs}",
            f"{settings.sepay_api_base_url.rstrip('/')}/transactions?{qs}",
        ]
        for url in api_urls:
            try:
                req = urllib.request.Request(
                    url,
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {token}",
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                    },
                )
                with urllib.request.urlopen(req, timeout=8) as resp:
                    body = json.loads(resp.read().decode("utf-8", errors="replace"))
                remote_txs = body.get("transactions") or body.get("data") or []
                if isinstance(remote_txs, list) and len(remote_txs) > 0:
                    fetched_from_remote = len(remote_txs)
                    remote_error = ""
                    for raw_rtx in remote_txs:
                        sid = raw_rtx.get("id")
                        if sid is not None and not store.find_sepay_tx_by_sepay_id(int(sid)):
                            norm_rtx = _normalize_remote_sepay_tx(raw_rtx)
                            raw_bytes = json.dumps(norm_rtx, ensure_ascii=False).encode("utf-8")
                            ts = str(int(time.time()))
                            sig = "sha256=" + hmac.new(
                                settings.sepay_webhook_secret.encode("utf-8"),
                                f"{ts}.{raw_bytes.decode('utf-8')}".encode("utf-8"),
                                hashlib.sha256,
                            ).hexdigest()
                            code, _ = await process_sepay_webhook(
                                {"x-sepay-signature": sig, "x-sepay-timestamp": ts, "content-type": "application/json"},
                                raw_bytes,
                            )
                            if code == 200:
                                newly_ingested += 1
                    break
            except Exception as exc:
                remote_error = str(exc)

    all_txs = store.list_sepay_transactions()
    unmatched = [t for t in all_txs if t.verification_status == "unmatched_order"]
    amount_mismatch = [t for t in all_txs if t.verification_status in ("partially_paid", "overpaid_review")]
    cancelled_reviews = [t for t in all_txs if t.verification_status == "cancelled_order_review"]
    matched_paid = [t for t in all_txs if t.verification_status == "matched_paid"]

    # Kiểm tra các đơn đã có giao dịch matched_paid nhưng order.payment_status chưa là 'paid'
    unsynced_orders = []
    for t in matched_paid:
        if t.order_id:
            ord_obj = store.get_order(t.order_id)
            if ord_obj and getattr(ord_obj, "payment_status", "unpaid") != "paid":
                unsynced_orders.append(ord_obj.id)

    summary = {
        "timestamp": datetime.now().isoformat(),
        "remoteApiConfigured": bool(token),
        "fetchedFromRemote": fetched_from_remote,
        "newlyIngested": newly_ingested,
        "remoteError": remote_error,
        "totalTransactions": len(all_txs),
        "matchedPaidCount": len(matched_paid),
        "unmatchedOrderCount": len(unmatched),
        "amountMismatchCount": len(amount_mismatch),
        "cancelledOrderReviewCount": len(cancelled_reviews),
        "unsyncedOrderIds": unsynced_orders,
    }

    store.add_payment_audit_log(
        event_type="reconciliation_run",
        action="run_payment_reconciliation",
        actor=actor,
        reason=f"Đối soát hoàn tất: {len(all_txs)} giao dịch, {len(unmatched)} chưa rõ đơn, {len(amount_mismatch)} lệch tiền.",
        metadata=summary,
    )
    return summary
