# HƯỚNG DẪN TRIỂN KHAI HỆ THỐNG THANH TOÁN SEPAY (`SEPAY_DEPLOYMENT_GUIDE.md`)

## 1. Cấu hình Biến Môi trường (Environment Variables)

Trên môi trường Docker hoặc Production, các biến môi trường của SePay được cấu hình tại dịch vụ `backend` (tuyệt đối không đặt ở `frontend`):

```yaml
environment:
  - SEPAY_MODE=production
  - SEPAY_WEBHOOK_SECRET=whsec
  - SEPAY_API_TOKEN=
  - SEPAY_BANK_CODE=MBBank
  - SEPAY_BANK_FULL_NAME=Ngân hàng TMCP Quân đội (MB Bank)
  - SEPAY_BANK_ACCOUNT=035*****308
  - SEPAY_ACCOUNT_NAME=VU HAI DANG
  - SEPAY_PAYMENT_PREFIX=DH
  - SEPAY_QR_IMAGE_URL=/sepay-bank-qr.png
```

## 2. Khởi tạo / Nâng cấp Database

- **Đối với PostgreSQL (`laptopai-postgres-1`):**
  Chạy file migration không phá hủy dữ liệu (`IF NOT EXISTS`):
  ```bash
  docker exec -i laptopai-postgres-1 psql -U techshop -d techshop < database/schema_sepay.sql
  ```
- **Đối với Hybrid Runtime Store (`database/runtime_store.json`):**
  Hệ thống tự động nâng cấp các đơn hàng cũ để bổ sung `payment_code = "DH000001"`, `payment_status`, `paid_amount` và khởi tạo 2 bảng `sepay_transactions` + `payment_audit_logs` mà không làm mất bất kỳ dữ liệu nào.

## 3. Cấu hình Ngrok / Reverse Proxy cho Webhook

- Khi sử dụng Ngrok (`https://cornea-wiry-occultist.ngrok-free.dev`):
  - Bạn có thể trỏ Ngrok vào cổng **`8080`** (`ngrok http 8080`) hoặc cổng **`5000`** (`ngrok http 5000`).
  - Nginx trên container `laptopai-frontend-1` (cổng `8080`) đã được cấu hình proxy cả `/api/` và `/sepay/webhook`, `/webhook` sang `backend:5000`.
  - Nếu trên SePay Dashboard bạn điền URL nhận webhook là `https://cornea-wiry-occultist.ngrok-free.dev/api/v1/payments/sepay/webhook` (hoặc trỏ thẳng Ngrok vào cổng `5000` với URL gốc `https://cornea-wiry-occultist.ngrok-free.dev`), Backend FastAPI đều tiếp nhận và xác thực chữ ký `HMAC-SHA256` chính xác 100%.
