# BÁO CÁO KẾT QUẢ KIỂM THỬ TỰ ĐỘNG TÍCH HỢP SEPAY (`SEPAY_TEST_REPORT.md`)

**Ngày kiểm thử:** 24/11/2026
**Script kiểm thử:** `test_sepay_integration.py`
**Môi trường thực thi:** Docker Stack (`http://localhost:8080` $\rightarrow$ `laptopai-frontend-1` $\rightarrow$ `laptopai-backend-1` + `laptopai-postgres-1`).

---

## 1. Bảng Kết quả 15 Kịch bản Kiểm thử Bắt buộc (15/15 PASS — 100%)

| Mã TC | Kịch bản kiểm thử | Quy tắc đối chiếu | Kết quả thực tế | Trạng thái |
| :--- | :--- | :--- | :--- | :---: |
| **TC01** | **Webhook sai chữ ký HMAC-SHA256** | Chống giả mạo Webhook | Server trả về `HTTP 401 Unauthorized` (`Chữ ký HMAC-SHA256 (X-SePay-Signature) không hợp lệ`), ghi nhận sự kiện `webhook_auth_failed` trong Audit Log. | **PASS** |
| **TC02** | **Webhook hợp lệ & Thanh toán đúng số tiền** | Trường hợp A | Ký `HMAC-SHA256` (`{timestamp}.{raw_body}` với secret `whsec`). Đơn hàng `#99` (`DH000099`) chuyển sang `paymentStatus = "paid"`, `order.status = "processing"`, `verificationStatus = "matched_paid"`. | **PASS** |
| **TC03** | **Giao dịch trùng & SePay Retry nhiều lần** | Trường hợp E (Idempotency) | Gửi lại cùng `sepay_id`. Server trả về `HTTP 200 OK {"success": true, "duplicate": true}`, tuyệt đối không cộng tiền lần 2, không tạo bản ghi giao dịch mới. | **PASS** |
| **TC04** | **Thanh toán thiếu tiền** | Trường hợp B | Đơn hàng yêu cầu `3,790,000đ`, khách chuyển `3,290,000đ`. Hệ thống ghi nhận `paidAmount = 3,290,000`, `paymentStatus = "partially_paid"`, không tự động xác nhận PAID. | **PASS** |
| **TC05** | **Khách thanh toán bổ sung lần 2 & Hỗ trợ Form URL-encoded** | Trường hợp G + Ảnh 5 (`application/x-www-form-urlencoded`) | Khách chuyển thêm `500,000đ` với cùng nội dung `THANHTOAN DH000100` qua định dạng `application/x-www-form-urlencoded`. Tổng lũy kế đạt đủ `3,790,000đ` $\rightarrow$ Đơn hàng tự động chuyển sang `paymentStatus = "paid"`. | **PASS** |
| **TC06** | **Thanh toán thừa tiền** | Trường hợp C | Khách chuyển dư `200,000đ`. Hệ thống ghi nhận đủ số tiền thực nhận, chuyển đơn sang `paymentStatus = "review_required"` và giao dịch sang `verificationStatus = "overpaid_review"`, không tự ý hoàn tiền. | **PASS** |
| **TC07** | **Sai / Thiếu mã đơn hàng trong nội dung CK** | Trường hợp D | Nội dung `"CHUYEN TIEN MUA LAPTOP KHONG GHI MA"`. Hệ thống không tự ghép mò đơn hàng, lưu giao dịch ở trạng thái `unmatched_order` để Admin đối soát. | **PASS** |
| **TC08** | **Giao dịch tiền ra (`transferType = "out"`)** | Mục 6 — Chỉ xử lý tiền vào | Hệ thống lưu vết giao dịch với `verificationStatus = "ignored_transfer_out"`, không tác động vào bất kỳ đơn hàng nào. | **PASS** |
| **TC09** | **Giao dịch đến sau khi đơn hàng đã bị hủy** | Trường hợp F | Đơn `#102` đã ở trạng thái `cancelled`. Khi tiền vào, hệ thống không tự kích hoạt lại đơn, đánh dấu `cancelled_order_review` để Admin kiểm tra hoàn tiền. | **PASS** |
| **TC10** | **Sai số tài khoản nhận tiền** | Mục 5 — Kiểm tra tài khoản nhận | Payload gửi số TK `99999999999` không khớp mẫu `035*****308` của MB Bank $\rightarrow$ Đánh dấu `account_mismatch`. | **PASS** |
| **TC11** | **Frontend Polling trạng thái đơn hàng thực tế** | Giai đoạn 7 | Endpoint `GET /api/v1/payments/orders/{id}/status` trả về chính xác `paymentStatus = "paid"`, `paidAmount`, `remainingAmount = 0`. | **PASS** |
| **TC12** | **Kiểm tra phân quyền bảo mật API Admin** | Giai đoạn 8 | Tài khoản khách hàng (`role = "user"`) gọi `/api/v1/payments/admin/transactions` bị chặn với `HTTP 403 Forbidden`. | **PASS** |
| **TC13** | **Admin truy cập danh sách giao dịch SePay** | Giai đoạn 8 | Tài khoản Admin (`role = "admin"`) xem được đầy đủ danh sách giao dịch, số tiền yêu cầu, số tiền thực nhận, mã FT ngân hàng và Raw Payload. | **PASS** |
| **TC14** | **Admin xử lý đối soát thủ công có lưu Audit Log** | Giai đoạn 8 | Admin xử lý giao dịch lệch tiền phải nhập lý do bắt buộc. Hệ thống giữ nguyên dữ liệu giao dịch ngân hàng gốc và ghi nhận `resolvedBy = "admin@techshop.vn"`, `resolvedAt`, `resolutionNote`. | **PASS** |
| **TC15** | **Chạy tiến trình Đối soát (Reconciliation Service)** | Giai đoạn 10 | Endpoint `POST /api/v1/payments/admin/reconcile` thống kê chính xác tổng giao dịch, số giao dịch khớp PAID, chưa rõ mã đơn và lệch số tiền. | **PASS** |

---

## 2. Lưu ý Quan trọng về Môi trường Production vs. Kiểm thử Tự động

- Bộ kiểm thử trên sử dụng chữ ký `HMAC-SHA256` chuẩn của SePay để xác minh toàn bộ logic xử lý Webhook, Database, Idempotency và Giao diện của hệ thống **LaptopAI**.
- Để giao dịch chuyển khoản ngân hàng thực tế từ ứng dụng MB Bank của khách hàng tự động bắn về máy của bạn, hãy đảm bảo tiến trình tunnel **`ngrok http 8080`** (tương ứng với tên miền `https://cornea-wiry-occultist.ngrok-free.dev` bạn đã cấu hình trên SePay Dashboard) đang mở khi khách hàng thực hiện giao dịch thật.
