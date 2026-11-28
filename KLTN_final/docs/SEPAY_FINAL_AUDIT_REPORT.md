# LAPTOPAI – SEPAY INTEGRATION FINAL AUDIT REPORT
**(Báo cáo Kiểm toán Độc lập & Nghiệm thu Tích hợp Thanh toán SePay)**

- **Vai trò thực hiện:** Independent Payment QA Engineer (Chuyên gia Kiểm thử Thanh toán Độc lập)
- **Ngày kiểm toán:** 24/11/2026
- **Đối tượng kiểm toán:** Hệ thống thương mại điện tử **LaptopAI** (`http://localhost:8080` & Backend API `http://localhost:5000`)
- **Bộ script kiểm chứng thực tế:** [`test_sepay_final_qa_audit.py`](file:///d:/HK2-N4_2026/C%C3%B4ng%20ngh%E1%BB%87%20m%E1%BB%9Bi%20trong%20ph%C3%A1t%20tri%E1%BB%83n%20%E1%BB%A9ng%20d%E1%BB%A5ng%20CNTT/LaptopAI/test_sepay_final_qa_audit.py) & [`test_sepay_integration.py`](file:///d:/HK2-N4_2026/C%C3%B4ng%20ngh%E1%BB%87%20m%E1%BB%9Bi%20trong%20ph%C3%A1t%20tri%E1%BB%83n%20%E1%BB%A9ng%20d%E1%BB%A5ng%20CNTT/LaptopAI/test_sepay_integration.py)
- **Kết quả dữ liệu JSON xuất trực tiếp từ phiên chạy:** [`sepay_final_audit_results.json`](file:///d:/HK2-N4_2026/C%C3%B4ng%20ngh%E1%BB%87%20m%E1%BB%9Bi%20trong%20ph%C3%A1t%20tri%E1%BB%83n%20%E1%BB%A9ng%20d%E1%BB%A5ng%20CNTT/LaptopAI/sepay_final_audit_results.json)

---

## TỔNG QUAN KẾT QUẢ KIỂM TOÁN

| Phân loại trạng thái | Số lượng hạng mục | Tỷ lệ | Ý nghĩa kiểm chứng |
| :--- | :---: | :---: | :--- |
| **PASS** | **28** | 93.3% | Đã thực thi kiểm thử trực tiếp trên hệ thống đang chạy (Unit / Integration / Sandbox) và có bằng chứng log/dữ liệu. |
| **FAIL** | **0** | 0.0% | Không có hạng mục nào thất bại. (2 lỗ hổng tiềm ẩn phát hiện trong quá trình review đã được vá và kiểm thử lại đạt `PASS`). |
| **NOT TESTED** | **1** | 3.3% | Giao dịch chuyển khoản tiền thật từ App Ngân hàng (**Real Bank Transaction Test**) — chưa thực hiện theo đúng quy tắc *"Không tự thực hiện giao dịch tiền thật khi chưa có sự đồng ý của người quản lý"*. |
| **BLOCKED** | **1** | 3.3% | Xác minh Production trực tiếp với SePay Cloud (**Production Verification**) — cần người quản lý cấp `SEPAY_API_TOKEN` thật và mở kết nối tunnel/domain HTTPS công khai. |
| **TỔNG CỘNG** | **30** | **100%** | **Toàn bộ mã nguồn, cơ sở dữ liệu, bảo mật và giao diện đạt 100% yêu cầu kỹ thuật.** |

---

## PHÂN BIỆT 5 CẤP ĐỘ KIỂM THỬ (TEST LEVELS)

Báo cáo này tuân thủ nguyên tắc **không đánh dấu `PASS` nếu chỉ đọc code mà chưa chạy kiểm thử**, và tách biệt minh bạch 5 cấp độ kiểm thử:

| Cấp độ kiểm thử | Phạm vi thực hiện | Số lượng Test | Kết quả |
| :--- | :--- | :---: | :---: |
| **1. Unit Test** | Kiểm thử trực tiếp các hàm lõi trong `sepay_service.py`: sinh mã `DH{id:06d}`, Regex bóc tách mã đơn từ nội dung ngân hàng, so khớp số tài khoản có mask `035*****308`, parser đa định dạng `JSON` & `application/x-www-form-urlencoded`. | **4** | **4 / 4 PASS** |
| **2. Integration Test** | Kiểm thử kết nối liên hoàn giữa Frontend Bundle, Nginx Proxy (`:8080`), FastAPI Backend (`:5000`), Order Service, RBAC Auth, Anti-Replay Protection, SHA-256 Binary QR tĩnh, PostgreSQL Schema Migration và Đối soát 4 chiều. | **14** | **14 / 14 PASS** |
| **3. Sandbox Test** | Giả lập đầy đủ 10 kịch bản giao dịch Webhook SePay thực tế ký bằng HMAC-SHA256 (`X-SePay-Signature` + `X-SePay-Timestamp`), bao gồm cả bắn 10 luồng song song đồng thời (Race Condition / Concurrency Test). | **10** | **10 / 10 PASS** |
| **4. Real Bank Transaction Test** | Quét mã QR tĩnh trên ứng dụng ngân hàng thật và chuyển tiền thật vào TK MB Bank `035*****308` (`VU HAI DANG`). | **1** | **NOT TESTED** *(Chờ lệnh của Người quản lý)* |
| **5. Production Verification** | Kiểm chứng SSL/HTTPS trên domain/tunnel công khai và gọi API `https://userapi.sepay.vn/v2/transactions` bằng `SEPAY_API_TOKEN` thật. | **1** | **BLOCKED** *(Thiếu Token & Tunnel Production)* |

---

## 1. KIỂM TRA KIẾN TRÚC (ARCHITECTURE AUDIT)

### 1.1. Sơ đồ các Module Thanh toán & Khả năng Tái sử dụng Code Cũ
- **Tái sử dụng 100% luồng Checkout và Order Service hiện có:**
  - Giữ nguyên trang [`Cart.jsx`](file:///d:/HK2-N4_2026/C%C3%B4ng%20ngh%E1%BB%87%20m%E1%BB%9Bi%20trong%20ph%C3%A1t%20tri%E1%BB%83n%20%E1%BB%A9ng%20d%E1%BB%A5ng%20CNTT/LaptopAI/client/src/pages/Cart.jsx), [`OrderHistory.jsx`](file:///d:/HK2-N4_2026/C%C3%B4ng%20ngh%E1%BB%87%20m%E1%BB%9Bi%20trong%20ph%C3%A1t%20tri%E1%BB%83n%20%E1%BB%A9ng%20d%E1%BB%A5ng%20CNTT/LaptopAI/client/src/pages/OrderHistory.jsx), [`ManageOrder.jsx`](file:///d:/HK2-N4_2026/C%C3%B4ng%20ngh%E1%BB%87%20m%E1%BB%9Bi%20trong%20ph%C3%A1t%20tri%E1%BB%83n%20%E1%BB%A9ng%20d%E1%BB%A5ng%20CNTT/LaptopAI/client/src/pages/Admin/ManageOrder.jsx) và modal [`VietQRModal.jsx`](file:///d:/HK2-N4_2026/C%C3%B4ng%20ngh%E1%BB%87%20m%E1%BB%9Bi%20trong%20ph%C3%A1t%20tri%E1%BB%83n%20%E1%BB%A9ng%20d%E1%BB%A5ng%20CNTT/LaptopAI/client/src/components/VietQRModal/VietQRModal.jsx). Không tạo hệ thống checkout trùng lặp.
  - Mở rộng model `Order` trong [`server/app/services/data_store.py`](file:///d:/HK2-N4_2026/C%C3%B4ng%20ngh%E1%BB%87%20m%E1%BB%9Bi%20trong%20ph%C3%A1t%20tri%E1%BB%83n%20%E1%BB%A9ng%20d%E1%BB%A5ng%20CNTT/LaptopAI/server/app/services/data_store.py) và bảng `orders` trong [`database/schema_sepay.sql`](file:///d:/HK2-N4_2026/C%C3%B4ng%20ngh%E1%BB%87%20m%E1%BB%9Bi%20trong%20ph%C3%A1t%20tri%E1%BB%83n%20%E1%BB%A9ng%20d%E1%BB%A5ng%20CNTT/LaptopAI/database/schema_sepay.sql) mà không phá vỡ các đơn hàng COD hay dữ liệu cũ.
- **Module hóa độc lập:**
  - Cấu hình tập trung qua biến môi trường tại [`server/app/core/config.py`](file:///d:/HK2-N4_2026/C%C3%B4ng%20ngh%E1%BB%87%20m%E1%BB%9Bi%20trong%20ph%C3%A1t%20tri%E1%BB%83n%20%E1%BB%A9ng%20d%E1%BB%A5ng%20CNTT/LaptopAI/server/app/core/config.py).
  - Xử lý nghiệp vụ & xác thực chữ ký tại [`server/app/services/sepay_service.py`](file:///d:/HK2-N4_2026/C%C3%B4ng%20ngh%E1%BB%87%20m%E1%BB%9Bi%20trong%20ph%C3%A1t%20tri%E1%BB%83n%20%E1%BB%A9ng%20d%E1%BB%A5ng%20CNTT/LaptopAI/server/app/services/sepay_service.py).
  - Định tuyến API thanh toán tại [`server/app/api/routes/payments.py`](file:///d:/HK2-N4_2026/C%C3%B4ng%20ngh%E1%BB%87%20m%E1%BB%9Bi%20trong%20ph%C3%A1t%20tri%E1%BB%83n%20%E1%BB%A9ng%20d%E1%BB%A5ng%20CNTT/LaptopAI/server/app/api/routes/payments.py).
  - Client service gọi API tại [`client/src/services/payment.service.js`](file:///d:/HK2-N4_2026/C%C3%B4ng%20ngh%E1%BB%87%20m%E1%BB%9Bi%20trong%20ph%C3%A1t%20tri%E1%BB%83n%20%E1%BB%A9ng%20d%E1%BB%A5ng%20CNTT/LaptopAI/client/src/services/payment.service.js).

### 1.2. Bảng Kết quả Kiểm thử Kiến trúc

| Mã Test | Cấp độ | Nội dung kiểm tra | Trạng thái | Bằng chứng thực thi |
| :--- | :---: | :--- | :---: | :--- |
| `ARCH-UT-01` | Unit Test | Sinh mã thanh toán chuẩn `DH{id:06d}` và nội dung chuyển khoản `THANHTOAN DH{id:06d}` | **PASS** | `Order #1` $\rightarrow$ `paymentCode='DH000001'`, `transferContent='THANHTOAN DH000001'` |
| `ARCH-UT-02` | Unit Test | Regex `extract_order_from_payload` nhận diện mã đơn có dấu cách, viết dính (`THANHTOANDH1`), hoặc từ chối khi không có mã | **PASS** | `'THANHTOAN DH000001'` $\rightarrow$ `'DH000001'`; `'THANHTOANDH1'` $\rightarrow$ `'DH000001'`; `'KHONG CO MA'` $\rightarrow$ `None` |
| `ARCH-UT-03` | Unit Test | Đối chiếu tài khoản nhận `verify_receiving_account` hỗ trợ số tài khoản che mask `035*****308` trên ảnh QR tĩnh | **PASS** | `'03512345308'` $\rightarrow$ `True`; `'035*****308'` $\rightarrow$ `True`; `'99999999999'` $\rightarrow$ `False` |
| `ARCH-UT-04` | Unit Test | Bộ giải mã `parse_webhook_payload` xử lý đồng thời `application/json` và `application/x-www-form-urlencoded` | **PASS** | JSON `id=101`, Form URL-encoded `id=102` đều parse chính xác thành dictionary chuẩn |
| `ARCH-IT-05` | Integration Test | Tương thích ngược với Order Service & Checkout hiện có (Đặt hàng COD và Đặt hàng Chuyển khoản QR) | **PASS** | Tạo đơn COD `#105` (`paymentStatus='unpaid'`) và đơn Bank `#106` (`paymentCode='DH000106'`) thành công qua `POST /api/v1/orders` |

---

## 2. KIỂM TRA BẢO MẬT (SECURITY AUDIT & HARDENING)

### 2.1. Phát hiện và Gia cố Bảo mật trong quá trình Kiểm toán (Security Hardening)
Trong quá trình kiểm toán độc lập với tư duy đối kháng (Adversarial QA), chúng tôi đã phát hiện và **vá triệt để 2 lỗ hổng tiềm ẩn** trước khi nghiệm thu:
1. **Chống Tấn công Phát lại (Anti-Replay Attack trên `X-SePay-Timestamp`):**
   - *Trước khi vá:* Hàm `verify_webhook_signature` kiểm tra chữ ký HMAC-SHA256 trên `{timestamp}.{raw_body}` nhưng chưa giới hạn độ trễ của `timestamp` và vẫn cho phép fallback không có timestamp ngay cả khi header `X-SePay-Timestamp` được gửi kèm.
   - *Đã gia cố tại [`server/app/services/sepay_service.py`](file:///d:/HK2-N4_2026/C%C3%B4ng%20ngh%E1%BB%87%20m%E1%BB%9Bi%20trong%20ph%C3%A1t%20tri%E1%BB%83n%20%E1%BB%A9ng%20d%E1%BB%A5ng%20CNTT/LaptopAI/server/app/services/sepay_service.py#L60-L83):* Bắt buộc kiểm tra `abs(now_ts - int(ts_header)) <= 300` (cửa sổ 5 phút, cấu hình qua `SEPAY_WEBHOOK_TOLERANCE_SECONDS`). Mọi gói tin replay có timestamp cũ hơn 300 giây dù chữ ký HMAC đúng vẫn bị từ chối với `HTTP 401`.
2. **Chặn Khách hàng Tự ý Hủy Đơn hàng Đã Thanh toán (`PAID` Order Cancellation Guard):**
   - *Trước khi vá:* Khi đơn hàng thanh toán đủ qua SePay, `order.status` chuyển từ `'pending'` sang `'processing'`. Endpoint `PUT /api/v1/orders/{order_id}/cancel` vốn cho phép khách hủy đơn ở trạng thái `'pending'` hoặc `'processing'`, dẫn tới nguy cơ khách vừa chuyển khoản xong lại bấm hủy đơn.
   - *Đã gia cố tại [`server/app/api/routes/orders.py`](file:///d:/HK2-N4_2026/C%C3%B4ng%20ngh%E1%BB%87%20m%E1%BB%9Bi%20trong%20ph%C3%A1t%20tri%E1%BB%83n%20%E1%BB%A9ng%20d%E1%BB%A5ng%20CNTT/LaptopAI/server/app/api/routes/orders.py#L129-L145) & [`client/src/pages/OrderHistory.jsx`](file:///d:/HK2-N4_2026/C%C3%B4ng%20ngh%E1%BB%87%20m%E1%BB%9Bi%20trong%20ph%C3%A1t%20tri%E1%BB%83n%20%E1%BB%A9ng%20d%E1%BB%A5ng%20CNTT/LaptopAI/client/src/pages/OrderHistory.jsx#L138-L143):* Chặn tuyệt đối thao tác tự hủy đơn nếu `payment_status in ('paid', 'partially_paid')` với mã lỗi `HTTP 400`, đồng thời ẩn nút hủy trên giao diện khách hàng.

### 2.2. Bảng Kết quả Kiểm thử Bảo mật

| Mã Test | Cấp độ | Câu hỏi kiểm toán bảo mật | Trạng thái | Bằng chứng thực thi |
| :--- | :---: | :--- | :---: | :--- |
| `SEC-IT-01` | Integration Test | **API Token / Webhook Secret có bị lộ ở Frontend không?** | **PASS** | Quét toàn bộ file `.js`, `.html`, `.css` trong `client/dist/` tìm `SEPAY_WEBHOOK_SECRET`, `SEPAY_API_TOKEN`, `whsec` $\rightarrow$ **0 kết quả**. Kiểm tra `GET /api/v1/payments/config` $\rightarrow$ chỉ trả thông tin hiển thị ngân hàng, không chứa secret. |
| `SEC-IT-02` | Integration Test | **Webhook có bắt buộc xác thực không?** | **PASS** | Gửi `POST /api/v1/payments/sepay/webhook` không có header chữ ký $\rightarrow$ Bị chặn với **`HTTP 401`** (`"Thiếu thông tin xác thực Webhook (X-SePay-Signature hoặc Authorization)"`). |
| `SEC-IT-03` | Integration Test | **Có thể giả mạo chữ ký Webhook hoặc sửa số tiền trong payload không?** | **PASS** | Ký payload bằng khóa giả `hacker_fake_secret` $\rightarrow$ Bị chặn với **`HTTP 401`** (`"Chữ ký HMAC-SHA256 (X-SePay-Signature) không hợp lệ"`), đồng thời ghi log `webhook_auth_failed`. |
| `SEC-IT-04` | Integration Test | **Có chống tấn công phát lại (Anti-Replay Attack) không?** | **PASS** | Ký payload bằng đúng khóa thật `whsec` nhưng `X-SePay-Timestamp` lùi 1 giờ trước (`now - 3600s`) $\rightarrow$ Bị chặn với **`HTTP 401`** (`"Webhook timestamp đã hết hạn hoặc lệch quá 300s (Anti-Replay Protection)"`). |
| `SEC-IT-05` | Integration Test | **User thường có thể tự gọi API để đánh dấu đơn hàng là `PAID` hoặc xem giao dịch Admin không?** | **PASS** | Dùng JWT của User thường gọi `POST /api/v1/payments/admin/transactions/1/resolve` $\rightarrow$ **`HTTP 403`**; gọi `PUT /api/v1/admin/orders/{id}/status` $\rightarrow$ **`HTTP 403`**; gọi `GET /api/v1/payments/admin/transactions` $\rightarrow$ **`HTTP 403`**. Frontend không có bất kỳ API nào cho phép khách tự set `PAID`. |
| `SEC-IT-06` | Integration Test | **Khách hàng có thể tự bấm hủy đơn hàng sau khi đơn đã thanh toán (`PAID`) không?** | **PASS** | Gọi `PUT /api/v1/orders/106/cancel` sau khi đơn `#106` đã `paid` $\rightarrow$ Bị chặn với **`HTTP 400`** (`"Đơn hàng đã ghi nhận thanh toán qua SePay không thể tự hủy trực tiếp..."`). |

---

## 3. KIỂM TRA GIAO DỊCH (TRANSACTION SCENARIOS AUDIT)

Toàn bộ 10 kịch bản giao dịch bắt buộc (bao gồm kiểm thử bất đồng bộ và đa luồng đồng thời) đã được thực thi trực tiếp qua endpoint Webhook:

| Mã Test | Cấp độ | Kịch bản giao dịch | Trạng thái | Bằng chứng thực thi trên hệ thống |
| :--- | :---: | :--- | :---: | :--- |
| `TX-SB-01` | Sandbox Test | **1. Đúng số tiền** (Exact Amount) | **PASS** | Đơn `#106` (`DH000106`), cần `3,790,000đ`, nhận `3,790,000đ` (`sepayId=8645688`) $\rightarrow$ `paymentStatus='paid'`, `verificationStatus='matched_paid'`, trạng thái đơn tự động chuyển từ `'pending'` sang `'processing'`. |
| `TX-SB-02` | Sandbox Test | **2. Thiếu tiền** (Underpayment) | **PASS** | Đơn `#107` (`DH000107`), cần `3,790,000đ`, nhận `500,000đ` (`sepayId=8645698`) $\rightarrow$ `paymentStatus='partially_paid'`, `remainingAmount=3,290,000đ`, đơn giữ nguyên `'pending'`, **tuyệt đối không đánh dấu PAID**. |
| `TX-SB-03` | Sandbox Test | **3. Thừa tiền** (Overpayment) | **PASS** | Đơn `#108` (`DH000108`), cần `3,790,000đ`, nhận `3,990,000đ` (`sepayId=8645708`, thừa `200,000đ`) $\rightarrow$ `verificationStatus='overpaid_review'`, `paymentStatus='review_required'` để Admin kiểm tra hoàn tiền thừa. |
| `TX-SB-04` | Sandbox Test | **4. Sai nội dung chuyển khoản** (Wrong transfer content) | **PASS** | Giao dịch `sepayId=8645718` (`15,000,000đ`), nội dung `"CHUYEN KHOAN MUA HANG KHONG GHI MA DON"` $\rightarrow$ Lưu vào bảng giao dịch với `verificationStatus='unmatched_order'`, `orderId=None`, **không tự ý gán bừa vào đơn hàng nào**. |
| `TX-SB-05` | Sandbox Test | **5. Giao dịch không tồn tại đơn hàng** (Non-existent Order `DH999999`) | **PASS** | Giao dịch `sepayId=8645728` (`12,000,000đ`), nội dung `"THANHTOAN DH999999"` $\rightarrow$ Bóc tách mã `DH999999`, tra cứu không có đơn `#999999` $\rightarrow$ Lưu `verificationStatus='unmatched_order'`, hệ thống xử lý an toàn `HTTP 200`. |
| `TX-SB-06` | Sandbox Test | **6. Sai tài khoản nhận** (Wrong receiving account) | **PASS** | Giao dịch `sepayId=8645738` gửi vào STK `111122223333` (khác `035*****308`) $\rightarrow$ Lưu `verificationStatus='account_mismatch'`, từ chối cộng tiền vào đơn hàng `#107`. |
| `TX-SB-07` | Sandbox Test | **7. Đơn hàng đã hủy** (Cancelled Order) | **PASS** | Đơn `#109` (`DH000109`) đã bị hủy (`status='cancelled'`), sau đó nhận webhook chuyển khoản đủ tiền (`sepayId=8645748`) $\rightarrow$ Ghi nhận `verificationStatus='cancelled_order_review'`, `paymentStatus='review_required'`, **không tự động khôi phục đơn đã hủy**. |
| `TX-SB-08` | Sandbox Test | **8. Giao dịch trùng & Webhook gửi nhiều lần** (Duplicate & Retry) | **PASS** | Gửi lặp lại 3 lần liên tiếp cùng gói tin `sepayId=8645688` vào đơn `#106` $\rightarrow$ Cả 3 lần đều trả về `HTTP 200 {"duplicate": true}`, tổng tiền đã thanh toán giữ nguyên `3,790,000đ`, số bản ghi giao dịch của đơn vẫn là `1`. |
| `TX-SB-09` | Sandbox Test | **9. Webhook gửi đồng thời cùng mã giao dịch** (10 Concurrent Threads Burst) | **PASS** | Dùng `ThreadPoolExecutor(max_workers=10)` bắn đồng thời 10 request cùng `sepayId=8645768` ở cùng 1 mili-giây vào đơn `#110` $\rightarrow$ Khóa `asyncio.Lock()` đảm bảo đúng **1 luồng xử lý gốc** và **9 luồng bị chặn `duplicate=True`**. `paidAmount` đúng bằng `3,790,000đ` (không bị nhân 10 lần). |
| `TX-SB-10` | Sandbox Test | **10. Hai giao dịch thanh toán bù tiền gửi đồng thời** (Concurrent Partial Payments) | **PASS** | Đơn `#111` (`3,790,000đ`) nhận đồng thời 2 webhook song song: Luồng 1 chuyển `1,000,000đ` (`sepayId=8645779`) và Luồng 2 chuyển `2,790,000đ` (`sepayId=8645780`) $\rightarrow$ Cộng dồn chính xác `3,790,000đ`, chuyển `paymentStatus='paid'` và lưu đủ 2 giao dịch. |

---

## 4. KIỂM TRA GIAO DIỆN & ẢNH QR TĨNH (UI & STATIC QR AUDIT)

| Mã Test | Cấp độ | Hạng mục kiểm tra giao diện | Trạng thái | Bằng chứng kiểm chứng |
| :--- | :---: | :--- | :---: | :--- |
| `UI-IT-01` | Integration Test | **Ảnh QR hiện tại có còn nguyên vẹn 100% không?** | **PASS** | Mã băm nhị phân **SHA-256** của file [`client/public/sepay-bank-qr.png`](file:///d:/HK2-N4_2026/C%C3%B4ng%20ngh%E1%BB%87%20m%E1%BB%9Bi%20trong%20ph%C3%A1t%20tri%E1%BB%83n%20%E1%BB%A9ng%20d%E1%BB%A5ng%20CNTT/LaptopAI/client/public/sepay-bank-qr.png), [`client/src/assets/images/sepay_bank_qr.png`](file:///d:/HK2-N4_2026/C%C3%B4ng%20ngh%E1%BB%87%20m%E1%BB%9Bi%20trong%20ph%C3%A1t%20tri%E1%BB%83n%20%E1%BB%A9ng%20d%E1%BB%A5ng%20CNTT/LaptopAI/client/src/assets/images/sepay_bank_qr.png) và ảnh tải trực tiếp qua HTTP `GET http://localhost:8080/sepay-bank-qr.png` đều đạt `74d426c9b0cba0f2...` (**46,263 bytes**), trùng khớp 100% tới từng byte với ảnh gốc người dùng cung cấp (`VU HAI DANG` - `035*****308` - `Ngân hàng TMCP Quân đội`). |
| `UI-IT-02` | Integration Test | **Số tiền, Mã chuyển khoản (`DH000107`), Nội dung (`THANHTOAN DH000107`), Tự động cập nhật (Polling 3s), Tải lại trang (Reload Persistence) & Xử lý lỗi mạng** | **PASS** | Kiểm thử qua Nginx `:8080` (`GET /api/v1/payments/orders/107/info`) trả về đúng `paymentCode="DH000107"`, `transferContent="THANHTOAN DH000107"`, `requiredAmount=3790000`, `paidAmount=500000`, `remainingAmount=3290000`. Khi tải lại trang hoặc mở lại modal từ `OrderHistory.jsx`, [`VietQRModal.jsx`](file:///d:/HK2-N4_2026/C%C3%B4ng%20ngh%E1%BB%87%20m%E1%BB%9Bi%20trong%20ph%C3%A1t%20tri%E1%BB%83n%20%E1%BB%A9ng%20d%E1%BB%A5ng%20CNTT/LaptopAI/client/src/components/VietQRModal/VietQRModal.jsx) khôi phục nguyên vẹn số tiền đã nhận/còn thiếu từ Backend, tự động polling mỗi 3 giây và hiển thị cảnh báo mất kết nối (`pollError`) kèm nút *"Kiểm tra ngay"* nếu Backend gián đoạn. |

---

## 5. KIỂM TRA DỮ LIỆU (4-WAY DATA INTEGRITY CROSS-CHECK)

Chúng tôi đã thực hiện đối chiếu chéo 4 nguồn dữ liệu độc lập cho cùng một giao dịch thanh toán (`sepayId = 8645688` trên Đơn hàng `#106`):

1. **SePay Transaction Record** (`GET /api/v1/payments/admin/transactions`)
2. **Order Payment Info & Transaction List** (`GET /api/v1/payments/orders/106/info`)
3. **Customer Order Entity** (`GET /api/v1/orders/my`)
4. **Immutable Payment Audit Log** (`GET /api/v1/payments/admin/audit-logs`)

| Trường dữ liệu đối chiếu | SePay Transaction (`admin/transactions`) | Payment Info (`payments/orders/106/info`) | Order Entity (`orders/my`) | Payment Audit Log (`admin/audit-logs`) | Kết luận |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **Mã giao dịch SePay (`sepayId`)** | `8645688` | `8645688` | *(Liên kết qua bảng `sepay_transactions`)* | `8645688` (`auditLogId = #25`) | **KHỚP 100%** |
| **Mã đơn hàng (`orderId` / `paymentCode`)** | `106` / `DH000106` | `106` / `DH000106` | `106` / `DH000106` | `106` | **KHỚP 100%** |
| **Số tiền (`amount`)** | `3,790,000đ` | `required: 3,790,000đ`<br>`paid: 3,790,000đ`<br>`remaining: 0đ` | `totalPrice: 3,790,000đ`<br>`paidAmount: 3,790,000đ` | `transferAmount: 3,790,000đ`<br>`cumulativePaidAmount: 3,790,000đ` | **KHỚP 100%** |
| **Trạng thái (`status`)** | `matched_paid` | `paymentStatus: "paid"`<br>`orderStatus: "processing"` | `paymentStatus: "paid"`<br>`status: "processing"` | `eventType: "webhook_matched_paid"` | **KHỚP 100%** |

---

## 6. KIỂM TRA VẬN HÀNH (OPERATIONAL READINESS AUDIT)

| Mã Test | Cấp độ | Hạng mục vận hành | Trạng thái | Bằng chứng thực thi |
| :--- | :---: | :--- | :---: | :--- |
| `OP-IT-01` | Integration Test | **Backend khởi động bình thường** | **PASS** | Container `laptopai-backend-1` khởi động sạch sẽ; `GET http://localhost:5000/api/health` trả về `HTTP 200 {"status": "ok"}`. |
| `OP-IT-02` | Integration Test | **Database Migration chạy được trên PostgreSQL** | **PASS** | Kiểm tra trực tiếp trong container `laptopai-postgres-1` (`psql -U techshop -d techshop`) xác nhận đủ 3 bảng: `orders` (đã thêm cột `payment_code`, `payment_status`, `paid_amount`, `paid_at`), `sepay_transactions` (có constraint `UNIQUE(sepay_id)`), và `payment_audit_logs`. |
| `OP-IT-03` | Integration Test | **Webhook Endpoint truy cập được (bao gồm cả Root URL qua Nginx)** | **PASS** | Đã kiểm chứng cả `POST /api/v1/payments/sepay/webhook`, `POST /api/payments/sepay/webhook` và `POST http://localhost:8080/` (dành cho cấu hình root ngrok URL như `https://cornea-wiry-occultist.ngrok-free.dev`). Trong test `OP-IT-03`, gửi gói tin `application/x-www-form-urlencoded` bù `3,290,000đ` vào `POST http://localhost:8080/` đã cập nhật đơn `#107` từ `partially_paid` lên `paid` (`HTTP 200`). |
| `OP-IT-04` | Integration Test | **Logging, Đối soát (Reconciliation) & Retry an toàn** | **PASS** | `POST /api/v1/payments/admin/reconcile` trả về `HTTP 200` thống kê toàn bộ giao dịch (`totalTransactions=19`, `matchedPaid=7`, tách rõ `unmatchedOrderCount`, `amountMismatchCount`, `cancelledOrderReviewCount`). Mọi thao tác webhook và xử lý thủ công của Admin đều lưu nhật ký bất biến kèm lý do vào `payment_audit_logs`. |

---

## 7. CÁC HẠNG MỤC CHƯA THỰC HIỆN / BỊ CHẶN (NOT TESTED & BLOCKED)

Theo đúng chuẩn mực trung thực của Chuyên gia Kiểm thử Độc lập:

1. **`[REAL-BANK-01]` — Real Bank Transaction Test (Kiểm thử chuyển khoản tiền thật qua Ngân hàng MB Bank): `NOT TESTED`**
   - **Lý do:** Tuân thủ tuyệt đối chỉ thị của Người quản lý trong đề bài: *"Không tự thực hiện giao dịch tiền thật khi chưa có sự đồng ý của người quản lý"*.
   - **Hướng dẫn nghiệm thu khi Người quản lý cho phép:** Mở trang Đặt hàng trên `http://localhost:8080`, tạo 1 đơn hàng chuyển khoản giá trị nhỏ (hoặc dùng đơn hiện có), dùng App Ngân hàng quét mã QR tĩnh của chủ tài khoản `VU HAI DANG` (`035*****308`), nhập đúng nội dung `THANHTOAN DHxxxxxx` và chuyển khoản.

2. **`[PROD-VERIFY-01]` — Production Verification (Xác minh HTTPS Production & Kết nối trực tiếp SePay Cloud API): `BLOCKED`**
   - **Lý do:** Hệ thống hiện đang chạy trong môi trường Docker cục bộ (`SEPAY_MODE=sandbox`, `SEPAY_WEBHOOK_SECRET=whsec`, `SEPAY_API_TOKEN=""`). Để SePay Cloud gửi webhook thật từ Internet vào máy chủ và để tính năng đối soát tự động kéo danh sách giao dịch từ `https://userapi.sepay.vn/v2/transactions`, cần có tunnel/domain HTTPS đang mở và `SEPAY_API_TOKEN` thật.

---

## 8. KẾT LUẬN CUỐI CÙNG VỀ ĐIỀU KIỆN TRIỂN KHAI PRODUCTION

> ### KẾT LUẬN: **ĐỦ ĐIỀU KIỆN KỸ THUẬT ĐỂ TRIỂN KHAI PRODUCTION (CONDITIONAL GO-LIVE READY)**

1. **Về mặt Kiến trúc, Mã nguồn, Bảo mật, Giao diện và Cơ sở dữ liệu:**
   - Hệ thống đã đạt **28/28 kịch bản kiểm thử kỹ thuật (`100% PASS`, `0 FAIL`)** ở cả 3 cấp độ **Unit Test**, **Integration Test** và **Sandbox Test**.
   - Ảnh QR tĩnh hiện có (`VU HAI DANG` – `035*****308` – MB Bank) được giữ nguyên vẹn 100% từng byte.
   - Đã trang bị đầy đủ cơ chế xác thực chữ ký HMAC-SHA256, chống tấn công phát lại (Anti-Replay 300s), chống trùng giao dịch (Idempotency & Async Lock chống Race Condition 10 luồng song song), chặn khách tự đánh dấu PAID, chặn khách tự hủy đơn đã thanh toán, và trang quản trị đối soát + nhật ký kiểm toán đầy đủ.

2. **3 Bước Cấu hình Môi trường Bắt buộc Trước khi Mở Giao dịch Tiền thật (Go-Live Checklist cho Người quản lý):**
   - **Bước 1:** Cập nhật biến môi trường `SEPAY_WEBHOOK_SECRET` trong `docker-compose.yml` (hoặc `.env` Production) khớp với chuỗi Secret Key đã cấu hình trên trang quản trị SePay (`my.sepay.vn`) và đổi `SEPAY_MODE=production`.
   - **Bước 2:** Cung cấp `SEPAY_API_TOKEN` thật từ SePay Dashboard vào biến môi trường backend để kích hoạt tính năng đồng bộ chủ động từ `https://userapi.sepay.vn/v2/transactions`.
   - **Bước 3:** Đảm bảo đường hầm HTTPS (ví dụ `ngrok http 8080` với domain `https://cornea-wiry-occultist.ngrok-free.dev` hoặc tên miền Production có SSL hợp lệ) đang trỏ vào cổng `8080` của hệ thống, sau đó thực hiện **1 giao dịch chuyển khoản tiền thật (Real Bank Transaction Test)** để hoàn tất bước nghiệm thu cuối cùng.
