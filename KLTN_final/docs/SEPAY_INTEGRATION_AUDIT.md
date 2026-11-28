# LAPTOPAI — BÁO CÁO KIỂM TOÁN TÍCH HỢP THANH TOÁN SEPAY (`SEPAY_INTEGRATION_AUDIT.md`)

> **Trạng thái Giai đoạn 1 & 2:** Hoàn tất Kiểm toán Toàn diện (Audit) & Phân tích QR hiện có — **CHƯA chỉnh sửa bất kỳ dòng code ứng dụng nào** theo đúng quy tắc thực thi.

---

## 1. Kiến trúc Hệ thống Hiện tại (Current System Architecture)

| Thành phần | Công nghệ & Phiên bản | Chi tiết hiện trạng trong dự án |
| :--- | :--- | :--- |
| **Backend Framework** | **FastAPI `0.115.0`** (Python 3.11+, Uvicorn `0.30.6`, Pydantic `2.8.2`) | Đặt tại `server/app/`. Định tuyến kép qua cả 2 prefix `/api` và `/api/v1` trong `server/app/main.py`. |
| **Frontend Framework** | **React 18 + Vite 5 + Tailwind CSS** | Đặt tại `client/src/`. Đóng gói production phục vụ qua container Nginx `laptopai-frontend-1` (cổng `8080`), reverse-proxy `/api` sang `laptopai-backend-1:5000`. |
| **Database & Persistence** | **Hybrid Persistence (`InMemoryStore` + `runtime_store.json` + PostgreSQL 16)** | - `server/app/db/postgres.py`: Đã cấu hình SQLAlchemy Async (`postgresql+asyncpg://techshop:techshop@postgres:5432/techshop`).<br>- `database/sync_postgres.sql`: Chứa schema PostgreSQL 10 bảng chuẩn (`roles`, `categories`, `users`, `products`, `product_images`, `orders`, `order_items`, `coupons`, `reviews`, `support_tickets`).<br>- `server/app/services/data_store.py`: Các route API hiện tại đang đọc/ghi trực tiếp qua singleton `store` (`InMemoryStore`) và lưu bền vững xuống `database/runtime_store.json` (mount volume `/workspace/database`). |
| **Authentication & Authorization** | **JWT Bearer Token (`HS256`, `PyJWT 2.9.0`)** | Thực thi tại `server/app/api/routes/auth.py` với 2 dependency chuẩn: `get_current_user` (khách hàng đã đăng nhập) và `require_admin` (`current_user.role == "admin"`). |
| **Cấu hình Biến môi trường** | `server/app/core/config.py` & `docker-compose.yml` | Quản lý qua class `Settings` (`POSTGRES_URL`, `MONGO_URL`, `JWT_SECRET`, `CORS_ORIGINS`). Chưa có các biến môi trường `SEPAY_*`. |

---

## 2. Danh sách các File & API Liên quan trực tiếp đến Đặt hàng và Thanh toán

### 2.1. Phía Backend (`server/app/`)
1. **`server/app/main.py`**:
   - Đăng ký tất cả router dưới cả `/api` và `/api/v1`.
   - Có sẵn endpoint `/api/database/all` phục vụ trang Admin Database Explorer (`/admin/database`).
   - Có sẵn `/api/notifications` để đẩy thông báo hệ thống.
2. **`server/app/services/data_store.py`**:
   - Định nghĩa `@dataclass class Order`:
     ```python
     @dataclass
     class Order:
         id: int
         user_id: int
         phone: str
         shipping_address: str
         items: List[OrderItem] = field(default_factory=list)
         status: str = "pending"
         total_price: float = 0.0
         payment_method: str = 'cod'
         created_at: str = field(default_factory=lambda: datetime.now().isoformat())
         note: str = ''
         coupon_code: str = ''
         discount_amount: float = 0.0
         points_used: int = 0
         points_earned: int = 0
     ```
   - Phương thức `store.create_order(...)` và `store.update_order_status(order_id, status)`.
3. **`server/app/api/routes/orders.py`**:
   - `POST /api/orders` (và `/api/v1/orders`): Kiểm tra tồn kho, áp dụng coupon, trừ điểm thưởng, trừ tồn kho, tạo đơn hàng mới với `status = "pending"`, trả về JSON từ `serialize_order(order)`.
   - `PUT /api/orders/{order_id}/cancel`: Hủy đơn hàng khi `status in ('pending', 'processing')`, hoàn lại tồn kho và điểm tích lũy.
   - `GET /api/orders/my`: Lấy danh sách đơn hàng của user đang đăng nhập.
4. **`server/app/api/routes/admin.py`**:
   - `GET /api/admin/orders`: Lấy toàn bộ đơn hàng cho Admin.
   - `PUT /api/admin/orders/{order_id}/status`: Cập nhật trạng thái đơn hàng theo `VALID_ORDER_STATUSES = ["pending", "processing", "shipped", "delivered", "cancelled"]`.
   - `GET /api/admin/orders/export-csv`: Xuất danh sách đơn hàng ra CSV.
5. **Payment Service hiện tại**:
   - **Chưa tồn tại** bất kỳ file hay module thanh toán nào ở phía Backend (`server/app/services/payment*` hay `server/app/api/routes/payments*` đều chưa có).

### 2.2. Phía Frontend (`client/src/`)
1. **`client/src/pages/Checkout.jsx`**:
   - Hỗ trợ 4 lựa chọn `paymentMethod`: `'bank'` (Chuyển khoản Ngân hàng VietQR - mặc định), `'cod'`, `'momo'`, `'vnpay'`.
   - Khi khách đặt hàng với `paymentMethod !== 'cod'`, sau khi `createOrder(payload)` trả về `order`, trang `Checkout.jsx` mở ngay popup `<VietQRModal isOpen={qrModalOpen} order={placedOrder} ... />`.
2. **`client/src/components/VietQRModal/VietQRModal.jsx`**:
   - Hiển thị giao diện cổng thanh toán QR 2 cột kèm đếm ngược 30 phút.
   - **Phát hiện quan trọng về bảo mật & kiến trúc:** Hiện tại nút `"Xác nhận đã thanh toán"` (`handleComplete`) ở dòng 83–91 chỉ đóng modal ở phía Frontend và chuyển hướng sang `/orders` mà **không có bước xác minh giao dịch ở Backend** và **không cập nhật trạng thái thanh toán của đơn hàng trong Database**.
3. **`client/src/pages/OrderSuccess.jsx` & `client/src/pages/OrderHistory.jsx`**:
   - Hiển thị danh sách đơn hàng, tiến trình 4 bước (`pending` → `processing` → `shipped` → `delivered` hoặc `cancelled`), tóm tắt thanh toán và nút in hóa đơn VAT (`InvoiceModal.jsx`).
4. **`client/src/pages/Admin/ManageOrder.jsx` & `ManageDatabase.jsx`**:
   - Quản lý danh sách đơn hàng, lọc theo `STATUS_TABS`, xem chi tiết sản phẩm trong đơn, đổi trạng thái đơn và xuất CSV.

---

## 3. Kiểm toán Trạng thái Đơn hàng & Thanh toán (Order & Payment Status Audit)

### 3.1. Trạng thái Đơn hàng (`order.status`) đang sử dụng
Trên toàn bộ hệ thống (`admin.py`, `orders.py`, `OrderHistory.jsx`, `ManageOrder.jsx`, `Dashboard.jsx`, `Analytics.jsx`), `order.status` đang sử dụng thống nhất 5 giá trị:
- `'pending'`: Chờ xử lý / Đã tiếp nhận (mặc định khi vừa tạo đơn).
- `'processing'`: Đang xử lý / Đã xác nhận.
- `'shipped'`: Đang giao hàng.
- `'delivered'`: Đã giao hàng.
- `'cancelled'`: Đã hủy.

*(Lưu ý: Trong file mẫu cũ `database/schema.sql` có liệt kê `ENUM('pending','paid','shipping','completed','cancelled')`, nhưng code thực tế ở cả Backend FastAPI và Frontend React đều ràng buộc `VALID_ORDER_STATUSES = ["pending", "processing", "shipped", "delivered", "cancelled"]`.)*

### 3.2. Thiết kế Trạng thái Thanh toán chuẩn (Không phá vỡ `order.status`)
Để tuân thủ quy tắc **"Không tự ý tạo trạng thái đơn hàng mới phá vỡ luồng cũ"** và **"Chỉ cập nhật đơn hàng thành PAID khi xác minh thành công"**:
1. **Giữ nguyên 5 trạng thái vận hành đơn hàng (`order.status`)** hoặc cho phép tự động chuyển `order.status` từ `'pending'` sang `'processing'` (Đã xác nhận) ngay khi thanh toán đủ 100%.
2. **Bổ sung trường `payment_status` (`paymentStatus` trên API JSON) và `payment_code` (`paymentCode`) trên `Order`** (với giá trị mặc định tương thích ngược 100%):
   - `UNPAID` (hoặc `'unpaid'` / `'pending_payment'`): Chưa thanh toán / Đang chờ chuyển khoản.
   - `PAID` (`'paid'`): Đã thanh toán đủ 100% (được xác nhận tự động qua SePay Webhook hoặc đối soát).
   - `PARTIALLY_PAID` (`'partially_paid'`): Thanh toán thiếu (`received_amount < required_amount`), chờ thanh toán bổ sung hoặc xử lý.
   - `OVERPAID` / `REVIEW_REQUIRED` (`'review_required'`): Thanh toán thừa hoặc giao dịch phát sinh trên đơn đã hủy / cần Admin kiểm tra.
   - `REFUNDED` / `FAILED` (`'failed'`).

---

## 4. Kiểm toán & Phân tích Mã QR Hiện Có (Phase 2 — Existing QR Audit)

Chúng tôi đã quét toàn bộ kho mã nguồn (`client/`, `server/`, `Data/`, `database/`) để kiểm tra cấu hình QR hiện tại:

### 4.1. Hiện trạng QR trong `client/src/components/VietQRModal/VietQRModal.jsx` (Dòng 58–65)
Hiện tại, `VietQRModal.jsx` đang khai báo cứng (hardcode) các thông số mẫu:
```javascript
const BANK_ID = 'mbbank'
const ACCOUNT_NO = '1234567890'
const ACCOUNT_NAME = 'LAPTOPAI VN'
const amount = Number(order.totalPrice || 0)
const orderCode = `01OP${String(order.id).padStart(6, '0')}EFCE4`
const description = `LAPTOPAICART_${order.id}_${orderCode}`

const qrUrl = `https://img.vietqr.io/image/${BANK_ID}-${ACCOUNT_NO}-qr_only.png?amount=${amount}&addInfo=${encodeURIComponent(description)}&accountName=${encodeURIComponent(ACCOUNT_NAME)}&v=${refreshKey}`
```

### 4.2. Đánh giá Kỹ thuật đối với QR hiện tại
1. **Vị trí ảnh QR:**
   - Trong thư mục dự án hiện **chưa có file ảnh QR tĩnh riêng biệt** (như `qr.png` / `bank-qr.jpg`) được commit trong `client/public/` hay `client/src/assets/images/`.
   - Thay vào đó, `VietQRModal.jsx` đang hiển thị ảnh QR qua đường dẫn `qrUrl` (hoặc nếu bạn đã có sẵn 1 file ảnh QR tĩnh / đường dẫn ảnh QR ngân hàng thực tế của bạn, hệ thống cần cấu hình để hiển thị **đúng ảnh QR gốc đó** mà không tự ý thay thế).
2. **Phân tích cấu trúc Mã thanh toán (`payment_code`) & Nội dung chuyển khoản:**
   - Chuỗi hiện tại trong `VietQRModal.jsx` là `LAPTOPAICART_1_01OP000001EFCE4` chứa dấu gạch dưới `_` và quá dài. Nhiều ứng dụng ngân hàng tại Việt Nam **tự động xóa ký tự đặc biệt (`_`, `-`)** khi chuyển khoản Napas 247, dễ làm sai lệch khi đối chiếu chuỗi.
   - **Giải pháp chuẩn hóa theo quy tắc SePay:**
     - Sử dụng mã thanh toán chỉ gồm **Chữ cái in hoa và Số liền nhau** (Alphanumeric, không chứa ký tự đặc biệt), có tiền tố nhận diện rõ ràng theo cấu hình SePay (ví dụ: `LAP20261124001` hoặc `DH000001` / `LAP000001`).
     - Nội dung chuyển khoản chuẩn hiển thị cho khách hàng (và nút Sao chép 1 chạm):
       `THANHTOAN LAP20261124001` (hoặc theo đúng tiền tố cấu hình trên SePay Dashboard).
     - Hỗ trợ **cả 2 chế độ hiển thị ảnh QR hiện có** thông qua cấu hình (`SEPAY_QR_IMAGE_URL` / thông tin tài khoản hiện có):
       - **Nếu dùng file ảnh QR tĩnh có sẵn của bạn:** Giữ nguyên 100% ảnh QR tĩnh đó, hiển thị rõ **Số tiền cần chuyển**, **Mã đơn hàng / Mã thanh toán**, và **Nội dung chuyển khoản + Nút Sao chép** để khách hàng nhập khi chuyển khoản.
       - **Nếu dùng ảnh QR VietQR của tài khoản đã liên kết SePay:** Giữ nguyên cấu trúc giao diện `VietQRModal.jsx`, lấy thông tin hiển thị từ API khởi tạo thanh toán của Backend để đảm bảo số tiền và nội dung chuyển khoản khớp tuyệt đối với bộ đối soát Backend.

---

## 5. Phân tích Thành phần Tái sử dụng vs. Thành phần Cần bổ sung

### 5.1. Những thành phần tái sử dụng 100% (Không viết lại)
- Luồng giỏ hàng và tạo đơn hàng tại `Checkout.jsx` (`POST /api/orders`).
- Giao diện cửa sổ thanh toán `VietQRModal.jsx` (chỉ bổ sung cơ chế Polling trạng thái thực từ Backend, hiển thị trạng thái Chờ thanh toán / Thanh toán thành công / Cần hỗ trợ từ dữ liệu thật của Backend, và vô hiệu hóa việc tự xác nhận giả ở Frontend).
- Trang `OrderHistory.jsx`, `OrderSuccess.jsx` và `ManageOrder.jsx` (chỉ bổ sung hiển thị badge trạng thái thanh toán SePay và tab/bảng tra cứu giao dịch SePay cho Admin).
- Hệ thống lưu trữ `InMemoryStore` (`runtime_store.json`) đồng bộ cùng schema PostgreSQL (`sync_postgres.sql`).

### 5.2. Những thành phần cần bổ sung mới
1. **Cấu hình SePay trong `server/app/core/config.py`**:
   - `sepay_mode` (`sandbox` | `production`)
   - `sepay_api_token` (Bearer Token dùng cho API đối soát `https://my.sepay.vn/userapi/transactions/list` hoặc `https://userapi.sepay.vn/v2/transactions`)
   - `sepay_webhook_secret` / `sepay_webhook_api_key` (Dùng để xác thực header `Authorization: Apikey <KEY>` từ SePay Webhook)
   - `sepay_bank_code`, `sepay_bank_account`, `sepay_account_name`, `sepay_qr_image_url`, `sepay_payment_prefix` (mặc định `LAP`).
2. **Database Schema & Data Store Models (`Payment` & `PaymentTransaction` & `WebhookAuditLog`)**:
   - Bổ sung vào `InMemoryStore` (`runtime_store.json`) và bảng SQL PostgreSQL (`database/schema_sepay.sql` & `sync_postgres.sql`):
     - `sepay_transactions`: Quản lý giao dịch SePay với ràng buộc **`UNIQUE (sepay_transaction_id)`** để chống trùng lặp tuyệt đối (Idempotency).
     - `payment_records` (hoặc các trường thanh toán mở rộng trên `Order`): Quản lý `payment_code` (`UNIQUE`), `required_amount`, `received_amount`, `payment_status`, `reconciliation_status`, `paid_at`.
     - `payment_audit_logs`: Lưu lịch sử xử lý webhook và lịch sử thao tác đối soát của Admin (người thực hiện, thời gian, lý do).
3. **Backend Payment & Webhook Module (`server/app/services/sepay_service.py` & `server/app/api/routes/payments.py`)**:
   - `POST /api/v1/payments/sepay/webhook` (và `/api/payments/sepay/webhook`): Tiếp nhận, xác thực `Authorization: Apikey ...`, khóa chống race-condition (`asyncio.Lock`), phân tích nội dung chuyển khoản, xử lý 7 trường hợp A–G (Đúng tiền, Thiếu tiền, Thừa tiền, Sai mã đơn, Giao dịch trùng, Đơn đã hủy, Thanh toán nhiều lần).
   - `GET /api/v1/payments/orders/{order_id}/status`: Endpoint để Frontend (`VietQRModal.jsx`, `OrderHistory.jsx`) polling trạng thái thanh toán thực tế từ Database (chu kỳ 3 giây).
   - `GET /api/v1/admin/payments/transactions` & `POST /api/v1/admin/payments/reconcile`: API dành riêng cho Admin (`Depends(require_admin)`) để giám sát giao dịch SePay, xem lỗi webhook, đối soát định kỳ/thủ công với SePay API và xử lý các giao dịch lệch tiền/sai mã có ghi nhận audit log.

---

## 6. Đánh giá Rủi ro & Biện pháp Phòng vệ Kỹ thuật

| Rủi ro | Nguyên nhân | Biện pháp phòng vệ trong thiết kế |
| :--- | :--- | :--- |
| **1. Webhook giả mạo (Spoofing)** | Kẻ tấn công gửi POST giả đến `/api/v1/payments/sepay/webhook` để kích hoạt đơn hàng miễn phí. | Bắt buộc kiểm tra hằng số thời gian (`hmac.compare_digest`) trên header `Authorization: Apikey <SEPAY_WEBHOOK_SECRET>`. Từ chối ngay với `HTTP 401` nếu sai hoặc thiếu. |
| **2. Giao dịch trùng / Retry nhiều lần (Duplicate / Replay)** | SePay gửi lại webhook khi mạng chập chờn hoặc 2 webhook đến đồng thời. | Sử dụng `asyncio.Lock()` kết hợp kiểm tra khóa duy nhất `sepay_transaction_id` (`payload.id`). Nếu `id` đã được xử lý thành công trước đó, không cộng tiền lần 2 và trả về `200 OK {"success": true}` để SePay dừng retry. |
| **3. Ngân hàng biến đổi nội dung chuyển khoản** | Một số ngân hàng xóa khoảng trắng hoặc ký tự đặc biệt trong nội dung chuyển khoản. | Mã thanh toán (`payment_code`, ví dụ `LAP20261124001`) được thiết kế thuần chữ và số (`[A-Z0-9]+`), trích xuất bằng Regex không phân biệt hoa/thường và hỗ trợ khớp cả khi mất khoảng trắng sau tiền tố `THANHTOAN`. |
| **4. Khách chuyển khoản sau khi đơn hàng đã bị hủy** | Khách mở QR, hủy đơn trên web, rồi mới bấm chuyển tiền trên app ngân hàng. | Trường hợp F: Khi `order.status == 'cancelled'`, tuyệt đối không tự động kích hoạt lại đơn. Ghi nhận giao dịch vào trạng thái `review_required` (`ORDER_CANCELLED`) để Admin kiểm tra và hoàn tiền/hỗ trợ. |
| **5. Khách chuyển thiếu tiền hoặc chuyển thành nhiều lần** | Hạn mức chuyển khoản hoặc khách nhập nhầm số tiền. | Trường hợp B & G: Cộng dồn `received_amount` theo từng giao dịch hợp lệ gắn với đơn hàng. Khi `received_amount < required_amount` → `partially_paid`. Khi tổng `received_amount == required_amount` → chuyển sang `paid`. Nếu `received_amount > required_amount` → đánh dấu `overpaid` / `review_required`. |
