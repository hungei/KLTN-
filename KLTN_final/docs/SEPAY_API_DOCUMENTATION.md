# LAPTOPAI — TÀI LIỆU ĐẶC TẢ API THANH TOÁN SEPAY (`SEPAY_API_DOCUMENTATION.md`)

Tất cả các endpoint dưới đây đều được phục vụ đồng thời dưới cả hai prefix `/api/payments` và `/api/v1/payments`.

---

## 1. API Tiếp nhận Webhook từ SePay

### `POST /api/v1/payments/sepay/webhook`
*(Cũng hỗ trợ tại `POST /api/payments/sepay/webhook`, `POST /sepay/webhook`, `POST /webhook` và `POST /` trên cổng Backend `5000`)*

- **Xác thực (Authentication):**
  - **Phương thức 1 (Khuyến nghị — Đang cấu hình trên SePay của bạn):** **`HMAC-SHA256`**
    - Header `X-SePay-Signature`: `sha256=<hex_digest>`
    - Header `X-SePay-Timestamp`: `<unix_seconds>`
    - Chuỗi ký: `{timestamp}.{raw_body}` với khóa bí mật `SEPAY_WEBHOOK_SECRET` (hiện tại: `whsec`).
  - **Phương thức 2 (Tương thích bổ sung):** **`API Key`**
    - Header `Authorization`: `Apikey <SEPAY_WEBHOOK_SECRET>`
- **Định dạng dữ liệu hỗ trợ (Content-Type):**
  - `application/json`
  - `application/x-www-form-urlencoded` (Đang chọn trên SePay Dashboard của bạn)
- **Cấu trúc Payload mẫu từ SePay:**
  ```json
  {
    "id": 92704,
    "gateway": "MBBank",
    "transactionDate": "2026-11-24 14:20:00",
    "accountNumber": "03599999308",
    "subAccount": "",
    "code": "DH000015",
    "content": "THANHTOAN DH000015",
    "transferType": "in",
    "description": "NGUYEN VAN A chuyen tien",
    "transferAmount": 21990000,
    "accumulated": 125000000,
    "referenceCode": "FT2632800015"
  }
  ```
- **Response Thành công (`200 OK`):**
  ```json
  {
    "success": true,
    "sepayId": 92704,
    "orderId": 15,
    "paymentCode": "DH000015",
    "paymentStatus": "paid",
    "verificationStatus": "matched_paid",
    "requiredAmount": 21990000.0,
    "paidAmount": 21990000.0
  }
  ```
- **Response Lỗi Xác thực (`401 Unauthorized`):**
  ```json
  {
    "success": false,
    "detail": "Chữ ký HMAC-SHA256 (X-SePay-Signature) không hợp lệ"
  }
  ```

---

## 2. API Dành Cho Khách Hàng (Frontend Checkout & Polling)

### 2.1. `GET /api/v1/payments/config`
Trả về thông tin hiển thị của ảnh QR ngân hàng tĩnh hiện có (không chứa bất kỳ thông tin bí mật nào).
- **Response (`200 OK`):**
  ```json
  {
    "provider": "SePay",
    "mode": "sandbox",
    "bankCode": "MBBank",
    "bankFullName": "Ngân hàng TMCP Quân đội (MB Bank)",
    "accountNumber": "035*****308",
    "accountName": "VU HAI DANG",
    "paymentPrefix": "DH",
    "qrImageUrl": "/sepay-bank-qr.png",
    "isStaticQr": true
  }
  ```

### 2.2. `GET /api/v1/payments/orders/{order_id}/status`
Endpoint gọn nhẹ dùng để Frontend (`VietQRModal.jsx`) polling mỗi 3 giây kiểm tra trạng thái thanh toán thực tế từ Database.
- **Header:** `Authorization: Bearer <USER_JWT_TOKEN>`
- **Response (`200 OK`):**
  ```json
  {
    "orderId": 15,
    "orderStatus": "processing",
    "paymentCode": "DH000015",
    "transferContent": "THANHTOAN DH000015",
    "paymentStatus": "paid",
    "requiredAmount": 21990000.0,
    "paidAmount": 21990000.0,
    "remainingAmount": 0.0,
    "paidAt": "2026-11-24T14:21:05.123456"
  }
  ```

### 2.3. `GET /api/v1/payments/orders/{order_id}/info`
Trả về thông tin chi tiết đơn hàng, mã QR hiện có và danh sách các giao dịch SePay đã gắn với đơn hàng đó.

---

## 3. API Quản Trị Thanh Toán & Đối Soát (Admin Only)

Yêu cầu Header `Authorization: Bearer <ADMIN_JWT_TOKEN>` (`role == "admin"`).

1. **`GET /api/v1/payments/admin/transactions`**:
   - Query params: `status` (`all` | `matched_paid` | `partially_paid` | `overpaid_review` | `unmatched_order` | `cancelled_order_review` | `ignored_transfer_out`), `order_id`.
2. **`GET /api/v1/payments/admin/audit-logs`**:
   - Trả về 200 bản ghi nhật ký kiểm toán gần nhất (ai thực hiện, thời gian, sự kiện, lý do).
3. **`POST /api/v1/payments/admin/transactions/{tx_id}/resolve`**:
   - Body:
     ```json
     {
       "action": "approve_order_payment",
       "targetOrderId": 15,
       "reason": "Khách hàng ghi thiếu số 0 trong mã DH15, đã đối chiếu sao kê FT26328..."
     }
     ```
4. **`POST /api/v1/payments/admin/reconcile`**:
   - Thực hiện đối soát toàn bộ giao dịch trong hệ thống và đồng bộ các giao dịch bị sót từ SePay API v2 (`https://userapi.sepay.vn/v2/transactions`) nếu đã cấu hình `SEPAY_API_TOKEN`.
