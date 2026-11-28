# HƯỚNG DẪN CẤU HÌNH SEPAY CHO LAPTOPAI (`SEPAY_CONFIGURATION_GUIDE.md`)

Tài liệu này ghi nhận **toàn bộ thông số cấu hình thực tế** đã được thiết lập đồng bộ giữa **SePay Dashboard** của bạn và **Backend LaptopAI**.

---

## 1. Bảng Thông Số Cấu Hình Đã Áp Dụng (Từ 5 Màn hình Cấu hình Thực tế)

| Biến cấu hình (Backend) | Giá trị đã thiết lập | Ý nghĩa & Nguồn đối chiếu |
| :--- | :--- | :--- |
| `SEPAY_MODE` | `sandbox` / `production` | Chế độ hoạt động của hệ thống thanh toán |
| `SEPAY_BANK_CODE` | `MBBank` | Mã ngân hàng liên kết trên SePay (Ảnh 1) |
| `SEPAY_BANK_FULL_NAME` | `Ngân hàng TMCP Quân đội (MB Bank)` | Tên đầy đủ hiển thị trên cổng thanh toán QR |
| `SEPAY_ACCOUNT_NAME` | `VU HAI DANG` | Tên chủ tài khoản thụ hưởng trên ảnh QR gốc (Ảnh 1) |
| `SEPAY_BANK_ACCOUNT` | `035*****308` | Số tài khoản hiển thị trên ảnh QR (hỗ trợ khớp mẫu `035...308`) |
| `SEPAY_QR_IMAGE_URL` | `/sepay-bank-qr.png` | Đường dẫn ảnh QR tĩnh nguyên bản của bạn (Giữ nguyên 100% ảnh gốc) |
| `SEPAY_PAYMENT_PREFIX` | `DH` | Tiền tố lọc mã thanh toán ở Bước 2 trên SePay (`DH000001`, `DH000002`...) |
| `SEPAY_AUTH_METHOD` | `hmac_sha256` | Phương thức xác thực Bước 3 trên SePay (`X-SePay-Signature` + `X-SePay-Timestamp`) |
| `SEPAY_WEBHOOK_SECRET` | `whsec` | Secret Key dùng để ký và xác minh `HMAC-SHA256` (Chỉ lưu tại Backend) |
| `SEPAY_API_BASE_URL` | `https://userapi.sepay.vn/v2` | Base URL của SePay API v2 phục vụ đối soát giao dịch định kỳ |

---

## 2. Cấu hình URL Nhận Webhook & Định Dạng Dữ Liệu (Bước 1 trên SePay)

Trên màn hình **Thêm Webhook $\rightarrow$ Bước 1: Cơ bản** (Ảnh 5):
- **Tên webhook:** `xác thực thanh toán`
- **URL nhận webhook:**
  - Bạn đang điền: `https://cornea-wiry-occultist.ngrok-free.dev`
  - Hệ thống Backend và Nginx của LaptopAI đã hỗ trợ tiếp nhận Webhook tại **tất cả các đường dẫn sau**:
    1. `https://cornea-wiry-occultist.ngrok-free.dev/api/v1/payments/sepay/webhook` *(Đường dẫn chuẩn theo kiến trúc REST)*
    2. `https://cornea-wiry-occultist.ngrok-free.dev/api/payments/sepay/webhook`
    3. `https://cornea-wiry-occultist.ngrok-free.dev/sepay/webhook`
    4. `https://cornea-wiry-occultist.ngrok-free.dev` *(Đường dẫn gốc `POST /` như trong Ảnh 5 của bạn)*
- **Định dạng dữ liệu:**
  - Hỗ trợ đồng thời cả **`Form (URL-encoded) — application/x-www-form-urlencoded`** (như bạn chọn trong Ảnh 5) lẫn **`JSON — application/json`**.
