# HƯỚNG DẪN VẬN HÀNH & KIỂM TRA WEBHOOK SEPAY (`SEPAY_WEBHOOK_GUIDE.md`)

Tài liệu này được thiết kế khớp **100% với 5 ảnh cấu hình SePay thực tế** bạn đã cung cấp.

---

## 1. Đối chiếu Cấu hình Hiện tại trên SePay Dashboard của Bạn

Dựa trên các màn hình cấu hình bạn đã thiết lập trên SePay:

1. **Ảnh QR Ngân hàng Hiện có (`/sepay-bank-qr.png`):**
   - **Ngân hàng:** Ngân hàng TMCP Quân đội (`MB Bank`)
   - **Chủ tài khoản:** `VU HAI DANG`
   - **Số tài khoản:** `035*****308`
   - **Loại QR:** QR Tĩnh (Static VietQR Napas 247). Hệ thống đã giữ nguyên 100% ảnh QR gốc này trong `VietQRModal.jsx` và cấp mã thanh toán riêng cho từng đơn hàng theo tiền tố `DH`.
2. **Bước 1 — Cơ bản:**
   - **Tên webhook:** `xác thực thanh toán`
   - **URL nhận webhook:**
     - Nếu ngrok của bạn đang trỏ tới cổng `8080` hoặc `5000`:
       - Đường dẫn chuẩn khuyến nghị: `https://cornea-wiry-occultist.ngrok-free.dev/api/v1/payments/sepay/webhook`
       - **Đặc biệt:** Hệ thống cũng đã cấu hình bắt Webhook ngay tại đường dẫn gốc `https://cornea-wiry-occultist.ngrok-free.dev` (và `/webhook`, `/sepay/webhook`) để dù bạn để nguyên URL gốc trên SePay như trong Ảnh 5 thì Backend vẫn nhận và xử lý chính xác 100%!
   - **Loại giao dịch:** `Tất cả` (Backend tự động lọc và chỉ xác nhận thanh toán khi `transferType == "in"`).
   - **Định dạng dữ liệu:** Hỗ trợ đồng thời cả **`Form (URL-encoded) — application/x-www-form-urlencoded`** (đang chọn trong Ảnh 5) VÀ **`JSON — application/json`**.
3. **Bước 2 — Tài khoản & Bộ lọc:**
   - **Dùng để xác thực thanh toán:** Bật.
   - **Chỉ gửi khi có mã thanh toán:** Bật.
   - **Lọc theo mã thanh toán:** Tiền tố **`DH`** (Backend đã được đồng bộ sinh mã `DH000001`, `DH000002`... và hướng dẫn khách nhập nội dung chuyển khoản `THANHTOAN DH000001`).
4. **Bước 3 — Bảo mật:**
   - **Phương thức xác thực:** **`HMAC-SHA256`**
   - **Secret Key:** `whsec` (Đã được cấu hình trong `SEPAY_WEBHOOK_SECRET` ở phía Backend).
   - Cơ chế kiểm tra trên Backend:
     ```python
     signed_payload = f"{timestamp}.{raw_body}".encode("utf-8")
     expected = "sha256=" + hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
     hmac.compare_digest(signature, expected)
     ```

---

## 2. Cách Gửi Thử Webhook Bằng cURL Để Kiểm Tra Nhanh

Bạn có thể mở PowerShell hoặc Terminal và chạy lệnh sau để mô phỏng một request Webhook có chữ ký `HMAC-SHA256` giống hệt máy chủ SePay gửi về:

```bash
python test_sepay_integration.py
```

Hoặc kiểm tra trên giao diện Quản trị viên:
1. Đăng nhập tài khoản Admin (`admin@techshop.vn` / `Admin@123`).
2. Truy cập **`Quản trị Admin` $\rightarrow$ `Đơn đặt hàng` (`/admin/orders`)**.
3. Chuyển sang tab **`Giao dịch SePay & Đối soát`** hoặc **`Nhật ký Webhook & Kiểm toán`** để xem chi tiết từng giao dịch, trạng thái đối soát và Raw Payload JSON.
