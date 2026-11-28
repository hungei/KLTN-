# 📑 TÀI LIỆU ĐẶC TẢ USE CASE CHI TIẾT HỆ THỐNG LAPTOPAI (TECHSHOP)

> **Môn học:** Công nghệ mới trong phát triển ứng dụng CNTT  
> **Dự án:** Hệ thống Website Thương Mại Điện Tử Chuyên Sâu Máy Tính & AI PC Builder (LaptopAI)  
> **Thư mục lưu trữ:** `/docs/DAC_TA_USE_CASE.md`  
> **Phiên bản:** 2.0 (Cập nhật chuẩn hóa đơn điện tử Nghị định 123 & Thanh toán VietQR)  
> **Ngày lập:** 2026-10-28  

---

## 📑 MỤC LỤC TÀI LIỆU

1. [Quy chuẩn mẫu cấu trúc đặc tả Use Case](#1-quy-chuẩn-mẫu-cấu-trúc-đặc-tả-use-case)
2. [Danh sách mã Use Case đặc tả chi tiết](#2-danh-sách-mã-use-case-đặc-tả-chi-tiết)
3. [Phân hệ 1: Xác thực & Tài khoản](#3-phân-hệ-1-xác-thực--tài-khoản)
   - [UC-AUTH-01: Đăng ký tài khoản mới](#uc-auth-01-đăng-ký-tài-khoản-mới)
   - [UC-AUTH-02: Đăng nhập hệ thống & Cấp phát JWT](#uc-auth-02-đăng-nhập-hệ-thống--cấp-phát-jwt)
   - [UC-AUTH-03: Cập nhật hồ sơ cá nhân & Đổi mật khẩu](#uc-auth-03-cập-nhật-hồ-sơ-cá-nhân--đổi-mật-khẩu)
4. [Phân hệ 2: Danh mục & Tìm kiếm Sản phẩm](#4-phân-hệ-2-danh-mục--tìm-kiếm-sản-phẩm)
   - [UC-PROD-01: Tìm kiếm & Lọc sản phẩm nâng cao](#uc-prod-01-tìm-kiếm--lọc-sản-phẩm-nâng-cao)
   - [UC-PROD-02: Xem chi tiết sản phẩm, Thông số & Trả góp 0%](#uc-prod-02-xem-chi-tiết-sản-phẩm-thông-số--trả-góp-0)
   - [UC-PROD-03: So sánh thông số kỹ thuật sản phẩm](#uc-prod-03-so-sánh-thông-số-kỹ-thuật-sản-phẩm)
   - [UC-PROD-04: Đánh giá & Chấm sao sản phẩm (Review)](#uc-prod-04-đánh-giá--chấm-sao-sản-phẩm-review)
5. [Phân hệ 3: Xây dựng Cấu hình PC & Tương thích Phần cứng](#5-phân-hệ-3-xây-dựng-cấu-hình-pc--tương-thích-phần-cứng)
   - [UC-BLD-01: Chọn linh kiện & Kiểm tra tương thích phần cứng (PC Builder)](#uc-bld-01-chọn-linh-kiện--kiểm-tra-tương-thích-phần-cứng-pc-builder)
   - [UC-BLD-02: Tự động gợi ý cấu hình PC theo ngân sách](#uc-bld-02-tự-động-gợi-ý-cấu-hình-pc-theo-ngân-sách)
6. [Phân hệ 4: Giỏ hàng & Khuyến mãi](#6-phân-hệ-4-giỏ-hàng--khuyến-mãi)
   - [UC-CART-01: Quản lý giỏ hàng & Áp dụng Coupon / Đổi điểm](#uc-cart-01-quản-lý-giỏ-hàng--áp-dụng-coupon--đổi-điểm)
7. [Phân hệ 5: Đặt hàng, Thanh toán Đa kênh & In Hóa đơn VAT (Trọng tâm)](#7-phân-hệ-5-đặt-hàng-thanh-toán-đa-kênh--in-hóa-đơn-vat-trọng-tâm)
   - [UC-ORD-01: Đặt hàng, Thanh toán đa kênh (VietQR/COD) & In Hóa đơn VAT điện tử](#uc-ord-01-đặt-hàng-thanh-toán-đa-kênh-vietqrcod--in-hóa-đơn-vat-điện-tử)
   - [UC-ORD-02: Theo dõi lịch sử đơn hàng, Tiến độ giao & In lại hóa đơn](#uc-ord-02-theo-dõi-lịch-sử-đơn-hàng-tiến-độ-giao--in-lại-hóa-đơn)
   - [UC-ORD-03: Hủy đơn hàng đang chờ xử lý](#uc-ord-03-hủy-đơn-hàng-đang-chờ-xử-lý)
8. [Phân hệ 6: Bảo hành Điện tử & Hỗ trợ](#8-phân-hệ-6-bảo-hành-điện-tử--hỗ-trợ)
   - [UC-WAR-01: Tra cứu thời hạn bảo hành điện tử theo SĐT / Mã đơn](#uc-war-01-tra-cứu-thời-hạn-bảo-hành-điện-tử-theo-sđt--mã-đơn)
   - [UC-WAR-02: Gửi ticket khiếu nại / Yêu cầu hỗ trợ kỹ thuật](#uc-war-02-gửi-ticket-khiếu-nại--yêu-cầu-hỗ-trợ-kỹ-thuật)
9. [Phân hệ 7: Trợ lý AI Chatbot Tư vấn & RAG Engine](#9-phân-hệ-7-trợ-lý-ai-chatbot-tư-vấn--rag-engine)
   - [UC-AI-01: Tư vấn cấu hình máy tính & Hỏi đáp kho hàng qua Chatbot AI](#uc-ai-01-tư-vấn-cấu-hình-máy-tính--hỏi-đáp-kho-hàng-qua-chatbot-ai)
10. [Phân hệ 8: Quản trị Hệ thống (Admin)](#10-phân-hệ-8-quản-trị-hệ-thống-admin)
   - [UC-ADM-01: Quản lý kho hàng & Thông tin sản phẩm](#uc-adm-01-quản-lý-kho-hàng--thông-tin-sản-phẩm)
   - [UC-ADM-02: Quản lý đơn hàng, Chuyển trạng thái & In phiếu xuất kho](#uc-adm-02-quản-lý-đơn-hàng-chuyển-trạng-thái--in-phiếu-xuất-kho)
   - [UC-ADM-03: Cấu hình mã giảm giá (Coupons) & Khuyến mãi](#uc-adm-03-cấu-hình-mã-giảm-giá-coupons--khuyến-mãi)
   - [UC-ADM-04: Báo cáo thống kê doanh thu, Danh mục & Top khách hàng](#uc-adm-04-báo-cáo-thống-kê-doanh-thu-danh-mục--top-khách-hàng)

---

## 1. QUY CHUẨN MẪU CẤU TRÚC ĐẶC TẢ USE CASE

Mỗi tài liệu đặc tả Use Case tuân thủ tiêu chuẩn công nghệ phần mềm quốc tế (IEEE 830 / RUP):
1. **Mã UC & Tên Use Case**: Định danh duy nhất và tên hành động có ý nghĩa.
2. **Tác nhân chính (Primary Actor)**: Đối tượng kích hoạt Use Case.
3. **Tác nhân phụ / Hệ thống ngoài (Secondary Actors)**: Bên thứ ba hoặc dịch vụ hệ thống hỗ trợ.
4. **Mục đích (Purpose / Summary)**: Mục tiêu kinh doanh mà Use Case mang lại.
5. **Tiền điều kiện (Preconditions)**: Các điều kiện hệ thống bắt buộc phải thỏa mãn trước khi bắt đầu.
6. **Hậu điều kiện (Postconditions)**: Trạng thái của hệ thống sau khi Use Case kết thúc thành công.
7. **Luồng sự kiện chính (Basic Flow / Happy Path)**: Kịch bản từng bước từ lúc bắt đầu đến kết thúc thuận lợi.
8. **Luồng sự kiện rẽ nhánh (Alternative Flows)**: Các kịch bản phụ hợp lệ.
9. **Luồng ngoại lệ (Exception Flows)**: Cách hệ thống xử lý khi xảy ra lỗi dữ liệu, lỗi mạng, hoặc vi phạm nghiệp vụ.
10. **Quy tắc nghiệp vụ liên quan (Business Rules - BR)**: Các ràng buộc nghiệp vụ cần tuân thủ.
11. **Giao diện & Thành phần kỹ thuật liên quan (Technical & UI Elements)**: Endpoint API, Component React, File mã nguồn.

---

## 2. DANH SÁCH MÃ USE CASE ĐẶC TẢ CHI TIẾT

| Mã Use Case | Tên Use Case | Phân hệ | Mức độ ưu tiên |
| :--- | :--- | :--- | :---: |
| **UC-AUTH-01** | Đăng ký tài khoản mới | Xác thực | Cao |
| **UC-AUTH-02** | Đăng nhập hệ thống & Cấp phát JWT | Xác thực | Bắt buộc |
| **UC-AUTH-03** | Cập nhật hồ sơ & Đổi mật khẩu | Tài khoản | Trung bình |
| **UC-PROD-01** | Tìm kiếm & Lọc sản phẩm nâng cao | Danh mục | Bắt buộc |
| **UC-PROD-02** | Xem chi tiết, Thông số & Trả góp 0% | Danh mục | Bắt buộc |
| **UC-PROD-03** | So sánh thông số kỹ thuật song song | Danh mục | Trung bình |
| **UC-PROD-04** | Đánh giá & Chấm sao sản phẩm | Đánh giá | Trung bình |
| **UC-BLD-01** | Chọn linh kiện & Kiểm tra tương thích PC | PC Builder | Rất cao |
| **UC-BLD-02** | Gợi ý cấu hình PC theo ngân sách | PC Builder | Cao |
| **UC-CART-01** | Quản lý giỏ hàng & Áp dụng Coupon / Điểm | Giỏ hàng | Bắt buộc |
| **UC-ORD-01** | **Đặt hàng, Thanh toán đa kênh & In Hóa đơn VAT** | **Thanh toán & Hóa đơn** | **Cốt lõi / Cao nhất** |
| **UC-ORD-02** | **Xem & In lại Hóa đơn VAT từ Lịch sử Đơn hàng** | **Thanh toán & Hóa đơn** | **Cao** |
| **UC-ORD-03** | Hủy đơn hàng đang chờ xử lý | Đơn hàng | Trung bình |
| **UC-WAR-01** | Tra cứu bảo hành điện tử qua SĐT / Mã đơn | Bảo hành | Cao |
| **UC-WAR-02** | Gửi ticket yêu cầu bảo hành / Hỗ trợ | Hỗ trợ | Trung bình |
| **UC-AI-01** | Tư vấn cấu hình & Kho hàng qua Chatbot AI RAG | AI Assistant | Cao |
| **UC-ADM-01** | Quản lý kho hàng & Sản phẩm | Quản trị | Bắt buộc |
| **UC-ADM-02** | **Quản lý đơn hàng, Đổi trạng thái & In phiếu xuất kho** | **Quản trị** | **Bắt buộc** |
| **UC-ADM-03** | Cấu hình mã giảm giá (Coupons) | Quản trị | Cao |
| **UC-ADM-04** | Báo cáo thống kê doanh thu & Phân tích | Quản trị | Cao |

---

## 3. PHÂN HỆ 1: XÁC THỰC & TÀI KHOẢN

### UC-AUTH-01: Đăng ký tài khoản mới

- **Mã UC:** `UC-AUTH-01`
- **Tác nhân chính:** Khách vãng lai (`Guest`).
- **Mục đích:** Tạo một tài khoản thành viên mới trong hệ thống LAPTOPAI để mua sắm, tích điểm thưởng và theo dõi đơn hàng.
- **Tiền điều kiện:** Người dùng chưa đăng nhập hệ thống và đang mở form Đăng ký (`/register`).
- **Hậu điều kiện:** Một tài khoản người dùng mới được lưu vào CSDL (`users`), mật khẩu được băm an toàn, cấp bậc thành viên khởi tạo là `Đồng` (Bronze) với 0 điểm thưởng.
- **Luồng sự kiện chính (Basic Flow):**
  1. Người dùng bấm nút **Đăng ký** trên thanh điều hướng Header.
  2. Hệ thống hiển thị form đăng ký gồm: Tên đăng nhập (Username), Họ và tên, Email, Số điện thoại, Mật khẩu, Xác nhận mật khẩu.
  3. Người dùng nhập đầy đủ các trường thông tin và nhấn nút **Đăng ký ngay**.
  4. Hệ thống validate định dạng dữ liệu đầu vào (Email hợp lệ, SĐT từ 9-11 chữ số, Mật khẩu tối thiểu 6 ký tự).
  5. Hệ thống gửi yêu cầu `POST /api/auth/register` xuống Backend.
  6. Backend kiểm tra tính duy nhất của Username và Email trong `data_store`.
  7. Backend băm mật khẩu bằng hàm băm mật mã học (Bcrypt/Passlib), khởi tạo thông tin người dùng mới với `role="user"`.
  8. Hệ thống hiển thị thông báo "Đăng ký tài khoản thành công!" và tự động chuyển hướng người dùng sang trang Đăng nhập (`/login`).
- **Luồng sự kiện rẽ nhánh (Alternative Flows):**
  - **AF 1.1:** Người dùng đã có tài khoản, nhấn liên kết "Đã có tài khoản? Đăng nhập ngay" -> Chuyển sang `/login`.
- **Luồng ngoại lệ (Exception Flows):**
  - **EF 1.1:** Mật khẩu và Xác nhận mật khẩu không trùng khớp -> Hệ thống báo lỗi đỏ: "Mật khẩu xác nhận không khớp".
  - **EF 1.2:** Username hoặc Email đã tồn tại trong hệ thống -> Backend trả về HTTP 400 Bad Request kèm thông báo "Tên người dùng hoặc email đã tồn tại".
- **Quy tắc nghiệp vụ (BR):**
  - **BR-01:** Mật khẩu bắt buộc từ 6 ký tự trở lên.
  - **BR-02:** Email phải có định dạng hợp lệ `user@domain.ext`.
- **Thành phần kỹ thuật liên quan:**
  - Route Backend: `POST /api/auth/register` trong [`server/app/api/routes/auth.py`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/server/app/api/routes/auth.py).
  - Component Frontend: [`client/src/pages/Register.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/pages/Register.jsx).

---

### UC-AUTH-02: Đăng nhập hệ thống & Cấp phát JWT

- **Mã UC:** `UC-AUTH-02`
- **Tác nhân chính:** Khách vãng lai (`Guest`), Khách hàng (`Customer`), Quản trị viên (`Admin`).
- **Mục đích:** Xác thực danh tính người dùng và cấp phát JWT Token lưu vào trình duyệt để thực hiện các thao tác yêu cầu phân quyền.
- **Tiền điều kiện:** Người dùng đã có tài khoản trong hệ thống và truy cập màn hình `/login`.
- **Hậu điều kiện:** Hệ thống lưu JWT Token vào LocalStorage, cập nhật `AuthContext`, hiển thị thông tin Avatar và Menu người dùng trên Header.
- **Luồng sự kiện chính (Basic Flow):**
  1. Người dùng nhập Tên đăng nhập và Mật khẩu, bấm nút **Đăng nhập**.
  2. Frontend gửi request `POST /api/auth/login` với dữ liệu form.
  3. Backend tra cứu người dùng theo username, đối chiếu mật khẩu băm.
  4. Backend sinh mã JWT Token (chứa `sub=user_id`, `role`, thời hạn hết hạn `exp`).
  5. Backend trả về JSON `{ access_token, token_type: "bearer", user: {...} }`.
  6. Frontend lưu token vào LocalStorage, cấu hình Header `Authorization: Bearer <token>` cho toàn bộ Axios request.
  7. Nếu người dùng có `role="admin"`, hệ thống hiển thị tùy chọn truy cập trang Quản trị (`/admin/dashboard`).
  8. Hệ thống hiển thị Toast "Đăng nhập thành công! Chào mừng bạn trở lại." và điều hướng về trang chủ hoặc trang người dùng vừa chuyển tới.
- **Luồng ngoại lệ (Exception Flows):**
  - **EF 2.1:** Sai tên đăng nhập hoặc mật khẩu -> Backend trả về HTTP 401 Unauthorized "Tên đăng nhập hoặc mật khẩu không chính xác".
- **Quy tắc nghiệp vụ (BR):**
  - **BR-03:** JWT Token có thời hạn hợp lệ theo cấu hình `ACCESS_TOKEN_EXPIRE_MINUTES`.
- **Thành phần kỹ thuật liên quan:**
  - Route Backend: `POST /api/auth/login`, `GET /api/auth/me`.
  - Context Provider: [`client/src/context/AuthContext.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/context/AuthContext.jsx).

---

## 4. PHÂN HỆ 2: DANH MỤC & TÌM KIẾM SẢN PHẨM

### UC-PROD-01: Tìm kiếm & Lọc sản phẩm nâng cao

- **Mã UC:** `UC-PROD-01`
- **Tác nhân chính:** Khách vãng lai (`Guest`), Khách hàng (`Customer`).
- **Mục đích:** Cho phép người dùng nhanh chóng tìm kiếm sản phẩm mong muốn qua từ khóa, khoảng giá ngân sách, thương hiệu sản xuất và danh mục linh kiện.
- **Tiền điều kiện:** Trang sản phẩm `/products` được tải hoàn tất.
- **Hậu điều kiện:** Danh sách sản phẩm hiển thị đúng theo các tiêu chí đã chọn, có phân trang rõ ràng.
- **Luồng sự kiện chính (Basic Flow):**
  1. Người dùng nhập từ khóa tìm kiếm (Ví dụ: "RTX 4060", "MacBook Air", "Core i7") vào thanh Search trên Header hoặc ô tìm kiếm ở trang danh mục.
  2. Tính năng Live Search kích hoạt cơ chế Debounce 300ms, tự động gửi `GET /api/products?q=...`.
  3. Dropdown kết quả tức thời hiển thị tối đa 5 gợi ý gồm ảnh thu nhỏ, tên sản phẩm, giá bán và nhãn trạng thái kho.
  4. Người dùng có thể nhấn Enter hoặc bấm vào bộ lọc thanh bên (Sidebar):
     - Lọc theo Danh mục: Laptop Gaming, Laptop Văn Phòng, Mainboard, CPU, RAM, VGA, SSD, Nguồn, Case...
     - Lọc theo Khoảng giá: Dưới 10 triệu, 10 - 20 triệu, 20 - 35 triệu, Trên 35 triệu...
     - Lọc theo Thương hiệu: ASUS, Dell, HP, Lenovo, Apple, MSI, Gigabyte, Intel, AMD...
     - Sắp xếp: Giá tăng dần, Giá giảm dần, Mới nhất, Bán chạy nhất.
  5. Danh sách sản phẩm được cập nhật ngay lập tức dạng Grid mượt mà kèm số lượng kết quả tìm thấy.
- **Thành phần kỹ thuật liên quan:**
  - Route: `GET /api/products` (Params: `q`, `category`, `brand`, `min_price`, `max_price`, `sort`, `page`, `limit`).
  - Frontend: [`client/src/pages/ProductList.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/pages/ProductList.jsx).

---

### UC-PROD-02: Xem chi tiết sản phẩm, Thông số & Trả góp 0%

- **Mã UC:** `UC-PROD-02`
- **Tác nhân chính:** Khách vãng lai (`Guest`), Khách hàng (`Customer`).
- **Mục đích:** Cung cấp thông tin kỹ thuật chuyên sâu, hình ảnh thực tế, chính sách bảo hành và bảng tính trả góp 0% hỗ trợ ra quyết định mua hàng.
- **Luồng sự kiện chính (Basic Flow):**
  1. Người dùng nhấn vào thẻ sản phẩm từ trang chủ hoặc danh sách.
  2. Hệ thống chuyển hướng tới `/products/:id` và gửi request `GET /api/products/:id`.
  3. Màn hình chi tiết hiển thị:
     - Thư viện ảnh sản phẩm độ phân giải cao có tính năng phóng to (Zoom) và đổi góc nhìn.
     - Tên đầy đủ, Mã SKU, Hãng sản xuất, Tình trạng kho (Còn hàng / Sắp về / Hết hàng).
     - Giá bán niêm yết, Giá khuyến mãi và số tiền tiết kiệm được.
     - Khối cam kết dịch vụ: 100% Chính hãng, 1 Đổi 1 trong 30 ngày, Miễn phí vận chuyển toàn quốc, Bảo hành 12-24 tháng.
     - Bảng thông số kỹ thuật chi tiết: Socket, Số nhân/luồng, Tốc độ xung nhịp, Dung lượng RAM/VRAM, Chuẩn Bus, Cổng kết nối, TDP.
     - Công cụ Tính Trả Góp 0% (`InstallmentCalculator`): Cho phép chọn trả trước (20% - 70%) và kỳ hạn vay (3, 6, 9, 12 tháng) để xem số tiền cần thanh toán mỗi tháng.
  4. Người dùng có thể nhấn nút **Thêm vào giỏ hàng**, **Mua ngay**, hoặc **Xem nhanh** (Quick View).
- **Thành phần kỹ thuật liên quan:**
  - Frontend: [`client/src/pages/ProductDetail.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/pages/ProductDetail.jsx), [`InstallmentCalculator.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/components/InstallmentCalculator/InstallmentCalculator.jsx).

---

## 5. PHÂN HỆ 3: XÂY DỰNG CẤU HÌNH PC & TƯƠNG THÍCH PHẦN CỨNG

### UC-BLD-01: Chọn linh kiện & Kiểm tra tương thích phần cứng (PC Builder)

- **Mã UC:** `UC-BLD-01`
- **Tác nhân chính:** Khách vãng lai (`Guest`), Khách hàng (`Customer`).
- **Tác nhân phụ:** Hệ thống AI & Hardware Rule Engine (`System Engine`).
- **Mục đích:** Hỗ trợ người dùng tự chọn linh kiện xây dựng một bộ máy tính hoàn chỉnh từ A đến Z, có thuật toán tự động thẩm định độ tương thích để ngăn ngừa rủi ro mua nhầm linh kiện không gắn vừa hoặc cháy nổ nguồn.
- **Tiền điều kiện:** Người dùng truy cập trang `/pc-builder`.
- **Hậu điều kiện:** Bộ máy PC được xây dựng hoàn chỉnh, có báo cáo tương thích chi tiết (Hợp lệ / Lỗi / Cảnh báo) và tổng chi phí.
- **Luồng sự kiện chính (Basic Flow):**
  1. Người dùng truy cập giao diện PC Builder gồm 7 mục linh kiện bắt buộc:
     - 1. Bộ vi xử lý (CPU)
     - 2. Bo mạch chủ (Mainboard)
     - 3. Bộ nhớ trong (RAM)
     - 4. Card đồ họa (VGA / GPU)
     - 5. Ổ cứng lưu trữ (SSD / HDD)
     - 6. Nguồn máy tính (PSU)
     - 7. Vỏ máy tính (Case) & Tản nhiệt
  2. Với mỗi mục, người dùng bấm nút **Chọn linh kiện**, một modal mở ra hiển thị danh sách các linh kiện phù hợp trong kho hàng kèm bộ lọc và giá tiền.
  3. Khi người dùng chọn xong 1 linh kiện, hệ thống lưu ID linh kiện vào state `selectedParts`.
  4. Khi có từ 2 linh kiện trở lên, Frontend tự động kích hoạt API kiểm tra: `POST /api/products/check-compatibility` kèm danh sách ID đã chọn.
  5. Backend Hardware Rule Engine thực hiện kiểm tra đa tầng:
     - **Kiểm tra Socket CPU & Mainboard:** Ví dụ CPU Intel Core i5-13400 (Socket LGA1700) phải đi cùng Mainboard B760/Z790 (LGA1700). Nếu chọn Mainboard B650 (Socket AM5), Engine báo lỗi đỏ không tương thích.
     - **Kiểm tra Chuẩn RAM:** Mainboard DDR4 chỉ nhận RAM DDR4; Mainboard DDR5 chỉ nhận RAM DDR5.
     - **Tính toán TDP Nguồn (PSU Wattage):** Tổng công suất tiêu thụ ước tính = `TDP(CPU) + TDP(VGA) + 100W (Hệ thống quạt, LED, SSD)`. Nếu Nguồn được chọn có công suất định danh `< Tổng TDP * 1.2` (hệ số an toàn), Engine đưa ra cảnh báo vàng khuyến nghị nâng công suất nguồn.
  6. Hệ thống hiển thị thanh trạng thái trực quan:
     - Màu xanh lá (`Tương thích hoàn toàn`): Sẵn sàng lắp ráp.
     - Màu đỏ (`Phát hiện xung đột phần cứng`): Chỉ rõ linh kiện nào đang xung đột với linh kiện nào để người dùng đổi lại.
  7. Người dùng bấm **Thêm tất cả vào giỏ hàng** để chuyển toàn bộ cấu hình PC sang bước Đặt hàng.
- **Thành phần kỹ thuật liên quan:**
  - Logic Engine: [`server/app/services/hardware.py`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/server/app/services/hardware.py) (Hàm `build_compatibility_report`, `recommend_build`).
  - Giao diện: [`client/src/pages/PCBuilder.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/pages/PCBuilder.jsx).

---

## 6. PHÂN HỆ 4: GIỎ HÀNG & KHUYẾN MÃI

### UC-CART-01: Quản lý giỏ hàng & Áp dụng Coupon / Đổi điểm

- **Mã UC:** `UC-CART-01`
- **Tác nhân chính:** Khách hàng (`Customer`), Khách vãng lai (`Guest`).
- **Mục đích:** Xem lại các sản phẩm dự định mua, tăng giảm số lượng, nhập mã giảm giá khuyến mãi hoặc sử dụng điểm thưởng tích lũy để giảm trừ trực tiếp tiền thanh toán.
- **Luồng sự kiện chính (Basic Flow):**
  1. Người dùng mở trang Giỏ hàng (`/cart`) từ biểu tượng Giỏ hàng trên Header.
  2. Danh sách các sản phẩm trong giỏ được hiển thị gồm: Ảnh thu nhỏ, Tên sản phẩm, Đơn giá, Bộ nút tăng/giảm số lượng (+/-), Thành tiền từng món và Nút xóa (thùng rác).
  3. Người dùng có thể:
     - Tăng giảm số lượng (Tối đa không vượt quá tồn kho thực tế).
     - Xóa sản phẩm không muốn mua.
     - Nhập mã giảm giá Coupon (Ví dụ: `LAPTOPAI10`, `TECHSHOP50K`) và bấm **Áp dụng**.
  4. Hệ thống gọi `POST /api/coupons/validate` kiểm tra tính hợp lệ của mã. Nếu hợp lệ, hiển thị số tiền được giảm theo phần trăm hoặc số tiền cố định.
  5. Nếu người dùng đã đăng nhập và có điểm thưởng tích lũy (`user.points > 0`), hệ thống hiển thị tùy chọn checkbox: `Dùng X điểm thưởng (Quy đổi 1 điểm = 1.000 VNĐ)`.
  6. Khối tóm tắt đơn hàng tự động tính toán lại:
     - Tạm tính = Tổng thành tiền các món.
     - Tiền giảm trừ Coupon = Tạm tính * % giảm.
     - Tiền giảm trừ Điểm thưởng = Số điểm * 1.000 đ.
     - Phí vận chuyển = Miễn phí (0 đ).
     - **Tổng cộng thanh toán** = Tạm tính - Giảm trừ.
  7. Người dùng nhấn nút **Tiến hành Đặt hàng** để chuyển sang trang Checkout (`/checkout`).
- **Thành phần kỹ thuật liên quan:**
  - Context Provider: [`client/src/context/CartContext.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/context/CartContext.jsx).
  - Giao diện: [`client/src/pages/Cart.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/pages/Cart.jsx).

---

## 7. PHÂN HỆ 5: ĐẶT HÀNG, THANH TOÁN ĐA KÊNH & IN HÓA ĐƠN VAT (TRỌNG TÂM)

### UC-ORD-01: Đặt hàng, Thanh toán đa kênh (VietQR/COD) & In Hóa đơn VAT điện tử

- **Mã UC:** `UC-ORD-01`
- **Tác nhân chính:** Khách hàng thành viên (`Customer`).
- **Tác nhân phụ:** Quản trị viên (`Admin`), Cổng thanh toán Ngân hàng VietQR (`Payment Gateway`).
- **Mục đích:** Hoàn tất đơn hàng với đầy đủ thông tin giao nhận, lựa chọn phương thức thanh toán linh hoạt (COD hoặc quét mã VietQR tự động), trừ kho an toàn và **ngay lập tức xuất và in Hóa đơn Bán hàng kiêm Phiếu Xuất kho chuẩn VAT**.
- **Tiền điều kiện:** 
  - Khách hàng đã đăng nhập tài khoản.
  - Giỏ hàng có ít nhất một sản phẩm và tất cả sản phẩm đều còn tồn kho hợp lệ (`stock >= qty`).
- **Hậu điều kiện:**
  - Đơn hàng mới được lưu vào CSDL với trạng thái ban đầu là `pending`.
  - Tồn kho của các sản phẩm được trừ chính xác tương ứng số lượng đã đặt.
  - Giỏ hàng của khách hàng được xóa sạch.
  - Người dùng được tích lũy 1% giá trị đơn hàng vào quỹ điểm thưởng sau khi đơn hoàn tất.
  - Hóa đơn điện tử với số seri `HD-YYYY-XXXXXX` được khởi tạo sẵn sàng để xem trước và in ấn.
- **Luồng sự kiện chính (Basic Flow):**
  1. Khách hàng truy cập trang Thanh toán (`/checkout`).
  2. Khách hàng nhập hoặc xác nhận thông tin giao nhận hàng:
     - Số điện thoại người nhận (Bắt buộc, từ 9-11 chữ số).
     - Địa chỉ nhận hàng chi tiết (Bắt buộc, tối thiểu 10 ký tự: số nhà, tên đường, phường/xã, quận/huyện).
     - Ghi chú giao hàng (Tùy chọn: chỉ dẫn thời gian giao, cho xem hàng).
  3. Khách hàng chọn 1 trong các Phương thức thanh toán:
     - **Lựa chọn A (COD):** Thanh toán tiền mặt khi nhận hàng tận nơi.
     - **Lựa chọn B (VietQR):** Chuyển khoản ngân hàng siêu tốc qua mã QR động (MBBank).
     - **Lựa chọn C (MoMo):** Ví điện tử MoMo.
     - **Lựa chọn D (VNPay):** Cổng thanh toán thẻ ATM / Thẻ quốc tế VNPay.
  4. Khách hàng kiểm tra lại danh sách sản phẩm và tổng tiền, sau đó nhấn nút **"Xác nhận đặt hàng ngay"**.
  5. Hệ thống gửi request `POST /api/orders` với JWT Token và payload đơn hàng.
  6. Backend kiểm tra tồn kho toàn bộ mặt hàng trước khi trừ để đảm bảo tính toàn vẹn (ACID Transaction logic).
  7. Backend trừ số lượng tồn kho `product.stock -= qty` và ghi nhận đơn hàng mới vào `data_store`.
  8. Hệ thống điều hướng khách hàng tới trang **Đặt hàng thành công (`/order-success`)** truyền kèm object `order`.
  9. Nếu khách hàng chọn chuyển khoản:
     - Hệ thống hiển thị nút **"Thanh toán ngay (Quét QR Ngân hàng)"**. Khách bấm vào sẽ mở popup `VietQRModal` hiển thị mã QR động chuẩn VietQR.io chứa sẵn số tiền và nội dung `Thanh toan don hang {id}` để khách quét bằng App ngân hàng.
  10. **QUY TRÌNH IN HÓA ĐƠN VAT CHUẨN:**
      - Trên màn hình OrderSuccess, hệ thống hiển thị nút nổi bật: **"Xem & In hóa đơn VAT điện tử"**.
      - Khách hàng bấm vào nút, popup `InvoiceModal` mở ra kết xuất tờ hóa đơn bán hàng kiêm phiếu xuất kho đầy đủ quy chuẩn:
        + **Đơn vị phát hành:** CÔNG TY CỔ PHẦN CÔNG NGHỆ LAPTOPAI VIỆT NAM — MST: `0316889999` — Địa chỉ: 123 Lê Lợi, Bến Thành, Quận 1, TP.HCM.
        + **Mẫu số hóa đơn:** `01GTKT0/001` — Ký hiệu: `LA/26E` — Số hóa đơn: `HD-2026-00000X`.
        + **Mã QR điện tử:** Quét mã QR để kiểm tra tính xác thực và đối soát bảo hành trực tuyến.
        + **Thông tin người mua:** Họ tên, Số điện thoại, Địa chỉ giao hàng, Hình thức thanh toán.
        + **Bảng kê chi tiết:** STT, Tên sản phẩm & Thời hạn BH, Đơn vị tính, Số lượng, Đơn giá niêm yết, Thành tiền.
        + **Tổng kết tài chính:** Cộng tiền hàng (Tạm tính), Thuế VAT 10% (Đã gồm trong giá), Chiết khấu giảm giá, Phí vận chuyển (0 đ), **Tổng cộng tiền thanh toán**.
        + **Dòng tiền bằng chữ:** Chuyển đổi tự động từ số sang chữ tiếng Việt chuẩn xác (Ví dụ: *"Hai mươi lăm triệu chín trăm chín mươi nghìn đồng chẵn"*).
        + **Cam kết bảo hành:** Điều khoản 1 đổi 1 trong 30 ngày, bảo hành điện tử theo SĐT.
        + **Chữ ký & Con dấu:** 3 cột chữ ký của *Người Mua Hàng*, *Thủ Kho Xuất Hàng* và *Đại Diện LAPTOPAI* kèm **Con dấu đỏ điện tử hình tròn** mô phỏng xác nhận xuất kho.
      - Khách hàng nhấn nút **"In hóa đơn / Lưu PDF"**.
      - Trình duyệt kích hoạt hộp thoại `window.print()` chuẩn với cấu hình `@media print`: Ẩn hoàn toàn thanh công cụ web, căn chỉnh tờ hóa đơn vừa khít trang A4 dọc (Portrait), in rõ nét cả màu nền, bảng kẻ và con dấu đỏ. Khách hàng có thể in trực tiếp ra máy in giấy hoặc chọn **"Save as PDF"** để lưu về máy tính.
- **Luồng ngoại lệ (Exception Flows):**
  - **EF 1.1 (Thiếu thông tin):** SĐT để trống hoặc địa chỉ dưới 10 ký tự -> Hệ thống báo lỗi viền đỏ tại ô nhập liệu tương ứng.
  - **EF 1.2 (Hết hàng đột ngột):** Trong thời gian người dùng thao tác, người khác đã mua hết tồn kho sản phẩm -> Backend trả về HTTP 400 "Sản phẩm '[Tên]' không đủ tồn kho" -> Thông báo lỗi Toast hiển thị rõ ràng, không trừ tiền, không tạo đơn dở dang.
- **Quy tắc nghiệp vụ (BR):**
  - **BR-04:** Bắt buộc trừ tồn kho ngay khi đặt hàng thành công để tránh bán âm kho.
  - **BR-05:** Hóa đơn bán lẻ kiêm phiếu xuất kho phải đáp ứng chuẩn thể hiện Nghị định 123/2020/NĐ-CP của Chính phủ.
- **Thành phần kỹ thuật liên quan:**
  - Backend API: `POST /api/orders` trong [`server/app/api/routes/orders.py`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/server/app/api/routes/orders.py).
  - Trang Checkout: [`client/src/pages/Checkout.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/pages/Checkout.jsx).
  - Trang Đặt hàng thành công: [`client/src/pages/OrderSuccess.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/pages/OrderSuccess.jsx).
  - Modal Hóa đơn VAT & CSS in ấn: [`client/src/components/InvoiceModal/InvoiceModal.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/components/InvoiceModal/InvoiceModal.jsx) và [`InvoiceModal.css`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/components/InvoiceModal/InvoiceModal.css).
  - Hàm đọc số tiền thành chữ: [`client/src/utils/numberToVietnameseWords.js`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/utils/numberToVietnameseWords.js).

---

### UC-ORD-02: Theo dõi lịch sử đơn hàng, Tiến độ giao & In lại hóa đơn

- **Mã UC:** `UC-ORD-02`
- **Tác nhân chính:** Khách hàng thành viên (`Customer`).
- **Mục đích:** Cho phép khách hàng quản lý tất cả các đơn hàng đã mua trong quá khứ, kiểm tra tiến độ giao hàng thời gian thực qua thanh Timeline và có thể mở lại hóa đơn VAT để in hoặc lưu trữ kế toán bất kỳ lúc nào.
- **Tiền điều kiện:** Người dùng đã đăng nhập và truy cập trang Lịch sử đơn hàng (`/orders`).
- **Luồng sự kiện chính (Basic Flow):**
  1. Người dùng mở trang `/orders`. Hệ thống gọi `GET /api/orders/my-orders`.
  2. Hệ thống hiển thị danh sách các thẻ đơn hàng sắp xếp theo thời gian mới nhất, kèm: Mã đơn hàng, Ngày đặt, Tổng tiền, Số lượng món và Huy hiệu trạng thái (Chờ xử lý, Đang xử lý, Đang giao, Đã giao, Đã hủy).
  3. Khách hàng bấm vào một đơn hàng để xem chi tiết (Expand):
     - **Thanh tiến độ trực quan (OrderTimeline):** Thể hiện 4 mốc: *Đặt hàng* -> *Xác nhận & Đóng gói* -> *Đang vận chuyển* -> *Giao thành công*.
     - Chi tiết từng sản phẩm, đơn giá, số lượng.
     - Địa chỉ giao hàng, SĐT nhận, Hình thức thanh toán và Ghi chú.
  4. Khách hàng nhấn nút **"Xem & In hóa đơn VAT"** có biểu tượng máy in (`Printer`).
  5. Hệ thống mở `InvoiceModal` chứa đúng dữ liệu của đơn hàng đã chọn.
  6. Khách hàng bấm nút **"In hóa đơn / Lưu PDF"** để in lại hóa đơn.
  7. Khách hàng cũng có thể bấm **"Mua lại đơn này" (Re-order)** để tự động thêm tất cả các món trong đơn vào lại giỏ hàng hiện tại.
- **Thành phần kỹ thuật liên quan:**
  - Route: `GET /api/orders/my-orders`.
  - Frontend: [`client/src/pages/OrderHistory.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/pages/OrderHistory.jsx).

---

### UC-ORD-03: Hủy đơn hàng đang chờ xử lý

- **Mã UC:** `UC-ORD-03`
- **Tác nhân chính:** Khách hàng (`Customer`).
- **Mục đích:** Cho phép khách hàng chủ động hủy đơn hàng khi đơn hàng đang ở trạng thái `pending` hoặc `processing` mà không cần gọi tổng đài.
- **Tiền điều kiện:** Đơn hàng thuộc sở hữu của người dùng đang đăng nhập và có trạng thái là `pending` hoặc `processing`.
- **Luồng sự kiện chính (Basic Flow):**
  1. Trong danh sách đơn hàng (`/orders`), khách hàng tìm đến đơn hàng muốn hủy.
  2. Khách hàng nhấn nút **"Hủy đơn hàng"**.
  3. Hộp thoại xác nhận hiển thị: "Bạn có chắc chắn muốn hủy đơn hàng #{id}?".
  4. Khách hàng xác nhận "Đồng ý".
  5. Hệ thống gửi request `PUT /api/orders/:id/cancel`.
  6. Backend kiểm tra quyền sở hữu đơn hàng và trạng thái. Nếu hợp lệ, chuyển `order.status = "cancelled"`.
  7. Backend tự động hoàn trả lại số lượng tồn kho cho các sản phẩm trong đơn (`product.stock += item.qty`).
  8. Nếu đơn hàng có sử dụng điểm thưởng, hệ thống hoàn lại điểm cho tài khoản khách hàng.
  9. Frontend cập nhật giao diện ngay lập tức với nhãn màu đỏ "Đã hủy" và hiển thị Toast thông báo thành công.
- **Luồng ngoại lệ (Exception Flows):**
  - **EF 3.1:** Đơn hàng đã chuyển sang trạng thái `shipped` (đang giao) hoặc `delivered` (đã giao) -> Nút hủy đơn bị vô hiệu hóa; nếu cố ý gọi API sẽ nhận lỗi HTTP 400 "Không thể hủy đơn hàng đã xuất kho vận chuyển".
- **Thành phần kỹ thuật liên quan:**
  - Route: `PUT /api/orders/{order_id}/cancel`.

---

## 8. PHÂN HỆ 6: BẢO HÀNH ĐIỆN TỬ & HỖ TRỢ

### UC-WAR-01: Tra cứu thời hạn bảo hành điện tử theo SĐT / Mã đơn

- **Mã UC:** `UC-WAR-01`
- **Tác nhân chính:** Khách vãng lai (`Guest`), Khách hàng (`Customer`).
- **Mục đích:** Tra cứu nhanh chóng thông tin sản phẩm đã mua, ngày xuất kho và thời hạn bảo hành chính hãng mà không cần giữ giấy tờ biên lai vật lý.
- **Tiền điều kiện:** Người dùng truy cập trang Tra cứu bảo hành (`/warranty`).
- **Luồng sự kiện chính (Basic Flow):**
  1. Người dùng nhập Số điện thoại mua hàng hoặc Mã đơn hàng (Ví dụ: `0912345678` hoặc `#1`) vào ô tra cứu.
  2. Người dùng nhấn nút **"Tra cứu bảo hành ngay"**.
  3. Hệ thống gửi request `GET /api/orders/warranty?query=...`.
  4. Backend tìm kiếm các đơn hàng tương ứng trong hệ thống.
  5. Màn hình hiển thị danh sách các sản phẩm kèm thẻ bảo hành điện tử:
     - Tên thiết bị & Số seri.
     - Ngày kích hoạt bảo hành (Ngày lập hóa đơn).
     - Thời hạn bảo hành: 12 tháng, 24 tháng hoặc 36 tháng.
     - Trạng thái hiện tại: "Còn hạn bảo hành (còn X ngày)" màu xanh hoặc "Hết hạn bảo hành" màu xám.
     - Danh sách địa chỉ Showroom và Trung tâm bảo hành ủy quyền gần nhất.
- **Thành phần kỹ thuật liên quan:**
  - Route: `GET /api/orders/warranty`.
  - Frontend: [`client/src/pages/Warranty.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/pages/Warranty.jsx).

---

## 9. PHÂN HỆ 7: TRỢ LÝ AI CHATBOT TƯ VẤN & RAG ENGINE

### UC-AI-01: Tư vấn cấu hình máy tính & Hỏi đáp kho hàng qua Chatbot AI

- **Mã UC:** `UC-AI-01`
- **Tác nhân chính:** Khách vãng lai (`Guest`), Khách hàng (`Customer`).
- **Tác nhân phụ:** AI Chatbot Service, Vector Store RAG Engine (`System Actor`).
- **Mục đích:** Giải đáp thắc mắc về kỹ thuật máy tính 24/7, tự động đọc hiểu nhu cầu (học tập, lập trình, đồ họa 3D, chơi game AAA) và ngân sách của khách để truy vấn kho hàng và đề xuất sản phẩm tốt nhất.
- **Tiền điều kiện:** Người dùng mở Widget Chat nổi ở góc phải màn hình hoặc trang `/chatbot`.
- **Luồng sự kiện chính (Basic Flow):**
  1. Người dùng gõ câu hỏi (Ví dụ: *"Tư vấn cho mình laptop mỏng nhẹ dưới 25 triệu để học CNTT và lập trình Python"*).
  2. Tin nhắn được gửi xuống backend: `POST /api/chatbot/ask`.
  3. Chat Engine tiến hành phân tích ngữ nghĩa:
     - Trích xuất thực thể: Ngân sách <= 25.000.000đ, Nhu cầu: CNTT / Lập trình / Mỏng nhẹ.
     - Sử dụng Vector Store (`SimpleVectorStore` - TF-IDF & Cosine Similarity) để quét qua toàn bộ cơ sở dữ liệu sản phẩm thực tế của cửa hàng.
     - Lựa chọn top 3-5 sản phẩm phù hợp nhất trong kho hàng còn hàng.
  4. Nếu có cấu hình OpenAI/Gemini API Key, Engine kết hợp Context sản phẩm vào Prompt gửi cho LLM tạo câu trả lời mượt mà, thân thiện. Nếu không có key, Engine tự động Fallback sang bộ luật cứng thông minh (`Rule-based Engine`).
  5. Phản hồi được trả về cho Frontend và hiển thị dưới dạng tin nhắn hội thoại kèm **Thẻ sản phẩm trực quan (Product Card)** chứa ảnh, giá tiền và nút "Xem chi tiết" / "Thêm giỏ hàng".
- **Thành phần kỹ thuật liên quan:**
  - Backend: [`server/app/services/chatbot.py`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/server/app/services/chatbot.py), [`vector_store.py`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/server/app/services/vector_store.py).
  - Frontend: [`client/src/components/ChatWidget/ChatWidget.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/components/ChatWidget/ChatWidget.jsx), [`Chatbot.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/pages/Chatbot.jsx).

---

## 10. PHÂN HỆ 8: QUẢN TRỊ HỆ THỐNG (ADMIN)

### UC-ADM-01: Quản lý kho hàng & Thông tin sản phẩm

- **Mã UC:** `UC-ADM-01`
- **Tác nhân chính:** Quản trị viên (`Admin`).
- **Mục đích:** Thêm mới sản phẩm vào kho, cập nhật thông số kỹ thuật, giá bán, số lượng tồn kho và xóa sản phẩm ngừng kinh doanh.
- **Tiền điều kiện:** Tài khoản đăng nhập có `role="admin"` và truy cập trang `/admin/products`.
- **Luồng sự kiện chính (Basic Flow):**
  1. Admin mở danh sách quản lý sản phẩm. Bảng dữ liệu hiển thị ảnh, tên, danh mục, hãng, giá bán, số lượng tồn và thao tác.
  2. **Thêm sản phẩm:** Admin nhấn "Thêm sản phẩm mới" -> Điền tên, danh mục, hãng, giá, tồn kho, ảnh, cấu hình specs JSON -> Bấm "Lưu" -> Gửi `POST /api/admin/products`.
  3. **Chỉnh sửa sản phẩm:** Admin bấm nút "Sửa" trên dòng sản phẩm -> Cập nhật lại giá hoặc số lượng tồn kho -> Gửi `PUT /api/admin/products/:id`.
  4. **Xóa sản phẩm:** Admin bấm nút "Xóa" -> Xác nhận cảnh báo -> Gửi `DELETE /api/admin/products/:id`.
  5. Dữ liệu được đồng bộ ngay lập tức và tự động cập nhật lại Vector Store của Chatbot.
- **Thành phần kỹ thuật liên quan:**
  - Route: `GET|POST|PUT|DELETE /api/admin/products`.
  - Frontend: [`client/src/pages/Admin/ManageProduct.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/pages/Admin/ManageProduct.jsx).

---

### UC-ADM-02: Quản lý đơn hàng, Chuyển trạng thái & In phiếu xuất kho

- **Mã UC:** `UC-ADM-02`
- **Tác nhân chính:** Quản trị viên (`Admin / Shop Manager`).
- **Mục đích:** Kiểm soát các đơn đặt hàng từ khách, chuyển trạng thái vòng đời đơn hàng và **in trực tiếp Hóa đơn Bán hàng kiêm Phiếu Xuất kho đóng gói hàng gửi đi**.
- **Tiền điều kiện:** Đăng nhập tài khoản Admin và truy cập trang `/admin/orders`.
- **Luồng sự kiện chính (Basic Flow):**
  1. Admin truy cập màn hình Quản lý Đơn hàng.
  2. Bảng đơn hàng hiển thị: Mã đơn, Tên khách hàng, SĐT, Địa chỉ, Tổng tiền, Hình thức thanh toán (COD / VietQR / VNPay), Trạng thái đơn, Ngày đặt.
  3. Admin lọc đơn theo Tabs trạng thái: *Tất cả*, *Chờ xử lý*, *Đang xử lý*, *Đang giao*, *Đã giao*, *Đã hủy*.
  4. **Cập nhật trạng thái:** Admin click dropdown trạng thái tại đơn hàng và chọn trạng thái mới (Ví dụ: từ `pending` sang `processing` khi đã xác nhận đơn; hoặc từ `processing` sang `shipped` khi bàn giao bưu tá).
  5. Hệ thống gọi `PUT /api/admin/orders/:id/status` để lưu trạng thái mới.
  6. **IN PHIẾU XUẤT KHO / HÓA ĐƠN VAT BÁN LẺ:**
     - Admin bấm mở rộng (Expand) dòng đơn hàng để xem danh sách chi tiết các mặt hàng cần lấy khỏi kệ kho.
     - Admin nhấn nút **"Xem & In hóa đơn VAT"** có icon máy in (`Printer`).
     - Giao diện `InvoiceModal` bật lên hiển thị bản hóa đơn chuẩn A4 có đầy đủ thông tin xuất kho, con dấu mộc đỏ điện tử của LAPTOPAI, chữ ký của Thủ kho xuất hàng và Kế toán trưởng.
     - Admin nhấn **"In hóa đơn / Lưu PDF"** để in ra giấy kẹp vào thùng hàng gửi cho khách hàng và lưu trữ liên chứng từ kho.
- **Thành phần kỹ thuật liên quan:**
  - Route: `GET /api/admin/orders`, `PUT /api/admin/orders/{id}/status`.
  - Frontend: [`client/src/pages/Admin/ManageOrder.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/pages/Admin/ManageOrder.jsx).
  - Modal: [`client/src/components/InvoiceModal/InvoiceModal.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/components/InvoiceModal/InvoiceModal.jsx).

---

### UC-ADM-03: Cấu hình mã giảm giá (Coupons) & Khuyến mãi

- **Mã UC:** `UC-ADM-03`
- **Tác nhân chính:** Quản trị viên (`Admin`).
- **Mục đích:** Tạo và quản lý các mã khuyến mãi (Voucher / Coupon) cho các chiến dịch bán hàng (Black Friday, Tựu trường, Tết...).
- **Luồng sự kiện chính (Basic Flow):**
  1. Admin mở trang `/admin/coupons`.
  2. Bấm nút "Tạo mã Coupon mới".
  3. Nhập các tham số:
     - Mã code (Viết hoa: ví dụ `SUPER2026`).
     - Mô tả chương trình (Ví dụ: "Giảm 10% tối đa 1.000.000đ cho đơn từ 5 triệu").
     - Phần trăm giảm (`discount_percent`: 5% - 50%).
     - Đơn hàng tối thiểu áp dụng (`min_order`: ví dụ 5.000.000 đ).
     - Ngày hết hạn.
  4. Bấm "Tạo mã". Hệ thống gọi `POST /api/coupons` để lưu mã vào hệ thống.
  5. Admin có thể xem danh sách các mã đang hoạt động hoặc nhấn nút "Xóa / Hủy kích hoạt" mã đã hết hạn.
- **Thành phần kỹ thuật liên quan:**
  - Route: `GET|POST|DELETE /api/coupons`.
  - Frontend: [`client/src/pages/Admin/ManageCoupons.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/pages/Admin/ManageCoupons.jsx).

---

### UC-ADM-04: Báo cáo thống kê doanh thu, Danh mục & Top khách hàng

- **Mã UC:** `UC-ADM-04`
- **Tác nhân chính:** Quản trị viên (`Admin`).
- **Mục đích:** Cung cấp bức tranh toàn cảnh về hoạt động kinh doanh: tổng doanh thu thực tế, số lượng đơn hàng theo trạng thái, cơ cấu doanh thu theo từng danh mục sản phẩm và bảng xếp hạng khách hàng thân thiết.
- **Luồng sự kiện chính (Basic Flow):**
  1. Admin truy cập màn hình Báo cáo & Thống kê (`/admin/analytics`).
  2. Hệ thống gọi `GET /api/analytics` và tổng hợp dữ liệu.
  3. Màn hình kết xuất trực quan:
     - Khối KPI tổng: Tổng doanh thu (VNĐ), Tổng đơn hàng thành công, Giá trị trung bình mỗi đơn (AOV), Tổng số khách hàng đăng ký.
     - Biểu đồ phân bổ doanh thu theo danh mục: Laptop Gaming, Laptop Văn phòng, Card màn hình VGA, CPU, Bo mạch chủ, Ổ cứng SSD...
     - Bảng xếp hạng Top 5 Khách hàng VIP chi tiêu nhiều nhất (Họ tên, SĐT, Số đơn đã đặt, Tổng tiền chi tiêu, Cấp bậc thành viên).
  4. Admin có thể nhấn nút **"Xuất báo cáo CSV"** trên trang ManageOrder để tải về file Excel danh sách toàn bộ đơn hàng phục vụ hạch toán tài chính.
- **Thành phần kỹ thuật liên quan:**
  - Route: `GET /api/analytics`, `GET /api/admin/orders/export-csv`.
  - Frontend: [`client/src/pages/Admin/Analytics.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/pages/Admin/Analytics.jsx).

---

## 11. BẢNG TỔNG HỢP QUY TẮC NGHIỆP VỤ (BUSINESS RULES)

| Mã BR | Tên quy tắc nghiệp vụ | Diễn giải quy tắc | Use Case áp dụng |
| :---: | :--- | :--- | :---: |
| **BR-01** | Độ dài & Bảo mật Mật khẩu | Mật khẩu tài khoản phải từ 6 ký tự trở lên, được mã hóa băm một chiều qua Bcrypt trước khi lưu. | `UC-AUTH-01`, `UC-AUTH-03` |
| **BR-02** | Ràng buộc SĐT & Email | Email và Số điện thoại phải đúng định dạng viễn thông Việt Nam và là duy nhất trong hệ thống. | `UC-AUTH-01`, `UC-ORD-01` |
| **BR-03** | Thời hạn phiên JWT | JWT Token có thời hạn hợp lệ theo phiên. Khi token hết hạn, người dùng phải xác thực lại. | `UC-AUTH-02` |
| **BR-04** | Trừ kho & Chống bán âm | Khi đơn hàng được tạo, số lượng tồn kho (`stock`) bị trừ ngay lập tức. Nếu hủy đơn, tồn kho được hoàn trả. | `UC-ORD-01`, `UC-ORD-03` |
| **BR-05** | Tương thích Socket CPU-Main | Socket của CPU và Mainboard phải giống hệt nhau (Ví dụ: `LGA1700` với `LGA1700`, `AM5` với `AM5`). | `UC-BLD-01` |
| **BR-06** | Chuẩn RAM tương thích | Chuẩn DDR của RAM phải khớp với chuẩn DDR mà Bo mạch chủ hỗ trợ (`DDR4` hoặc `DDR5`). | `UC-BLD-01` |
| **BR-07** | Hệ số an toàn công suất nguồn | Công suất định danh của PSU phải lớn hơn ít nhất 20% so với tổng TDP tiêu thụ ước tính của bộ máy. | `UC-BLD-01` |
| **BR-08** | Điều kiện áp dụng Coupon | Đơn hàng phải có giá trị tạm tính lớn hơn hoặc bằng `min_order` của mã giảm giá. | `UC-CART-01`, `UC-ORD-01` |
| **BR-09** | Quy đổi điểm thưởng | Cứ mỗi đơn hàng giao thành công, khách được tích 1% giá trị thành điểm thưởng; 1 điểm = 1.000 VNĐ. | `UC-CART-01`, `UC-ORD-01` |
| **BR-10** | Chuẩn in ấn Hóa đơn VAT | Hóa đơn bán lẻ kiêm phiếu xuất kho phải có đầy đủ Mẫu số, Ký hiệu, Số HĐ, MST, QR tra cứu và in vừa khổ A4. | `UC-ORD-01`, `UC-ORD-02`, `UC-ADM-02` |
| **BR-11** | Giới hạn quyền hủy đơn | Khách hàng chỉ được phép hủy đơn khi trạng thái là `pending` hoặc `processing`; không thể hủy khi đang giao hàng. | `UC-ORD-03` |
