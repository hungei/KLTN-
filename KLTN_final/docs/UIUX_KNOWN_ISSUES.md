# BÁO CÁO CÁC ĐIỂM LƯU Ý KỸ THUẬT & QUẢN TRỊ RỦI RO (UIUX_KNOWN_ISSUES.md)

> **Tài liệu quản lý rủi ro và các điểm lưu ý kỹ thuật (Technical Notes & Known Constraints)**  
> **Dự án:** LaptopAI — Nền tảng Thương mại Điện tử Laptop & Linh kiện Máy tính  
> **Cập nhật:** 2026-11-21  

---

## 1. CÁC ĐIỂM LƯU Ý KỸ THUẬT KHI VẬN HÀNH (TECHNICAL OPERATIONAL NOTES)

### 1.1 Cơ chế Đồng bộ Theme Hệ thống (System Theme Listener)
* **Mô tả:** Khi người dùng chọn chế độ `Hệ thống` (System Mode), giao diện sử dụng `window.matchMedia('(prefers-color-scheme: dark)')` để tự động đổi màu theo hệ điều hành Windows/macOS/iOS/Android.
* **Lưu ý:** Trên một số trình duyệt nhân Chromium phiên bản cũ, sự kiện `change` trên `MediaQueryList` có thể yêu cầu reload trang nếu trình duyệt bị khóa quyền truy cập hệ thống. Mã nguồn đã được cấu hình dự phòng kiểm tra cả `addEventListener` lẫn `addListener` để tương thích ngược 100%.

### 1.2 Dải Băng chuyền 3D Marquee Toàn màn hình (`w-screen`)
* **Mô tả:** Component `TechMarqueeBanner.jsx` sử dụng CSS Perspective `1200px` và góc nghiêng 3D `rotateX(5.5deg)` để tạo hiệu ứng showroom sâu cuốn hút.
* **Tối ưu di động:** Trên màn hình hẹp (< 768px), thuộc tính transform góc nghiêng 3D được tự động tắt (chuyển về phẳng `transform: none`) thông qua Media Query trong `main.css` nhằm ngăn hiện tượng giật khung hình (frame drop) trên các dòng chip đồ họa di động tầm trung.

### 1.3 Hiệu ứng Nền Vi mạch Tương tác Toàn cục (`TechInteractiveCanvas.jsx`)
* **Mô tả:** Canvas 2D chạy vòng lặp `requestAnimationFrame` vẽ vi mạch điện tử và các xung lượng từ con trỏ chuột.
* **Bảo vệ tài nguyên:** Để tránh tiêu hao pin của người dùng trên laptop hoặc di động, vòng lặp tự động tối ưu hóa số lượng node vẽ khi phát hiện cửa sổ bị ẩn (`document.hidden`), và tự động thích ứng với tỉ lệ DPI màn hình (`window.devicePixelRatio`).

### 1.4 Giới hạn Thời gian Thanh toán VietQR (3-Minute TTL)
* **Mô tả:** Mã VietQR thanh toán tự động có hiệu lực trong 3 phút (180 giây) chuẩn bảo mật ngân hàng để tránh trùng lặp giao dịch.
* **Trải nghiệm:** Khi đồng hồ đếm ngược dưới 45 giây, giao diện hiển thị hiệu ứng viền cảnh báo màu hổ phách (Amber). Khi hết 3 phút, nút "Tạo lại mã QR mới" xuất hiện để người dùng lấy mã mới mà không cần phải thực hiện lại toàn bộ quy trình đặt hàng.

---

## 2. HƯỚNG DẪN BẢO TRÌ & NÂNG CẤP TRONG TƯƠNG LAI

1. **Thêm bảng dữ liệu mới:** Khi thêm bảng mới vào cơ sở dữ liệu PostgreSQL, cập nhật danh sách bảng trong `server/app/main.py` tại endpoint `/api/database/all` và `client/src/pages/Admin/ManageDatabase.jsx` để bảng tự động hiển thị trong công cụ giám sát CSDL.
2. **Thêm linh kiện mới cho PC 3D Builder:** Khi bổ sung loại linh kiện mới (ví dụ: card âm thanh Soundcard hay quạt tản nhiệt Case Fan), khai báo thêm vào mảng `STEP_CONFIG` trong `PCBuilder.jsx` và cập nhật hàm tương thích `checkBuilderCompatibility` tương ứng.
