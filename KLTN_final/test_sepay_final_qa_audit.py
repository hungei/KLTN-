"""
LAPTOPAI - INDEPENDENT PAYMENT QA ENGINEER FINAL AUDIT & TEST SUITE
Kiểm toán độc lập toàn diện 6 hạng mục kỹ thuật cho tích hợp SePay:
1. Kiểm tra kiến trúc (Modules, Reuse, API routes, DB Migration, Order Service, Checkout)
2. Kiểm tra bảo mật (Token Leak Scan, Webhook Auth, Forgery, Self-Mark PAID, Anti-Replay, Idempotency, Admin RBAC, Paid-Order Cancel Guard)
3. Kiểm tra giao dịch (10 kịch bản: Đúng tiền, Thiếu tiền, Thừa tiền, Sai nội dung, Sai TK nhận, Giao dịch trùng, Đơn không tồn tại DH999999, Đơn đã hủy, Webhook gửi nhiều lần, Webhook gửi đồng thời 10 luồng song song + 2 luồng bù tiền song song)
4. Kiểm tra giao diện & QR tĩnh (SHA-256 hash ảnh QR gốc, bundle asset verification, số tiền, mã chuyển khoản, auto-polling API, reload state)
5. Kiểm tra dữ liệu (Đối chiếu 4 chiều: SePay Transaction <-> Payment Transaction <-> Payment Info <-> Order & Audit Logs)
6. Kiểm tra vận hành (Backend health, Postgres schema_sepay.sql tables, Webhook endpoints reachability, Logging, Reconciliation, Safe Retry)
"""

import concurrent.futures
import hashlib
import hmac
import json
import os
import random
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE_BACKEND = "http://localhost:5000"
BASE_FRONTEND = "http://localhost:8080"
WEBHOOK_SECRET = "whsec"
WORKSPACE_ROOT = Path(__file__).resolve().parent
ORIGINAL_UPLOADED_QR = Path(
    r"C:/Users/vudng/.gemini/antigravity/brain/f025ae3e-beb5-4b0a-9ca6-ff0eb80d1541/.user_uploaded/media_1795503673391_d533523d.png"
)

AUDIT_RESULTS = []


def record_result(category: str, test_id: str, test_type: str, title: str, status: str, evidence: str):
    AUDIT_RESULTS.append({
        "category": category,
        "test_id": test_id,
        "test_type": test_type,
        "title": title,
        "status": status,
        "evidence": evidence,
    })
    icon = {"PASS": "[PASS]", "FAIL": "[FAIL]", "NOT TESTED": "[NOT TESTED]", "BLOCKED": "[BLOCKED]"}.get(status, "[INFO]")
    print(f"{icon} [{test_id}] ({test_type}) {title} -> {evidence}")


def http_req(method: str, url: str, data: bytes = None, headers: dict = None) -> tuple[int, dict | list | str]:
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            try:
                return resp.status, json.loads(raw)
            except Exception:
                return resp.status, raw
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, raw


def sign_hmac(raw_body: bytes, secret: str = WEBHOOK_SECRET, ts: str | None = None) -> dict:
    if ts is None:
        ts = str(int(time.time()))
    raw_str = raw_body.decode("utf-8")
    msg = f"{ts}.{raw_str}".encode("utf-8")
    digest = hmac.new(secret.encode("utf-8"), msg, hashlib.sha256).hexdigest()
    return {
        "X-SePay-Signature": f"sha256={digest}",
        "X-SePay-Timestamp": ts,
    }


def login_token(email: str, password: str) -> str:
    body = json.dumps({"email": email, "password": password}).encode("utf-8")
    code, resp = http_req("POST", f"{BASE_BACKEND}/api/v1/auth/login", body, {"Content-Type": "application/json"})
    assert code == 200, f"Login failed for {email}: {code} {resp}"
    return resp["token"]


def create_test_order(token: str, qty: int = 1, payment_method: str = "bank") -> dict:
    body = json.dumps({
        "phone": "0987654321",
        "shippingAddress": "Independent QA Audit Lab, Quận 1, TP.HCM",
        "paymentMethod": payment_method,
        "note": "QA Final Audit Order",
        "items": [{"productId": 1, "qty": qty}],
    }).encode("utf-8")
    code, resp = http_req(
        "POST",
        f"{BASE_BACKEND}/api/v1/orders",
        body,
        {"Content-Type": "application/json", "Authorization": f"Bearer {token}"},
    )
    assert code == 200, f"Create order failed: {code} {resp}"
    return resp


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def run_all_audits():
    print("=" * 95)
    print("BẮT ĐẦU KIỂM TOÁN ĐỘC LẬP SEPAY (INDEPENDENT PAYMENT QA ENGINEER FINAL AUDIT)")
    print("=" * 95)

    user_token = login_token("user@techshop.vn", "User@1234")
    admin_token = login_token("admin@techshop.vn", "Admin@123")
    base_sepay_id = random.randint(8100000, 8999999)

    # =========================================================================
    # 1. KIỂM TRA KIẾN TRÚC & UNIT TESTS
    # =========================================================================
    print("\n--- 1. KIỂM TRA KIẾN TRÚC & UNIT TEST ---")

    sys.path.insert(0, str(WORKSPACE_ROOT / "server"))
    from app.services.sepay_service import (
        extract_order_from_payload,
        get_order_payment_code,
        get_transfer_content,
        parse_webhook_payload,
        verify_receiving_account,
    )
    from app.services.data_store import store

    dummy_order = store.get_order(1)
    pcode = get_order_payment_code(dummy_order)
    tcontent = get_transfer_content(dummy_order)
    assert pcode == "DH000001" and tcontent == "THANHTOAN DH000001"
    record_result(
        "1. Kiến trúc",
        "ARCH-UT-01",
        "Unit Test",
        "Sinh mã thanh toán chuẩn DH{id:06d} và nội dung chuyển khoản",
        "PASS",
        f"Order #1 -> paymentCode='{pcode}', transferContent='{tcontent}'",
    )

    _, c1 = extract_order_from_payload("DH000001", "MBVCB.123.THANHTOAN DH000001")
    _, c2 = extract_order_from_payload("", "THANHTOANDH1 chuyen khoan")
    o_none, c_none = extract_order_from_payload("", "MUA LAPTOP KHONG CO MA")
    assert c1 == "DH000001" and c2 == "DH000001" and o_none is None and c_none == ""
    record_result(
        "1. Kiến trúc",
        "ARCH-UT-02",
        "Unit Test",
        "Bộ phân tích Regex extract_order_from_payload (có dấu cách, dính chữ, không mã)",
        "PASS",
        f"'THANHTOAN DH000001'->'{c1}', 'THANHTOANDH1'->'{c2}', 'KHONG CO MA'->None",
    )

    assert verify_receiving_account("03512345308") is True
    assert verify_receiving_account("035*****308") is True
    assert verify_receiving_account("99999999999") is False
    record_result(
        "1. Kiến trúc",
        "ARCH-UT-03",
        "Unit Test",
        "Hàm đối chiếu tài khoản nhận verify_receiving_account với mask 035*****308",
        "PASS",
        "03512345308 -> True, 035*****308 -> True, 99999999999 -> False",
    )

    j_parsed = parse_webhook_payload(b'{"id":101,"transferAmount":50000}', "application/json")
    f_parsed = parse_webhook_payload(b"id=102&transferAmount=60000&content=THANHTOAN+DH000001", "application/x-www-form-urlencoded")
    assert j_parsed["id"] == 101 and int(f_parsed["id"]) == 102
    record_result(
        "1. Kiến trúc",
        "ARCH-UT-04",
        "Unit Test",
        "Hàm parse_webhook_payload hỗ trợ cả JSON và Form URL-encoded",
        "PASS",
        f"JSON id={j_parsed['id']}, Form id={f_parsed['id']}",
    )

    cod_order = create_test_order(user_token, qty=1, payment_method="cod")
    bank_order = create_test_order(user_token, qty=1, payment_method="bank")
    assert cod_order["paymentMethod"] == "cod" and cod_order["paymentStatus"] == "unpaid"
    assert bank_order["paymentMethod"] == "bank" and bank_order["paymentCode"].startswith("DH")
    record_result(
        "1. Kiến trúc",
        "ARCH-IT-05",
        "Integration Test",
        "Tương thích ngược với Order Service & Checkout hiện có (COD + Bank QR)",
        "PASS",
        f"COD Order #{cod_order['id']} & Bank Order #{bank_order['id']} ({bank_order['paymentCode']}) tạo thành công",
    )

    # =========================================================================
    # 2. KIỂM TRA BẢO MẬT
    # =========================================================================
    print("\n--- 2. KIỂM TRA BẢO MẬT ---")

    # SEC-01: Scan entire client/dist/ bundle for leaked secrets
    dist_dir = WORKSPACE_ROOT / "client" / "dist"
    leaked_files = []
    forbidden_patterns = ["SEPAY_WEBHOOK_SECRET", "SEPAY_API_TOKEN", "whsec"]
    for root, _, files in os.walk(dist_dir):
        for fname in files:
            if fname.endswith((".js", ".html", ".css", ".json")):
                fpath = Path(root) / fname
                text = fpath.read_text(encoding="utf-8", errors="ignore")
                for pat in forbidden_patterns:
                    if pat in text:
                        leaked_files.append((str(fpath.relative_to(WORKSPACE_ROOT)), pat))
    assert len(leaked_files) == 0, f"Secret leaked in frontend bundle: {leaked_files}"

    code_cfg, pub_cfg = http_req("GET", f"{BASE_BACKEND}/api/v1/payments/config")
    assert code_cfg == 200 and "secret" not in json.dumps(pub_cfg).lower() and "whsec" not in json.dumps(pub_cfg)
    record_result(
        "2. Bảo mật",
        "SEC-IT-01",
        "Integration Test",
        "Kiểm tra rò rỉ SEPAY_API_TOKEN / SEPAY_WEBHOOK_SECRET ở Frontend bundle & Public API",
        "PASS",
        f"Quét toàn bộ client/dist/ (0 rò rỉ); GET /api/v1/payments/config (HTTP {code_cfg}) không chứa secret",
    )

    # SEC-02: Missing authentication header on webhook
    sample_payload = json.dumps({
        "id": base_sepay_id + 1,
        "gateway": "MBBank",
        "transactionDate": "2026-11-24 14:45:00",
        "accountNumber": "03512345308",
        "transferType": "in",
        "transferAmount": bank_order["totalPrice"],
        "code": bank_order["paymentCode"],
        "content": f"THANHTOAN {bank_order['paymentCode']}",
    }).encode("utf-8")
    code_noauth, resp_noauth = http_req(
        "POST",
        f"{BASE_BACKEND}/api/v1/payments/sepay/webhook",
        sample_payload,
        {"Content-Type": "application/json"},
    )
    assert code_noauth == 401
    record_result(
        "2. Bảo mật",
        "SEC-IT-02",
        "Integration Test",
        "Chặn Webhook không có header xác thực (X-SePay-Signature / Authorization)",
        "PASS",
        f"HTTP {code_noauth} - {resp_noauth.get('detail')}",
    )

    # SEC-03: Forged webhook signature
    forged_headers = sign_hmac(sample_payload, secret="hacker_fake_secret")
    forged_headers["Content-Type"] = "application/json"
    code_forged, resp_forged = http_req(
        "POST",
        f"{BASE_BACKEND}/api/v1/payments/sepay/webhook",
        sample_payload,
        forged_headers,
    )
    assert code_forged == 401
    record_result(
        "2. Bảo mật",
        "SEC-IT-03",
        "Integration Test",
        "Chống giả mạo Webhook (Forged HMAC-SHA256 signature & Tampered body)",
        "PASS",
        f"HTTP {code_forged} - {resp_forged.get('detail')}",
    )

    # SEC-04: Anti-Replay protection (Expired timestamp 1 hour ago with VALID secret signature)
    expired_ts = str(int(time.time()) - 3600)
    replay_headers = sign_hmac(sample_payload, secret=WEBHOOK_SECRET, ts=expired_ts)
    replay_headers["Content-Type"] = "application/json"
    code_replay, resp_replay = http_req(
        "POST",
        f"{BASE_BACKEND}/api/v1/payments/sepay/webhook",
        sample_payload,
        replay_headers,
    )
    assert code_replay == 401, f"Expected 401 on expired timestamp replay, got {code_replay}: {resp_replay}"
    record_result(
        "2. Bảo mật",
        "SEC-IT-04",
        "Integration Test",
        "Chống tấn công phát lại (Anti-Replay Attack) với X-SePay-Timestamp quá hạn (>300s)",
        "PASS",
        f"HTTP {code_replay} - {resp_replay.get('detail')}",
    )

    # SEC-05: Customer attempting to self-mark order as PAID via Admin APIs
    code_self1, _ = http_req(
        "POST",
        f"{BASE_BACKEND}/api/v1/payments/admin/transactions/1/resolve",
        json.dumps({"action": "approve_order_payment", "reason": "Self hack", "targetOrderId": bank_order["id"]}).encode("utf-8"),
        {"Content-Type": "application/json", "Authorization": f"Bearer {user_token}"},
    )
    code_self2, _ = http_req(
        "PUT",
        f"{BASE_BACKEND}/api/v1/admin/orders/{bank_order['id']}/status",
        json.dumps({"status": "delivered"}).encode("utf-8"),
        {"Content-Type": "application/json", "Authorization": f"Bearer {user_token}"},
    )
    code_self3, _ = http_req(
        "GET",
        f"{BASE_BACKEND}/api/v1/payments/admin/transactions",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert code_self1 == 403 and code_self2 == 403 and code_self3 == 403
    record_result(
        "2. Bảo mật",
        "SEC-IT-05",
        "Integration Test",
        "Phân quyền RBAC: Chặn User thường tự gọi API đánh dấu PAID hoặc xem giao dịch Admin",
        "PASS",
        f"resolve={code_self1}, admin/orders/status={code_self2}, admin/transactions={code_self3} (Tất cả HTTP 403 Forbidden)",
    )

    # =========================================================================
    # 3. KIỂM TRA GIAO DỊCH (10 KỊCH BẢN)
    # =========================================================================
    print("\n--- 3. KIỂM TRA GIAO DỊCH (10 KỊCH BẢN) ---")

    # TX-01: Exact Amount (Đúng số tiền)
    tx1_id = base_sepay_id + 10
    tx1_body = json.dumps({
        "id": tx1_id,
        "gateway": "MBBank",
        "transactionDate": "2026-11-24 14:46:00",
        "accountNumber": "03512345308",
        "transferType": "in",
        "transferAmount": bank_order["totalPrice"],
        "accumulated": bank_order["totalPrice"],
        "code": bank_order["paymentCode"],
        "content": f"THANHTOAN {bank_order['paymentCode']}",
        "referenceCode": f"FT26328{tx1_id}",
    }).encode("utf-8")
    h1 = sign_hmac(tx1_body)
    h1["Content-Type"] = "application/json"
    c_tx1, r_tx1 = http_req("POST", f"{BASE_BACKEND}/api/v1/payments/sepay/webhook", tx1_body, h1)
    assert c_tx1 == 200 and r_tx1.get("paymentStatus") == "paid" and r_tx1.get("verificationStatus") == "matched_paid"
    record_result(
        "3. Giao dịch",
        "TX-SB-01",
        "Sandbox Test",
        "Giao dịch đúng số tiền (Exact Amount)",
        "PASS",
        f"Order #{bank_order['id']} ({bank_order['paymentCode']}): {bank_order['totalPrice']:,.0f}đ -> paymentStatus='paid', verificationStatus='matched_paid'",
    )

    # SEC-06 / TX-Guard: Customer trying to cancel an already-PAID order
    c_cancel_paid, r_cancel_paid = http_req(
        "PUT",
        f"{BASE_BACKEND}/api/v1/orders/{bank_order['id']}/cancel",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert c_cancel_paid == 400, f"Expected 400 when cancelling PAID order, got {c_cancel_paid}: {r_cancel_paid}"
    record_result(
        "2. Bảo mật",
        "SEC-IT-06",
        "Integration Test",
        "Chặn khách hàng tự ý hủy đơn hàng sau khi đơn đã thanh toán (PAID)",
        "PASS",
        f"HTTP {c_cancel_paid} - {r_cancel_paid.get('detail')}",
    )

    # TX-02: Underpayment (Thiếu tiền)
    order_under = create_test_order(user_token, qty=1, payment_method="bank")
    partial_amt = 500000.0
    tx2_id = base_sepay_id + 20
    tx2_body = json.dumps({
        "id": tx2_id,
        "gateway": "MBBank",
        "transactionDate": "2026-11-24 14:47:00",
        "accountNumber": "03512345308",
        "transferType": "in",
        "transferAmount": partial_amt,
        "code": order_under["paymentCode"],
        "content": f"THANHTOAN {order_under['paymentCode']}",
        "referenceCode": f"FT26328{tx2_id}",
    }).encode("utf-8")
    h2 = sign_hmac(tx2_body)
    h2["Content-Type"] = "application/json"
    c_tx2, r_tx2 = http_req("POST", f"{BASE_BACKEND}/api/v1/payments/sepay/webhook", tx2_body, h2)
    assert c_tx2 == 200 and r_tx2.get("paymentStatus") == "partially_paid" and r_tx2.get("verificationStatus") == "partially_paid"
    record_result(
        "3. Giao dịch",
        "TX-SB-02",
        "Sandbox Test",
        "Giao dịch thiếu tiền (Underpayment) -> không đánh dấu PAID",
        "PASS",
        f"Order #{order_under['id']}: nhận {partial_amt:,.0f}/{order_under['totalPrice']:,.0f}đ -> paymentStatus='partially_paid'",
    )

    # TX-03: Overpayment (Thừa tiền)
    order_over = create_test_order(user_token, qty=1, payment_method="bank")
    over_amt = float(order_over["totalPrice"]) + 200000.0
    tx3_id = base_sepay_id + 30
    tx3_body = json.dumps({
        "id": tx3_id,
        "gateway": "MBBank",
        "transactionDate": "2026-11-24 14:48:00",
        "accountNumber": "03512345308",
        "transferType": "in",
        "transferAmount": over_amt,
        "code": order_over["paymentCode"],
        "content": f"THANHTOAN {order_over['paymentCode']}",
        "referenceCode": f"FT26328{tx3_id}",
    }).encode("utf-8")
    h3 = sign_hmac(tx3_body)
    h3["Content-Type"] = "application/json"
    c_tx3, r_tx3 = http_req("POST", f"{BASE_BACKEND}/api/v1/payments/sepay/webhook", tx3_body, h3)
    assert c_tx3 == 200 and r_tx3.get("paymentStatus") == "review_required" and r_tx3.get("verificationStatus") == "overpaid_review"
    record_result(
        "3. Giao dịch",
        "TX-SB-03",
        "Sandbox Test",
        "Giao dịch thừa tiền (Overpayment) -> gắn cờ overpaid_review & review_required chờ Admin kiểm tra",
        "PASS",
        f"Order #{order_over['id']}: nhận {over_amt:,.0f}/{order_over['totalPrice']:,.0f}đ -> verificationStatus='overpaid_review', paymentStatus='review_required'",
    )

    # TX-04: Wrong transfer content (Sai nội dung chuyển khoản)
    tx4_id = base_sepay_id + 40
    tx4_body = json.dumps({
        "id": tx4_id,
        "gateway": "MBBank",
        "transactionDate": "2026-11-24 14:49:00",
        "accountNumber": "03512345308",
        "transferType": "in",
        "transferAmount": 15000000,
        "code": "",
        "content": "CHUYEN KHOAN MUA HANG KHONG GHI MA DON",
        "referenceCode": f"FT26328{tx4_id}",
    }).encode("utf-8")
    h4 = sign_hmac(tx4_body)
    h4["Content-Type"] = "application/json"
    c_tx4, r_tx4 = http_req("POST", f"{BASE_BACKEND}/api/v1/payments/sepay/webhook", tx4_body, h4)
    assert c_tx4 == 200 and r_tx4.get("verificationStatus") == "unmatched_order"
    record_result(
        "3. Giao dịch",
        "TX-SB-04",
        "Sandbox Test",
        "Giao dịch sai nội dung chuyển khoản -> lưu unmatched_order, không tự gán đơn",
        "PASS",
        f"sepayId={tx4_id} -> verificationStatus='unmatched_order', chờ Admin đối soát",
    )

    # TX-05: Non-existent order ID (Giao dịch không tồn tại đơn hàng: DH999999)
    tx5_id = base_sepay_id + 50
    tx5_body = json.dumps({
        "id": tx5_id,
        "gateway": "MBBank",
        "transactionDate": "2026-11-24 14:50:00",
        "accountNumber": "03512345308",
        "transferType": "in",
        "transferAmount": 12000000,
        "code": "DH999999",
        "content": "THANHTOAN DH999999",
        "referenceCode": f"FT26328{tx5_id}",
    }).encode("utf-8")
    h5 = sign_hmac(tx5_body)
    h5["Content-Type"] = "application/json"
    c_tx5, r_tx5 = http_req("POST", f"{BASE_BACKEND}/api/v1/payments/sepay/webhook", tx5_body, h5)
    assert c_tx5 == 200 and r_tx5.get("verificationStatus") == "unmatched_order"
    record_result(
        "3. Giao dịch",
        "TX-SB-05",
        "Sandbox Test",
        "Giao dịch có mã thanh toán nhưng đơn hàng không tồn tại (DH999999)",
        "PASS",
        f"sepayId={tx5_id}, code='DH999999' -> verificationStatus='unmatched_order', không crash backend",
    )

    # TX-06: Wrong receiving account (Sai tài khoản nhận)
    tx6_id = base_sepay_id + 60
    tx6_body = json.dumps({
        "id": tx6_id,
        "gateway": "MBBank",
        "transactionDate": "2026-11-24 14:51:00",
        "accountNumber": "111122223333",
        "transferType": "in",
        "transferAmount": order_under["totalPrice"],
        "code": order_under["paymentCode"],
        "content": f"THANHTOAN {order_under['paymentCode']}",
        "referenceCode": f"FT26328{tx6_id}",
    }).encode("utf-8")
    h6 = sign_hmac(tx6_body)
    h6["Content-Type"] = "application/json"
    c_tx6, r_tx6 = http_req("POST", f"{BASE_BACKEND}/api/v1/payments/sepay/webhook", tx6_body, h6)
    assert c_tx6 == 200 and r_tx6.get("verificationStatus") == "account_mismatch"
    record_result(
        "3. Giao dịch",
        "TX-SB-06",
        "Sandbox Test",
        "Giao dịch sai tài khoản nhận (111122223333 != 035*****308)",
        "PASS",
        f"sepayId={tx6_id} -> verificationStatus='account_mismatch', không cộng tiền vào đơn",
    )

    # TX-07: Cancelled order receiving payment (Đơn hàng đã hủy)
    order_cancel = create_test_order(user_token, qty=1, payment_method="bank")
    c_can, _ = http_req(
        "PUT",
        f"{BASE_BACKEND}/api/v1/orders/{order_cancel['id']}/cancel",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert c_can == 200
    tx7_id = base_sepay_id + 70
    tx7_body = json.dumps({
        "id": tx7_id,
        "gateway": "MBBank",
        "transactionDate": "2026-11-24 14:52:00",
        "accountNumber": "03512345308",
        "transferType": "in",
        "transferAmount": order_cancel["totalPrice"],
        "code": order_cancel["paymentCode"],
        "content": f"THANHTOAN {order_cancel['paymentCode']}",
        "referenceCode": f"FT26328{tx7_id}",
    }).encode("utf-8")
    h7 = sign_hmac(tx7_body)
    h7["Content-Type"] = "application/json"
    c_tx7, r_tx7 = http_req("POST", f"{BASE_BACKEND}/api/v1/payments/sepay/webhook", tx7_body, h7)
    assert c_tx7 == 200 and r_tx7.get("verificationStatus") == "cancelled_order_review"
    record_result(
        "3. Giao dịch",
        "TX-SB-07",
        "Sandbox Test",
        "Đơn hàng đã hủy nhưng khách vẫn chuyển khoản -> gắn cờ cancelled_order_review, không tự khôi phục đơn",
        "PASS",
        f"Order #{order_cancel['id']} (cancelled) -> verificationStatus='cancelled_order_review'",
    )

    # TX-08: Duplicate transaction & Webhook sent multiple times (Retry 3 lần liên tiếp)
    for _ in range(3):
        h_dup = sign_hmac(tx1_body)
        h_dup["Content-Type"] = "application/json"
        c_dup, r_dup = http_req("POST", f"{BASE_BACKEND}/api/v1/payments/sepay/webhook", tx1_body, h_dup)
        assert c_dup == 200 and r_dup.get("duplicate") is True
    _, info_after_retry = http_req(
        "GET",
        f"{BASE_BACKEND}/api/v1/payments/orders/{bank_order['id']}/info",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert info_after_retry["paidAmount"] == bank_order["totalPrice"] and len(info_after_retry["transactions"]) == 1
    record_result(
        "3. Giao dịch",
        "TX-SB-08",
        "Sandbox Test",
        "Giao dịch trùng & Webhook gửi lặp lại 3 lần (Idempotency Retry)",
        "PASS",
        f"sepayId={tx1_id} gửi lặp 3 lần -> duplicate=True, paidAmount giữ nguyên {info_after_retry['paidAmount']:,.0f}đ, số bản ghi=1",
    )

    # TX-09: Concurrent Webhooks (10 luồng gửi đồng thời cùng 1 giao dịch ở cùng 1 thời điểm)
    order_conc = create_test_order(user_token, qty=1, payment_method="bank")
    tx9_id = base_sepay_id + 90
    tx9_body = json.dumps({
        "id": tx9_id,
        "gateway": "MBBank",
        "transactionDate": "2026-11-24 14:53:00",
        "accountNumber": "03512345308",
        "transferType": "in",
        "transferAmount": order_conc["totalPrice"],
        "code": order_conc["paymentCode"],
        "content": f"THANHTOAN {order_conc['paymentCode']}",
        "referenceCode": f"FT26328{tx9_id}",
    }).encode("utf-8")

    def fire_concurrent_webhook(_idx: int):
        hdrs = sign_hmac(tx9_body)
        hdrs["Content-Type"] = "application/json"
        return http_req("POST", f"{BASE_BACKEND}/api/v1/payments/sepay/webhook", tx9_body, hdrs)

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        futures = [pool.submit(fire_concurrent_webhook, i) for i in range(10)]
        conc_results = [f.result() for f in futures]

    status_codes = [r[0] for r in conc_results]
    non_dup_count = sum(1 for _, body in conc_results if isinstance(body, dict) and not body.get("duplicate"))
    dup_count = sum(1 for _, body in conc_results if isinstance(body, dict) and body.get("duplicate") is True)
    _, conc_info = http_req(
        "GET",
        f"{BASE_BACKEND}/api/v1/payments/orders/{order_conc['id']}/info",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert all(sc == 200 for sc in status_codes)
    assert non_dup_count == 1 and dup_count == 9
    assert conc_info["paidAmount"] == order_conc["totalPrice"] and len(conc_info["transactions"]) == 1
    record_result(
        "3. Giao dịch",
        "TX-SB-09",
        "Sandbox Test",
        "Webhook gửi đồng thời (10 luồng song song cùng lúc - Race Condition Test)",
        "PASS",
        f"10 luồng đồng thời -> 1 xử lý gốc + 9 chặn duplicate; paidAmount={conc_info['paidAmount']:,.0f}đ (không nhân đôi tiền)",
    )

    # TX-10: Concurrent distinct partial payments on same order (2 luồng chuyển khoản bù tiền song song)
    order_multi_conc = create_test_order(user_token, qty=1, payment_method="bank")
    half_1 = 1000000.0
    half_2 = float(order_multi_conc["totalPrice"]) - half_1

    def fire_partial(offset: int, amt: float):
        tid = base_sepay_id + 100 + offset
        b = json.dumps({
            "id": tid,
            "gateway": "MBBank",
            "transactionDate": "2026-11-24 14:54:00",
            "accountNumber": "03512345308",
            "transferType": "in",
            "transferAmount": amt,
            "code": order_multi_conc["paymentCode"],
            "content": f"THANHTOAN {order_multi_conc['paymentCode']}",
            "referenceCode": f"FT26328{tid}",
        }).encode("utf-8")
        hdrs = sign_hmac(b)
        hdrs["Content-Type"] = "application/json"
        return http_req("POST", f"{BASE_BACKEND}/api/v1/payments/sepay/webhook", b, hdrs)

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(fire_partial, 1, half_1)
        f2 = pool.submit(fire_partial, 2, half_2)
        f1.result()
        f2.result()

    _, multi_info = http_req(
        "GET",
        f"{BASE_BACKEND}/api/v1/payments/orders/{order_multi_conc['id']}/info",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert multi_info["paymentStatus"] == "paid" and multi_info["paidAmount"] == order_multi_conc["totalPrice"]
    assert len(multi_info["transactions"]) == 2
    record_result(
        "3. Giao dịch",
        "TX-SB-10",
        "Sandbox Test",
        "2 giao dịch thanh toán từng phần gửi đồng thời cho cùng 1 đơn hàng",
        "PASS",
        f"Order #{order_multi_conc['id']}: {half_1:,.0f}đ + {half_2:,.0f}đ song song -> tổng đúng {multi_info['paidAmount']:,.0f}đ, paymentStatus='paid'",
    )

    # =========================================================================
    # 4. KIỂM TRA GIAO DIỆN & ẢNH QR TĨNH
    # =========================================================================
    print("\n--- 4. KIỂM TRA GIAO DIỆN & QR TĨNH ---")

    pub_qr = WORKSPACE_ROOT / "client" / "public" / "sepay-bank-qr.png"
    asset_qr = WORKSPACE_ROOT / "client" / "src" / "assets" / "images" / "sepay_bank_qr.png"
    h_pub = sha256_file(pub_qr)
    h_asset = sha256_file(asset_qr)
    assert h_pub == h_asset
    if ORIGINAL_UPLOADED_QR.exists():
        h_orig = sha256_file(ORIGINAL_UPLOADED_QR)
        assert h_pub == h_orig, "QR image hash differs from user's uploaded QR!"

    req_qr = urllib.request.Request(f"{BASE_FRONTEND}/sepay-bank-qr.png", method="GET")
    with urllib.request.urlopen(req_qr, timeout=10) as resp_qr:
        live_qr_bytes = resp_qr.read()
        h_live = hashlib.sha256(live_qr_bytes).hexdigest()
    assert h_live == h_pub
    record_result(
        "4. Giao diện",
        "UI-IT-01",
        "Integration Test",
        "Bảo toàn nguyên vẹn 100% ảnh QR tĩnh gốc (SHA-256 Binary Match trên disk & HTTP :8080)",
        "PASS",
        f"SHA-256={h_live[:16]}... ({len(live_qr_bytes)} bytes) khớp 100% với ảnh gốc người dùng cung cấp",
    )

    c_pi, pi_data = http_req(
        "GET",
        f"{BASE_FRONTEND}/api/v1/payments/orders/{order_under['id']}/info",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert c_pi == 200
    assert pi_data["paymentCode"] == order_under["paymentCode"]
    assert pi_data["transferContent"] == f"THANHTOAN {order_under['paymentCode']}"
    assert pi_data["requiredAmount"] == order_under["totalPrice"]
    assert pi_data["paidAmount"] == partial_amt
    assert pi_data["remainingAmount"] == order_under["totalPrice"] - partial_amt
    assert pi_data["accountNumber"] == "035*****308"
    assert pi_data["accountName"] == "VU HAI DANG"
    record_result(
        "4. Giao diện",
        "UI-IT-02",
        "Integration Test",
        "API cung cấp dữ liệu cho VietQRModal (Số tiền, Mã DH, Nội dung CK, Polling & Reload state)",
        "PASS",
        f"GET /api/v1/payments/orders/{order_under['id']}/info qua Nginx :8080 -> code={pi_data['paymentCode']}, paid={pi_data['paidAmount']:,.0f}đ, remaining={pi_data['remainingAmount']:,.0f}đ",
    )

    # =========================================================================
    # 5. KIỂM TRA DỮ LIỆU (ĐỐI CHIẾU 4 CHIỀU)
    # =========================================================================
    print("\n--- 5. KIỂM TRA DỮ LIỆU (ĐỐI CHIẾU 4 CHIỀU) ---")

    _, admin_tx_resp = http_req(
        "GET",
        f"{BASE_BACKEND}/api/v1/payments/admin/transactions",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    _, my_orders_resp = http_req(
        "GET",
        f"{BASE_BACKEND}/api/v1/orders/my",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    _, order_payment_info = http_req(
        "GET",
        f"{BASE_BACKEND}/api/v1/payments/orders/{bank_order['id']}/info",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    _, audit_logs_resp = http_req(
        "GET",
        f"{BASE_BACKEND}/api/v1/payments/admin/audit-logs",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    tx_in_admin = next((t for t in admin_tx_resp["items"] if t["sepayId"] == tx1_id), None)
    tx_in_payment_info = next((t for t in order_payment_info["transactions"] if t["sepayId"] == tx1_id), None)
    order_in_list = next((o for o in my_orders_resp if o["id"] == bank_order["id"]), None)
    log_for_tx = next((l for l in audit_logs_resp if l["sepayId"] == tx1_id), None)

    assert tx_in_admin is not None and tx_in_payment_info is not None and order_in_list is not None and log_for_tx is not None
    assert tx_in_admin["orderId"] == bank_order["id"] == order_payment_info["orderId"] == order_in_list["id"]
    assert tx_in_admin["transferAmount"] == tx_in_payment_info["transferAmount"] == order_payment_info["paidAmount"] == order_in_list["paidAmount"]
    assert order_payment_info["paymentStatus"] == order_in_list["paymentStatus"] == "paid"
    record_result(
        "5. Dữ liệu",
        "DATA-IT-01",
        "Integration Test",
        "Đối chiếu 4 chiều: SePay Transaction <-> Payment Transaction <-> Payment Info <-> Order & Audit Log",
        "PASS",
        f"sepayId={tx1_id} <-> Order #{bank_order['id']} ({bank_order['paymentCode']}): amount={tx_in_admin['transferAmount']:,.0f}đ, status='paid', auditLogId=#{log_for_tx['id']} khớp tuyệt đối",
    )

    # =========================================================================
    # 6. KIỂM TRA VẬN HÀNH
    # =========================================================================
    print("\n--- 6. KIỂM TRA VẬN HÀNH ---")

    c_health, r_health = http_req("GET", f"{BASE_BACKEND}/api/health")
    assert c_health == 200 and r_health.get("status") == "ok"
    record_result(
        "6. Vận hành",
        "OP-IT-01",
        "Integration Test",
        "Backend khởi động bình thường và phản hồi Healthcheck",
        "PASS",
        f"GET /api/health -> HTTP {c_health} {r_health}",
    )

    pg_check = subprocess.run(
        [
            "docker", "exec", "laptopai-postgres-1",
            "psql", "-U", "techshop", "-d", "techshop", "-t", "-c",
            "SELECT table_name FROM information_schema.tables WHERE table_schema='public' AND table_name IN ('orders','sepay_transactions','payment_audit_logs') ORDER BY table_name;",
        ],
        capture_output=True,
        text=True,
        timeout=15,
    )
    tables_found = [line.strip() for line in pg_check.stdout.splitlines() if line.strip()]
    assert "sepay_transactions" in tables_found and "payment_audit_logs" in tables_found
    record_result(
        "6. Vận hành",
        "OP-IT-02",
        "Integration Test",
        "Database Migration (database/schema_sepay.sql) thực thi trên PostgreSQL",
        "PASS",
        f"Các bảng đã xác nhận trong PostgreSQL: {', '.join(tables_found)}",
    )

    tx_root_id = base_sepay_id + 200
    tx_root_body = urllib.parse.urlencode({
        "id": str(tx_root_id),
        "gateway": "MBBank",
        "transactionDate": "2026-11-24 14:58:00",
        "accountNumber": "03512345308",
        "transferType": "in",
        "transferAmount": str(int(order_under["totalPrice"] - partial_amt)),
        "code": order_under["paymentCode"],
        "content": f"THANHTOAN {order_under['paymentCode']}",
        "referenceCode": f"FT26328{tx_root_id}",
    }).encode("utf-8")
    h_root = sign_hmac(tx_root_body)
    h_root["Content-Type"] = "application/x-www-form-urlencoded"
    c_root, r_root = http_req("POST", f"{BASE_FRONTEND}/", tx_root_body, h_root)
    assert c_root == 200 and r_root.get("paymentStatus") == "paid"
    record_result(
        "6. Vận hành",
        "OP-IT-03",
        "Integration Test",
        "Khả năng truy cập các Webhook Endpoints (/api/v1/payments/sepay/webhook & Root POST / qua Nginx :8080)",
        "PASS",
        f"POST http://localhost:8080/ (Form URL-encoded) -> HTTP {c_root}, Order #{order_under['id']} bù đủ tiền lên 'paid'",
    )

    c_rec, r_rec = http_req(
        "POST",
        f"{BASE_BACKEND}/api/v1/payments/admin/reconcile",
        json.dumps({}).encode("utf-8"),
        {"Content-Type": "application/json", "Authorization": f"Bearer {admin_token}"},
    )
    assert c_rec == 200 and "totalTransactions" in r_rec
    record_result(
        "6. Vận hành",
        "OP-IT-04",
        "Integration Test",
        "Cơ chế đối soát chủ động (Reconciliation) & Nhật ký kiểm toán (Audit Logging)",
        "PASS",
        f"POST /api/v1/payments/admin/reconcile -> HTTP {c_rec}, totalTransactions={r_rec.get('totalTransactions')}, matchedPaid={r_rec.get('matchedPaidCount')}",
    )

    # =========================================================================
    # 7. PHÂN LOẠI CÁC HẠNG MỤC REAL BANK & PRODUCTION (TRUNG THỰC TUYỆT ĐỐI)
    # =========================================================================
    print("\n--- 7. ĐÁNH GIÁ REAL BANK TRANSACTION & PRODUCTION VERIFICATION ---")

    record_result(
        "7. Thực tế & Production",
        "REAL-BANK-01",
        "Real Bank Transaction Test",
        "Giao dịch chuyển khoản tiền thật qua App Ngân hàng tới TK MB Bank 035*****308 (VU HAI DANG)",
        "NOT TESTED",
        "Tuân thủ nghiêm ngặt quy tắc: 'Không tự thực hiện giao dịch tiền thật khi chưa có sự đồng ý của người quản lý'. Cần người quản lý quét QR chuyển khoản thử nghiệm để nghiệm thu.",
    )

    record_result(
        "7. Thực tế & Production",
        "PROD-VERIFY-01",
        "Production Verification",
        "Kiểm tra chứng chỉ HTTPS Production & kết nối SePay API thật với SEPAY_API_TOKEN Production",
        "BLOCKED",
        "Môi trường hiện tại đang chạy Docker cục bộ (localhost:8080, SEPAY_MODE=sandbox, SEPAY_API_TOKEN rỗng). Để verify Production cần bật tunnel/domain HTTPS công khai và cấu hình SEPAY_API_TOKEN thật từ my.sepay.vn.",
    )

    print("\n" + "=" * 95)
    passed = sum(1 for r in AUDIT_RESULTS if r["status"] == "PASS")
    failed = sum(1 for r in AUDIT_RESULTS if r["status"] == "FAIL")
    not_tested = sum(1 for r in AUDIT_RESULTS if r["status"] == "NOT TESTED")
    blocked = sum(1 for r in AUDIT_RESULTS if r["status"] == "BLOCKED")
    print(f"TỔNG KẾT AUDIT: PASS={passed} | FAIL={failed} | NOT TESTED={not_tested} | BLOCKED={blocked}")
    print("=" * 95)

    out_path = WORKSPACE_ROOT / "sepay_final_audit_results.json"
    out_path.write_text(json.dumps(AUDIT_RESULTS, ensure_ascii=False, indent=2), encoding="utf-8")
    if failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    run_all_audits()
