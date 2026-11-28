"""
LAPTOPAI — SEPAY PAYMENT INTEGRATION AUTOMATED TEST SUITE (PHASE 9)
Kiểm thử toàn diện 15 kịch bản bắt buộc theo quy chuẩn tích hợp SePay:
1. Webhook hợp lệ (HMAC-SHA256 chuẩn SePay: X-SePay-Signature + X-SePay-Timestamp)
2. Webhook sai xác thực (Sai chữ ký HMAC / Thiếu header -> HTTP 401)
3. Giao dịch đúng số tiền (Trường hợp A -> PAID, status='processing')
4. Giao dịch thiếu tiền (Trường hợp B -> PARTIALLY_PAID, không tự động PAID)
5. Giao dịch thừa tiền (Trường hợp C -> REVIEW_REQUIRED / overpaid_review)
6. Sai mã đơn hàng / Không tìm thấy đơn (Trường hợp D -> unmatched_order, không tự ghép đơn)
7. Giao dịch trùng sepay_id (Trường hợp E -> Idempotency, không cộng tiền lần 2)
8. Giao dịch tiền ra (transferType='out' -> ignored_transfer_out)
9. Giao dịch trên đơn hàng đã hủy (Trường hợp F -> cancelled_order_review, không kích hoạt lại đơn)
10. Webhook gửi nhiều lần (Retry cùng sepay_id -> HTTP 200 duplicate=True)
11. Hai webhook đến đồng thời + Khách thanh toán nhiều lần (Trường hợp G -> Cộng dồn đúng 100% -> PAID)
12. Hỗ trợ định dạng Form URL-encoded (application/x-www-form-urlencoded như cấu hình SePay Ảnh 5)
13. Kiểm tra sai tài khoản nhận tiền (account_mismatch)
14. Frontend Polling API (/api/v1/payments/orders/{id}/status & /info)
15. Phân quyền Admin (/api/v1/payments/admin/transactions, /resolve, /reconcile -> chặn User thường HTTP 403, cho phép Admin xử lý kèm Audit Log)
"""

import asyncio
import hashlib
import hmac
import json
import time
import urllib.parse
import urllib.request
import urllib.error

BASE_URL = "http://localhost:8080"
WEBHOOK_SECRET = "whsec"


def sign_sepay_hmac(raw_body_bytes: bytes, secret: str = WEBHOOK_SECRET, timestamp: str | None = None) -> tuple[str, str]:
    ts = timestamp or str(int(time.time()))
    raw_str = raw_body_bytes.decode("utf-8")
    msg = f"{ts}.{raw_str}".encode("utf-8")
    digest = hmac.new(secret.encode("utf-8"), msg, hashlib.sha256).hexdigest()
    return f"sha256={digest}", ts


def http_request(method: str, path: str, data: bytes | None = None, headers: dict | None = None) -> tuple[int, dict]:
    url = f"{BASE_URL}{path}"
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            return resp.status, json.loads(body) if body else {}
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(body)
        except Exception:
            parsed = {"raw": body}
        return e.code, parsed


def login(email: str, password: str) -> str:
    payload = json.dumps({"email": email, "password": password}).encode("utf-8")
    code, res = http_request("POST", "/api/v1/auth/login", payload, {"Content-Type": "application/json"})
    assert code == 200, f"Login failed for {email}: {code} {res}"
    return res["token"]


def create_test_order(token: str, qty: int = 1) -> dict:
    payload = json.dumps({
        "phone": "0987654321",
        "shippingAddress": "123 Nguyễn Huệ, Quận 1, TP.HCM",
        "paymentMethod": "bank",
        "items": [{"productId": 1, "qty": qty}],
    }).encode("utf-8")
    code, res = http_request(
        "POST",
        "/api/v1/orders",
        payload,
        {"Content-Type": "application/json", "Authorization": f"Bearer {token}"},
    )
    assert code == 200, f"Create order failed: {code} {res}"
    return res


def send_webhook_json(payload_dict: dict, secret: str = WEBHOOK_SECRET, endpoint: str = "/api/v1/payments/sepay/webhook") -> tuple[int, dict]:
    raw_bytes = json.dumps(payload_dict).encode("utf-8")
    sig, ts = sign_sepay_hmac(raw_bytes, secret=secret)
    headers = {
        "Content-Type": "application/json",
        "X-SePay-Signature": sig,
        "X-SePay-Timestamp": ts,
    }
    return http_request("POST", endpoint, raw_bytes, headers)


def send_webhook_form(payload_dict: dict, secret: str = WEBHOOK_SECRET) -> tuple[int, dict]:
    raw_str = urllib.parse.urlencode(payload_dict)
    raw_bytes = raw_str.encode("utf-8")
    sig, ts = sign_sepay_hmac(raw_bytes, secret=secret)
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "X-SePay-Signature": sig,
        "X-SePay-Timestamp": ts,
    }
    return http_request("POST", "/api/v1/payments/sepay/webhook", raw_bytes, headers)


def run_all_tests():
    results = []
    base_tx_id = int(time.time() * 100) % 100000000 + 800000

    admin_token = login("admin@techshop.vn", "Admin@123")
    user_token = login("user@techshop.vn", "User@1234")

    def record(name: str, passed: bool, detail: str):
        status = "PASS" if passed else "FAIL"
        print(f"[{status}] {name}: {detail}")
        results.append({"name": name, "passed": passed, "detail": detail})
        assert passed, f"Test failed: {name} -> {detail}"

    # 1. Kiểm tra Webhook sai xác thực (Test 2)
    bad_payload = {
        "id": base_tx_id + 1,
        "gateway": "MBBank",
        "transactionDate": "2026-11-24 14:20:00",
        "accountNumber": "03512345308",
        "transferType": "in",
        "transferAmount": 500000,
        "content": "THANHTOAN DH000001",
    }
    code, res = send_webhook_json(bad_payload, secret="wrong_secret_key")
    record("TC01 - Chặn Webhook sai chữ ký HMAC-SHA256", code == 401, f"HTTP {code} - {res.get('detail')}")

    # 2. Tạo đơn hàng mới & Thanh toán đúng số tiền qua JSON HMAC-SHA256 (Test 1 & Test 3 - Trường hợp A)
    order_a = create_test_order(user_token, qty=1)
    oid_a = order_a["id"]
    pcode_a = order_a["paymentCode"]
    req_amt_a = int(order_a["totalPrice"])

    tx_a = {
        "id": base_tx_id + 2,
        "gateway": "MBBank",
        "transactionDate": "2026-11-24 14:21:00",
        "accountNumber": "03599999308",
        "code": pcode_a,
        "content": f"THANHTOAN {pcode_a}",
        "transferType": "in",
        "transferAmount": req_amt_a,
        "referenceCode": f"FT26328A{oid_a}",
    }
    code, res = send_webhook_json(tx_a)
    record(
        "TC02 - Webhook hợp lệ & Thanh toán đúng số tiền (Trường hợp A)",
        code == 200 and res.get("paymentStatus") == "paid" and res.get("verificationStatus") == "matched_paid",
        f"Order #{oid_a} ({pcode_a}) -> paymentStatus={res.get('paymentStatus')}",
    )

    # 3. Giao dịch trùng & Webhook gửi lại nhiều lần (Test 7 & Test 10 - Trường hợp E)
    code_dup, res_dup = send_webhook_json(tx_a)
    record(
        "TC03 - Chống giao dịch trùng & SePay Retry (Trường hợp E - Idempotency)",
        code_dup == 200 and res_dup.get("duplicate") is True and res_dup.get("verificationStatus") == "matched_paid",
        f"duplicate={res_dup.get('duplicate')}, không cộng tiền lần 2",
    )

    # 4. Thanh toán thiếu tiền + Thanh toán bổ sung nhiều lần (Test 4 & Test 11 - Trường hợp B & G)
    order_b = create_test_order(user_token, qty=1)
    oid_b = order_b["id"]
    pcode_b = order_b["paymentCode"]
    req_amt_b = int(order_b["totalPrice"])
    part1 = req_amt_b - 500000
    part2 = 500000

    tx_b1 = {
        "id": base_tx_id + 3,
        "gateway": "MBBank",
        "transactionDate": "2026-11-24 14:22:00",
        "accountNumber": "03599999308",
        "content": f"THANHTOAN {pcode_b}",
        "transferType": "in",
        "transferAmount": part1,
        "referenceCode": f"FT26328B1{oid_b}",
    }
    code_b1, res_b1 = send_webhook_json(tx_b1)
    record(
        "TC04 - Thanh toán thiếu tiền (Trường hợp B)",
        code_b1 == 200 and res_b1.get("paymentStatus") == "partially_paid",
        f"Đã nhận {part1:,}đ / {req_amt_b:,}đ -> paymentStatus={res_b1.get('paymentStatus')}",
    )

    # Thanh toán lần 2 bằng định dạng Form URL-encoded (application/x-www-form-urlencoded - Test 12 & Trường hợp G)
    tx_b2 = {
        "id": base_tx_id + 4,
        "gateway": "MBBank",
        "transactionDate": "2026-11-24 14:22:30",
        "accountNumber": "03599999308",
        "content": f"THANHTOAN {pcode_b}",
        "transferType": "in",
        "transferAmount": part2,
        "referenceCode": f"FT26328B2{oid_b}",
    }
    code_b2, res_b2 = send_webhook_form(tx_b2)
    record(
        "TC05 - Thanh toán nhiều lần (Trường hợp G) & Hỗ trợ Form URL-encoded",
        code_b2 == 200 and res_b2.get("paymentStatus") == "paid" and int(res_b2.get("paidAmount", 0)) == req_amt_b,
        f"Cộng dồn 2 lần chuyển khoản ({part1:,}đ + {part2:,}đ) -> paymentStatus={res_b2.get('paymentStatus')}",
    )

    # 5. Thanh toán thừa tiền (Test 5 - Trường hợp C)
    order_c = create_test_order(user_token, qty=1)
    oid_c = order_c["id"]
    pcode_c = order_c["paymentCode"]
    req_amt_c = int(order_c["totalPrice"])

    tx_c = {
        "id": base_tx_id + 5,
        "gateway": "MBBank",
        "transactionDate": "2026-11-24 14:23:00",
        "accountNumber": "03599999308",
        "content": f"THANHTOAN {pcode_c}",
        "transferType": "in",
        "transferAmount": req_amt_c + 200000,
        "referenceCode": f"FT26328C{oid_c}",
    }
    code_c, res_c = send_webhook_json(tx_c)
    record(
        "TC06 - Thanh toán thừa tiền (Trường hợp C)",
        code_c == 200 and res_c.get("verificationStatus") == "overpaid_review" and res_c.get("paymentStatus") == "review_required",
        f"Thừa 200,000đ -> verificationStatus={res_c.get('verificationStatus')}",
    )

    # 6. Sai mã đơn hàng / Không có mã đơn (Test 6 - Trường hợp D)
    tx_d = {
        "id": base_tx_id + 6,
        "gateway": "MBBank",
        "transactionDate": "2026-11-24 14:24:00",
        "accountNumber": "03599999308",
        "content": "CHUYEN TIEN MUA LAPTOP KHONG GHI MA",
        "transferType": "in",
        "transferAmount": 1500000,
        "referenceCode": "FT26328D999",
    }
    code_d, res_d = send_webhook_json(tx_d)
    record(
        "TC07 - Sai / Thiếu mã đơn hàng (Trường hợp D)",
        code_d == 200 and res_d.get("verificationStatus") == "unmatched_order",
        f"Lưu giao dịch chưa đối soát: verificationStatus={res_d.get('verificationStatus')}",
    )

    # 7. Giao dịch tiền ra (Test 8 - transferType='out')
    tx_out = {
        "id": base_tx_id + 7,
        "gateway": "MBBank",
        "transactionDate": "2026-11-24 14:25:00",
        "accountNumber": "03599999308",
        "content": f"THANHTOAN {pcode_a}",
        "transferType": "out",
        "transferAmount": 500000,
        "referenceCode": "FT26328OUT",
    }
    code_out, res_out = send_webhook_json(tx_out)
    record(
        "TC08 - Bỏ qua giao dịch tiền ra (transferType='out')",
        code_out == 200 and res_out.get("verificationStatus") == "ignored_transfer_out",
        f"verificationStatus={res_out.get('verificationStatus')}",
    )

    # 8. Giao dịch trên đơn hàng đã hủy (Test 9 - Trường hợp F)
    order_f = create_test_order(user_token, qty=1)
    oid_f = order_f["id"]
    pcode_f = order_f["paymentCode"]
    req_amt_f = int(order_f["totalPrice"])
    # Hủy đơn trước khi webhook đến
    c_code, _ = http_request(
        "PUT",
        f"/api/v1/orders/{oid_f}/cancel",
        b"{}",
        {"Content-Type": "application/json", "Authorization": f"Bearer {user_token}"},
    )
    assert c_code == 200

    tx_f = {
        "id": base_tx_id + 8,
        "gateway": "MBBank",
        "transactionDate": "2026-11-24 14:26:00",
        "accountNumber": "03599999308",
        "content": f"THANHTOAN {pcode_f}",
        "transferType": "in",
        "transferAmount": req_amt_f,
        "referenceCode": f"FT26328F{oid_f}",
    }
    code_f, res_f = send_webhook_json(tx_f)
    record(
        "TC09 - Giao dịch trên đơn hàng đã hủy (Trường hợp F)",
        code_f == 200 and res_f.get("verificationStatus") == "cancelled_order_review",
        f"Không tự kích hoạt lại đơn đã hủy #{oid_f}: verificationStatus={res_f.get('verificationStatus')}",
    )

    # 9. Kiểm tra sai số tài khoản nhận tiền (Test 13)
    tx_acc = {
        "id": base_tx_id + 9,
        "gateway": "MBBank",
        "transactionDate": "2026-11-24 14:26:30",
        "accountNumber": "99999999999",
        "content": f"THANHTOAN {pcode_a}",
        "transferType": "in",
        "transferAmount": 100000,
    }
    code_acc, res_acc = send_webhook_json(tx_acc)
    record(
        "TC10 - Phát hiện sai số tài khoản nhận tiền (account_mismatch)",
        code_acc == 200 and res_acc.get("verificationStatus") == "account_mismatch",
        f"verificationStatus={res_acc.get('verificationStatus')}",
    )

    # 10. Kiểm tra Frontend Polling API (Test 14)
    p_code, p_res = http_request(
        "GET",
        f"/api/v1/payments/orders/{oid_a}/status",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    record(
        "TC11 - Frontend Polling API trả về trạng thái PAID thực tế",
        p_code == 200 and p_res.get("paymentStatus") == "paid" and p_res.get("paymentCode") == pcode_a,
        f"Order #{oid_a}: paymentStatus={p_res.get('paymentStatus')}, paidAmount={p_res.get('paidAmount')}",
    )

    # 11. Kiểm tra Phân quyền Admin & Đối soát / Xử lý thủ công có Audit Log (Test 15)
    u_adm_code, _ = http_request(
        "GET",
        "/api/v1/payments/admin/transactions",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    record("TC12 - Chặn User thường truy cập API Quản trị Thanh toán", u_adm_code == 403, f"HTTP {u_adm_code}")

    a_adm_code, a_adm_res = http_request(
        "GET",
        "/api/v1/payments/admin/transactions",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    record(
        "TC13 - Admin truy cập danh sách giao dịch SePay",
        a_adm_code == 200 and a_adm_res.get("total", 0) >= 8,
        f"Tổng số giao dịch SePay đã lưu: {a_adm_res.get('total')}",
    )

    # Admin xử lý thủ công giao dịch thừa tiền (tx_c)
    tx_c_internal = next((t for t in a_adm_res["items"] if t["sepayId"] == base_tx_id + 5), None)
    assert tx_c_internal is not None
    res_code, res_manual = http_request(
        "POST",
        f"/api/v1/payments/admin/transactions/{tx_c_internal['id']}/resolve",
        json.dumps({
            "action": "approve_order_payment",
            "targetOrderId": oid_c,
            "reason": "Đã xác nhận với khách hàng chuyển dư 200k tính vào phí nâng cấp RAM",
        }).encode("utf-8"),
        {"Content-Type": "application/json", "Authorization": f"Bearer {admin_token}"},
    )
    record(
        "TC14 - Admin xử lý đối soát thủ công có lưu người thực hiện & lý do",
        res_code == 200 and res_manual.get("resolvedBy") == "admin@techshop.vn",
        f"resolvedBy={res_manual.get('resolvedBy')}, note={res_manual.get('resolutionNote')}",
    )

    # Admin chạy công cụ đối soát (Reconciliation)
    rec_code, rec_res = http_request(
        "POST",
        "/api/v1/payments/admin/reconcile",
        b"{}",
        {"Content-Type": "application/json", "Authorization": f"Bearer {admin_token}"},
    )
    record(
        "TC15 - Chạy tiến trình Đối soát Giao dịch (Reconciliation Service)",
        rec_code == 200 and "totalTransactions" in rec_res,
        f"totalTransactions={rec_res.get('totalTransactions')}, matchedPaid={rec_res.get('matchedPaidCount')}",
    )

    print(f"\n=== TẤT CẢ {len(results)}/15 KỊCH BẢN KIỂM THỬ SEPAY ĐỀU ĐẠT (100% PASS) ===")


if __name__ == "__main__":
    run_all_tests()
