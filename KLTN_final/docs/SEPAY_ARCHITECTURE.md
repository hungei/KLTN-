# LAPTOPAI — KIẾN TRÚC TÍCH HỢP THANH TOÁN SEPAY (`SEPAY_ARCHITECTURE.md`)

## 1. Sơ đồ Luồng Thanh toán Tổng thể (End-to-End Payment Flow)

```mermaid
sequenceDiagram
    autonumber
    actor Customer as Khách hàng
    participant FE as Frontend (Checkout / VietQRModal)
    participant BE as Backend FastAPI (/api/v1/payments)
    participant DB as Database (PostgreSQL & RuntimeStore)
    participant Bank as Ngân hàng (Napas 247)
    participant SePay as Hệ thống SePay

    Customer->>FE: Đặt hàng (Chọn Chuyển khoản Ngân hàng)
    FE->>BE: POST /api/orders
    BE->>DB: Tạo Order (status="pending", payment_status="unpaid", payment_code="LAP...")
    DB-->>BE: Trả về Order + payment_code
    BE-->>FE: Trả về thông tin Order & Cấu hình QR hiện có
    FE->>Customer: Hiển thị VietQRModal (Ảnh QR hiện có, Số tiền, Nội dung: "THANHTOAN LAP...")
    
    loop Polling mỗi 3 giây
        FE->>BE: GET /api/v1/payments/orders/{order_id}/status
        BE-->>FE: { paymentStatus: "unpaid" | "partially_paid" | "paid" | "review_required" }
    end

    Customer->>Bank: Quét QR & Chuyển khoản với nội dung chứa mã thanh toán
    Bank->>SePay: Biến động số dư tài khoản liên kết
    SePay->>BE: POST /api/v1/payments/sepay/webhook (Header: Authorization: Apikey <SECRET>)
    
    BE->>BE: 1. Xác thực Apikey (hmac.compare_digest)
    BE->>BE: 2. Kiểm tra Idempotency (sepay_id đã tồn tại?)
    BE->>BE: 3. Kiểm tra transferType == "in" & accountNumber khớp
    BE->>BE: 4. Phân tích content/code tìm mã đơn hàng (payment_code)
    BE->>DB: 5. Ghi nhận Transaction + Cập nhật Order trong Transaction Lock
    DB-->>BE: Lưu thành công
    BE-->>SePay: HTTP 200 OK {"success": true}

    FE->>BE: GET /api/v1/payments/orders/{order_id}/status
    BE-->>FE: { paymentStatus: "paid", receivedAmount: ... }
    FE->>Customer: Tự động chuyển trạng thái "Thanh toán thành công!" & Điều hướng
```

---

## 2. Thiết kế Kiến trúc Module Thanh toán (Backend Payment Module)

Hệ thống thanh toán được tách thành các lớp rõ ràng, tích hợp mượt mà vào cấu trúc `server/app/` hiện có:

1. **Cấu hình (`server/app/core/config.py`)**:
   - Đọc biến môi trường `SEPAY_MODE`, `SEPAY_API_TOKEN`, `SEPAY_WEBHOOK_SECRET`, `SEPAY_BANK_CODE`, `SEPAY_BANK_ACCOUNT`, `SEPAY_ACCOUNT_NAME`, `SEPAY_QR_IMAGE_URL`, `SEPAY_PAYMENT_PREFIX`.
2. **Mô hình dữ liệu & Kho lưu trữ (`server/app/services/data_store.py` & `database/schema_sepay.sql`)**:
   - Mở rộng `Order` với các thuộc tính thanh toán có giá trị mặc định an toàn (`payment_status = "unpaid"`, `payment_code = ""`, `paid_amount = 0.0`, `paid_at = None`).
   - Bổ sung `@dataclass class SepayTransaction`:
     - `id` (Internal ID)
     - `sepay_id` (`int`, **UNIQUE** — ID giao dịch từ SePay payload `id`)
     - `gateway` (`str` — Tên ngân hàng, VD: `MBBank`, `Vietcombank`)
     - `transaction_date` (`str`)
     - `account_number` (`str`)
     - `sub_account` (`str | None`)
     - `transfer_type` (`str` — `"in"` hoặc `"out"`)
     - `transfer_amount` (`float`)
     - `accumulated` (`float`)
     - `code` (`str | None`)
     - `content` (`str`)
     - `reference_code` (`str`)
     - `description` (`str`)
     - `order_id` (`int | None`)
     - `payment_code` (`str | None`)
     - `verification_status` (`str` — `matched_paid`, `partially_paid`, `overpaid_review`, `unmatched_order`, `cancelled_order_review`, `ignored_transfer_out`, `account_mismatch`, `duplicate`)
     - `note` (`str`)
     - `raw_payload` (`dict`)
     - `created_at` (`str`)
     - `resolved_by` (`str | None`), `resolved_at` (`str | None`), `resolution_note` (`str | None`)
3. **Dịch vụ Xử lý & Đối soát SePay (`server/app/services/sepay_service.py`)**:
   - `generate_payment_code(order_id, created_at)` → Sinh mã thanh toán duy nhất (ví dụ: `LAP20261124001` hoặc `LAP000001`).
   - `extract_order_from_content(content, code)` → Phân tích nội dung chuyển khoản để tìm chính xác đơn hàng, không bao giờ ghép mò nếu mã đơn không khớp.
   - `process_webhook(headers, payload)` → Thực thi đầy đủ 13 bước xác minh và 7 quy tắc nghiệp vụ (Trường hợp A đến G) dưới khóa đồng bộ `asyncio.Lock`.
   - `reconcile_transactions(date_from, date_to)` → Kết nối tới SePay API (`https://userapi.sepay.vn/v2/transactions` / `https://my.sepay.vn/userapi/transactions/list`) với `Authorization: Bearer <SEPAY_API_TOKEN>` để phát hiện giao dịch bị sót webhook hoặc lệch trạng thái.
4. **Tuyến API (`server/app/api/routes/payments.py`)**:
   - `POST /api/v1/payments/sepay/webhook` (và `/api/payments/sepay/webhook`)
   - `GET /api/v1/payments/orders/{order_id}/info` (Lấy thông tin QR hiện có, số tài khoản, số tiền, mã thanh toán, nội dung chuyển khoản và trạng thái hiện tại)
   - `GET /api/v1/payments/orders/{order_id}/status` (Polling trạng thái thanh toán nhẹ, nhanh cho Frontend)
   - `GET /api/v1/admin/payments/transactions` (Danh sách giao dịch SePay & bộ lọc trạng thái đối soát cho Admin)
   - `POST /api/v1/admin/payments/transactions/{tx_id}/resolve` (Admin xử lý thủ công giao dịch treo/sai mã có lưu người thực hiện, thời gian và lý do)
   - `POST /api/v1/admin/payments/reconcile` (Chạy đối soát chủ động với SePay API).
