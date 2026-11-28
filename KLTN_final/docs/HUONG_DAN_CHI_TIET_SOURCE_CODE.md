# 📘 TÀI LIỆU TOÀN DIỆN VỀ KIẾN TRÚC & HƯỚNG DẪN SOURCE CODE HỆ THỐNG LAPTOPAI (TECHSHOP)

> **Mục đích tài liệu:** Cung cấp bức tranh toàn cảnh, chi tiết và dễ hiểu nhất về kiến trúc hệ thống, cấu trúc mã nguồn, luồng dữ liệu (Data Flow) và cẩm nang hướng dẫn bảo trì/mở rộng ("Cần sửa gì thì vào file nào").
>
> 📌 **Tài liệu phân tích thiết kế hệ thống bổ sung:**
> - [Sơ đồ Use Case Tổng Quát Toàn Hệ Thống](./SO_DO_USE_CASE_TONG_QUAT.md)
> - [Đặc Tả Use Case Chi Tiết (Chuẩn IEEE / RUP)](./DAC_TA_USE_CASE.md)

---

## 📑 MỤC LỤC

1. [Tổng quan hệ thống & Kiến trúc tổng thể](#1-tổng-quan-hệ-thống--kiến-trúc-tổng-thể)
2. [Sơ đồ luồng dữ liệu (Architecture & Data Flow)](#2-sơ-đồ-luồng-dữ-liệu-architecture--data-flow)
3. [Cấu trúc thư mục & Giải thích chi tiết từng thành phần](#3-cấu-trúc-thư-mục--giải-thích-chi-tiết-từng-thành-phần)
   - [3.1 Backend (FastAPI Python)](#31-backend-fastapi-python)
   - [3.2 Frontend (React 18 + Vite + TailwindCSS)](#32-frontend-react-18--vite--tailwindcss)
   - [3.3 Data & Database](#33-data--database)
4. [Cẩm nang bảo trì: "Cần sửa/thêm tính năng gì thì vào file nào?"](#4-cẩm-nang-bảo-trì-cần-sửathêm-tính-năng-gì-thì-vào-file-nào)
5. [Giải thích chi tiết các thuật toán & module đặc biệt](#5-giải-thích-chi-tiết-các-thuật-toán--module-đặc-biệt)
   - [5.1 Thuật toán kiểm tra tương thích linh kiện PC Builder](#51-thuật-toán-kiểm-tra-tương-thích-linh-kiện-pc-builder)
   - [5.2 Module Chatbot AI & SimpleVectorStore (RAG Engine)](#52-module-chatbot-ai--simplevectorstore-rag-engine)
   - [5.3 Cơ chế Live Search & Modal Rendering (React Portal)](#53-cơ-chế-live-search--modal-rendering-react-portal)
   - [5.4 Hệ thống phân cấp thành viên & Tích điểm](#54-hệ-thống-phân-cấp-thành-viên--tích-điểm)
6. [Hướng dẫn cài đặt, khởi động & chạy kiểm thử (Test)](#6-hướng-dẫn-cài-đặt-khởi-động--chạy-kiểm-thử-test)

---

## 1. TỔNG QUAN HỆ THỐNG & KIẾN TRÚC TỔNG THỂ

Dự án được xây dựng theo mô hình **Monorepo** phân tách rõ ràng giữa **Client (Frontend)** và **Server (Backend API)**.

### 🌟 Công nghệ cốt lõi (Tech Stack)

```
┌──────────────────────────────────────────────────────────────────────────┐
│                             LAPTOPAI MONOREPO                            │
├─────────────────────────────────────┬────────────────────────────────────┤
│         FRONTEND (CLIENT)           │          BACKEND (SERVER)          │
│ • React 18 (Hooks, SPA)             │ • FastAPI (Python 3.10+)           │
│ • Vite 5 (Build Tool siêu tốc)      │ • Uvicorn (ASGI Web Server)        │
│ • TailwindCSS (Atomic Styling)      │ • Pydantic v2 (Data Validation)    │
│ • Framer Motion (Hiệu ứng mượt mà)  │ • PyJWT (Xác thực JWT Token)       │
│ • Lucide React (Bộ icon hiện đại)   │ • Vector Search & Hardware Rule Eng│
│ • Axios (HTTP Client đa tầng)       │ • In-Memory Store / MySQL / Postgres│
└─────────────────────────────────────┴────────────────────────────────────┘
```

### 🏛️ Mô hình kiến trúc ứng dụng (Layered Architecture)

1. **Client Layer (Giao diện người dùng):**
   - **Page Components:** Xử lý điều hướng, tập hợp các section và layout trang.
   - **UI Components:** Các thành phần giao diện tái sử dụng (Header, Footer, Card, Modal, Slider...).
   - **Context Providers:** Quản lý state toàn cục (Auth, Cart, Wishlist, Compare, Notification, Toast, Theme).
   - **Service Layer:** Đóng gói các hàm gọi API RESTful (`axios`).

2. **Server Layer (Xử lý nghiệp vụ Backend):**
   - **API Router Layer (`app/api/routes`):** Tiếp nhận HTTP Request, validate dữ liệu đầu vào qua Pydantic schemas, phân quyền JWT.
   - **Service Layer (`app/services`):** Chứa business logic (thuật toán kiểm tra socket linh kiện, RAG chatbot, tính toán doanh thu...).
   - **Data Layer (`app/services/data_store.py`):** Lớp quản lý dữ liệu đối tượng `InMemoryStore` đa năng, tự động ingest dữ liệu crawl thực tế và cung cấp CRUD hoàn chỉnh, tương thích với Schema SQL mẫu.

---

## 2. SƠ ĐỒ LUỒNG DỮ LIỆU (ARCHITECTURE & DATA FLOW)

```mermaid
sequenceDiagram
    autonumber
    actor User as Người dùng (Trình duyệt)
    participant Client as Frontend (React + Vite)
    participant AuthCtx as Context Layer (State)
    participant API as FastAPI Backend (:5000)
    participant Logic as Hardware / Chat Engine
    participant Store as Data Store (In-Memory / DB)

    %% Flow 1: Tra cứu & Tìm kiếm
    User->>Client: Nhập từ khóa tìm kiếm (Ví dụ: "Ryzen 5")
    Client->>API: GET /api/products?q=Ryzen 5
    API->>Store: store.list_products(query="Ryzen 5")
    Store-->>API: Danh sách sản phẩm thỏa mãn
    API-->>Client: JSON Products Array
    Client-->>User: Hiển thị Live Dropdown & Danh sách sản phẩm

    %% Flow 2: Xây dựng cấu hình PC
    User->>Client: Chọn CPU + Mainboard trong PC Builder
    Client->>API: POST /api/products/check-compatibility {selectedProductIds}
    API->>Logic: build_compatibility_report(ids)
    Logic->>Logic: Đối chiếu Socket, Form factor, RAM DDR, Wattage
    Logic-->>API: Kết quả tương thích, Cảnh báo (Errors/Warnings)
    API-->>Client: Report JSON {compatible: true/false}
    Client-->>User: Hiển thị cảnh báo trực quan xanh/đỏ

    %% Flow 3: Đặt hàng & Tích điểm
    User->>Client: Nhấn Đặt hàng (Kèm Coupon, Điểm thưởng)
    Client->>API: POST /api/orders (Kèm JWT Token)
    API->>Store: store.create_order() -> Trừ tồn kho, tích điểm 1%
    Store-->>API: Đơn hàng mới (status='pending')
    API-->>Client: Order Created Response
    Client-->>User: Chuyển trang OrderSuccess + Mở VietQR thanh toán
```

---

## 3. CẤU TRÚC THƯ MỤC & GIẢI THÍCH CHI TIẾT TỪNG THÀNH PHẦN

### 3.1 BACKEND (`/server`)

```
server/
├── app/
│   ├── main.py                   # Điểm khởi động chính: cấu hình FastAPI, CORS, gắn Route, Static Images, WebSocket
│   ├── core/
│   │   └── config.py             # Quản lý biến môi trường, JWT Secret, cấu hình LLM (OpenAI/Gemini), CORS Origins
│   ├── api/
│   │   └── routes/               # Chứa toàn bộ các Controller API endpoints
│   │       ├── auth.py           # Đăng ký, Đăng nhập, /me, Đổi mật khẩu, Cập nhật Profile, JWT Middleware
│   │       ├── products.py       # Lấy danh sách sản phẩm, chi tiết, danh mục, thuộc tính kỹ thuật, check tương thích
│   │       ├── orders.py         # Tạo đơn hàng, Hủy đơn, Lịch sử đơn của tôi, Tra cứu bảo hành
│   │       ├── chatbot.py        # Hỏi đáp Chatbot, Nạp tri thức (/train), Stream câu trả lời
│   │       ├── admin.py          # Admin CRUD sản phẩm, duyệt đơn hàng, đổi quyền User, Xuất file CSV đơn hàng
│   │       ├── coupons.py        # Validate mã giảm giá, Quản lý coupon (Thêm, Xóa, Lấy danh sách)
│   │       ├── reviews.py        # Đánh giá sao, bình luận sản phẩm, xóa đánh giá
│   │       ├── support.py        # Gửi ticket hỗ trợ bảo hành, Admin xử lý ticket
│   │       ├── analytics.py      # Thống kê doanh thu theo danh mục, Top 5 khách hàng chi tiêu
│   │       └── extra_features.py # Đặt trước (Pre-order), Đặt lịch hẹn đến cửa hàng, Lấy hạng thành viên
│   ├── services/
│   │   ├── data_store.py         # Trái tim lưu trữ dữ liệu: User, Product, Order, Coupon, Review, Ticket, Ingest Crawl Data
│   │   ├── hardware.py           # Thuật toán kiểm tra tương thích phần cứng PC, Gợi ý cấu hình theo ngân sách
│   │   ├── chatbot.py            # ChatEngine: điều phối trả lời, truy vấn ngữ cảnh kho hàng, fallback OpenAI/Gemini
│   │   └── vector_store.py       # Bộ nhớ Vector nhúng từ ngữ (TF-IDF & Cosine Similarity) dùng cho RAG
│   └── db/
│       ├── postgres.py           # Kết nối PostgreSQL (Async SQLAlchemy) khi chuyển sang DB vật lý
│       └── mongo.py              # Kết nối MongoDB (Motor)
├── requirements.txt              # Danh sách thư viện Python cần thiết
└── Dockerfile                    # Container hóa Backend
```

---

### 3.2 FRONTEND (`/client`)

```
client/
├── src/
│   ├── main.jsx                  # Điểm khởi chạy React, gắn vào DOM index.html
│   ├── App.jsx                   # Quản lý Router toàn ứng dụng, PrivateRoute, AdminRoute, các Modal toàn cục
│   │
│   ├── context/                  # Quản lý State toàn cục (Context API)
│   │   ├── AuthContext.jsx       # Quản lý trạng thái đăng nhập, User Profile, Token JWT, Login/Logout
│   │   ├── CartContext.jsx       # Quản lý Giỏ hàng, số lượng, lưu trữ LocalStorage
│   │   ├── WishlistContext.jsx   # Quản lý danh sách sản phẩm yêu thích
│   │   ├── CompareContext.jsx    # Quản lý danh sách so sánh sản phẩm (tối đa 4 sản phẩm)
│   │   ├── NotificationContext.jsx # Quản lý thông báo hệ thống
│   │   ├── ToastContext.jsx      # Hiển thị thông báo popup Toast (thành công, lỗi, cảnh báo)
│   │   └── ThemeContext.jsx      # Quản lý chế độ Sáng / Tối (Light / Dark Mode)
│   │
│   ├── services/                 # Gọi API Backend
│   │   ├── api.js                # Cấu hình Axios instance, tự động gắn Token JWT, cơ chế tự động Fallback Port
│   │   ├── auth.service.js       # Gọi API Auth (login, register, getMe, updateProfile, changePassword)
│   │   ├── product.service.js    # Gọi API Products, Categories, Tech Attributes, Compatibility
│   │   ├── order.service.js      # Gọi API Orders (create, getMy, cancel, searchWarranty)
│   │   ├── coupon.service.js     # Gọi API Validate và List Coupons
│   │   ├── review.service.js     # Gọi API Thêm/Xóa/Lấy Reviews
│   │   ├── admin.service.js      # Gọi API Quản trị (Users, Products, Orders, Analytics, Support, Export CSV)
│   │   └── chatbot.service.js    # Gọi API Chatbot AI (/ask, /train)
│   │
│   ├── pages/                    # 29 Giao diện màn hình ứng dụng
│   │   ├── Home.jsx              # Trang chủ (Hero slider, Danh mục nổi bật, Sản phẩm bán chạy, Ưu đãi)
│   │   ├── ProductList.jsx       # Danh sách sản phẩm (Tìm kiếm, Lọc giá, Lọc thương hiệu, Phân trang)
│   │   ├── ProductDetail.jsx     # Chi tiết sản phẩm (Hình ảnh, Thông số, Đánh giá, Trả góp, Mua hàng)
│   │   ├── PCBuilder.jsx         # Trình tự build PC (Chọn linh kiện, Check tương thích, Tính nguồn, Đặt mua)
│   │   ├── Cart.jsx              # Giỏ hàng, Áp dụng mã giảm giá, Tích điểm
│   │   ├── Checkout.jsx          # Thanh toán (Địa chỉ, SĐT, COD / Chuyển khoản VietQR)
│   │   ├── OrderHistory.jsx      # Lịch sử đơn hàng, Trạng thái đơn, Nút hủy đơn, In hóa đơn
│   │   ├── OrderSuccess.jsx      # Thông báo đặt hàng thành công
│   │   ├── Chatbot.jsx           # Màn hình Chatbot AI tư vấn cấu hình
│   │   ├── Wishlist.jsx          # Trang danh sách yêu thích
│   │   ├── Compare.jsx           # Bảng so sánh thông số kỹ thuật song song giữa các sản phẩm
│   │   ├── Warranty.jsx          # Tra cứu thông tin và thời hạn bảo hành qua SĐT hoặc Mã đơn
│   │   ├── Profile.jsx           # Thông tin cá nhân, Cấp bậc thành viên, Đổi mật khẩu
│   │   ├── Quiz.jsx              # Bài trắc nghiệm tư vấn chọn máy phù hợp nhu cầu
│   │   ├── Support.jsx           # Gửi yêu cầu hỗ trợ / khiếu nại kỹ thuật
│   │   ├── Stores.jsx            # Hệ thống showroom & Đặt lịch hẹn trải nghiệm
│   │   ├── FAQ.jsx & Policy.jsx  # Câu hỏi thường gặp & Chính sách bán hàng, đổi trả
│   │   ├── Login.jsx & Register.jsx # Đăng nhập & Đăng ký tài khoản
│   │   └── Admin/                # Cụm trang dành riêng cho Quản trị viên
│   │       ├── Dashboard.jsx     # Tổng quan số liệu thống kê nhanh
│   │       ├── Analytics.jsx     # Biểu đồ doanh thu theo danh mục, Top khách hàng
│   │       ├── ManageProduct.jsx # Thêm, sửa, xóa, tìm kiếm sản phẩm kho
│   │       ├── ManageOrder.jsx   # Cập nhật trạng thái đơn (pending, processing, shipped, delivered, cancelled), Xuất CSV
│   │       ├── ManageUser.jsx    # Phân quyền Admin/User, Xóa tài khoản
│   │       ├── ManageCoupons.jsx # Tạo mã khuyến mãi, cấu hình % giảm và giá tối thiểu
│   │       ├── ManageReviews.jsx # Quản lý và duyệt bình luận sản phẩm
│   │       └── ManageSupport.jsx # Xử lý các yêu cầu bảo hành & khiếu nại của khách
│   │
│   ├── components/               # Các UI Component độc lập, tái sử dụng
│   │   ├── Header/               # Thanh điều hướng trên cùng, Live Search, Giỏ hàng, Menu người dùng
│   │   ├── Footer/               # Chân trang, Liên kết mạng xã hội, Đăng ký nhận tin
│   │   ├── ProductCard/          # Thẻ hiển thị sản phẩm trên danh sách, nút Yêu thích, So sánh, Xem nhanh
│   │   ├── QuickViewModal/       # Popup xem nhanh sản phẩm (React Portal, Thông số, Mua nhanh)
│   │   ├── VietQRModal/          # Popup sinh mã VietQR động để quét chuyển khoản ngân hàng
│   │   ├── PreOrderModal/        # Popup đăng ký nhận thông báo khi hàng về
│   │   ├── SpecQuizModal/        # Popup 3 câu hỏi trắc nghiệm tìm máy phù hợp
│   │   ├── SpinWheelModal/       # Popup vòng quay may mắn trúng Voucher
│   │   ├── InvoiceModal/         # Popup xem và in Hóa đơn VAT chuẩn
│   │   ├── ChatWidget/           # Bong bóng chat nổi góc dưới màn hình
│   │   ├── CompareBar/           # Thanh cố định dưới màn hình khi đang chọn so sánh sản phẩm
│   │   ├── HeroSlider/           # Banner chuyển động trên Trang chủ
│   │   ├── InstallmentCalculator/# Bảng tính trả góp 0% theo kỳ hạn 3 - 12 tháng
│   │   └── Loading/              # Hiệu ứng Skeleton loading chuyên nghiệp
│   │
│   └── utils/
│       ├── formatPrice.js        # Hàm format tiền tệ Việt Nam (Ví dụ: 15.000.000 ₫)
│       └── motion.js             # Bộ cấu hình animation chuẩn mượt mà cho Framer Motion
├── package.json                  # Dependencies Frontend
├── tailwind.config.js            # Cấu hình màu sắc thương hiệu, font chữ, shadow
└── vite.config.js                # Cấu hình Vite server (Port 5173)
```

---

### 3.3 DATA & DATABASE

- **`Data/crawled_data/xgear/xgear_products.json`**: Tập dữ liệu crawl thực tế các sản phẩm Laptop, PC, Linh kiện từ Xgear.
- **`Data/images/`**: Thư mục chứa hình ảnh sản phẩm tĩnh. Backend tự động mount thành route `/images/...` trong `server/app/main.py`.
- **`database/schema.sql`**: Bản thiết kế cơ sở dữ liệu quan hệ MySQL hoàn chỉnh (`users`, `products`, `orders`, `order_items`, `reviews`, `coupons`, `support_tickets`).
- **`database/seed.sql`**: Dữ liệu mẫu khởi tạo sẵn.

---

## 4. CẨM NANG BẢO TRÌ: "CẦN SỬA/THÊM TÍNH NĂNG GÌ THÌ VÀO FILE NÀO?"

Khi bạn cần chỉnh sửa hoặc mở rộng hệ thống, hãy tra cứu bảng hướng dẫn trực tiếp dưới đây:

| Mục tiêu cần thực hiện | File cần mở / chỉnh sửa | Ghi chú & Hàm liên quan |
| :--- | :--- | :--- |
| **Đổi Logo, Menu trên cùng, Thanh tìm kiếm Header** | [`client/src/components/Header/Header.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/components/Header/Header.jsx) | Thay đổi `NAV_LINKS`, chỉnh ô tìm kiếm live search |
| **Sửa Footer, Thông tin liên hệ, Bản quyền** | [`client/src/components/Footer/Footer.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/components/Footer/Footer.jsx) | Đổi địa chỉ showroom, hotline, email hỗ trợ |
| **Chỉnh sửa Trang chủ (Banner Slider, Khối nổi bật)** | [`client/src/pages/Home.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/pages/Home.jsx) và [`HeroSlider.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/components/HeroSlider/HeroSlider.jsx) | Chỉnh slide ảnh, thêm danh mục sản phẩm hot |
| **Sửa giao diện Thẻ sản phẩm (Product Card)** | [`client/src/components/ProductCard/ProductCard.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/components/ProductCard/ProductCard.jsx) | Nút Thêm giỏ, Yêu thích, So sánh, Xem nhanh |
| **Sửa Popup Xem Nhanh sản phẩm (Quick View)** | [`client/src/components/QuickViewModal/QuickViewModal.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/components/QuickViewModal/QuickViewModal.jsx) | Sử dụng `createPortal`, hiển thị specs vắn tắt |
| **Thêm/sửa bộ lọc sản phẩm, tìm kiếm, sắp xếp** | [`client/src/pages/ProductList.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/pages/ProductList.jsx) | Sửa `CATEGORIES`, `PRICE_PRESETS`, lọc brand |
| **Sửa Trang Chi Tiết Sản Phẩm (Specs, Đánh giá, Trả góp)** | [`client/src/pages/ProductDetail.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/pages/ProductDetail.jsx) | Hiển thị bảng thông số kỹ thuật đầy đủ |
| **Sửa Quy tắc Tương thích PC Builder (Socket, RAM, PSU...)** | [`server/app/services/hardware.py`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/server/app/services/hardware.py) | Hàm `build_compatibility_report()` và `recommend_build()` |
| **Sửa giao diện màn hình Build PC** | [`client/src/pages/PCBuilder.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/pages/PCBuilder.jsx) | Các bước chọn CPU -> Main -> RAM -> VGA -> Nguồn |
| **Chỉnh sửa Logic Chatbot AI & Prompt tư vấn** | [`server/app/services/chatbot.py`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/server/app/services/chatbot.py) | Sửa `_system_prompt`, `_format_build_response` |
| **Sửa giao diện Khung Chat AI Widget & Trang Chat** | [`client/src/components/ChatWidget/ChatWidget.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/components/ChatWidget/ChatWidget.jsx) & [`Chatbot.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/pages/Chatbot.jsx) | Giao diện tin nhắn người dùng và phản hồi của bot |
| **Sửa Trang Giỏ hàng, Mã giảm giá, Tính tổng tiền** | [`client/src/pages/Cart.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/pages/Cart.jsx) & [`CartContext.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/context/CartContext.jsx) | Tính toán giảm giá, số lượng, lưu localStorage |
| **Sửa Trang Thanh toán, VietQR, In Hóa đơn VAT** | [`client/src/pages/Checkout.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/pages/Checkout.jsx), [`VietQRModal.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/components/VietQRModal/VietQRModal.jsx), [`InvoiceModal.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/components/InvoiceModal/InvoiceModal.jsx) | Cấu hình tài khoản ngân hàng nhận tiền, mẫu hóa đơn |
| **Thêm/sửa Dữ liệu ban đầu (Seed Data / Default Store)** | [`server/app/services/data_store.py`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/server/app/services/data_store.py) | Hàm `_seed()`, thêm User/Coupon/Linh kiện mẫu |
| **Thêm API Endpoint Backend mới** | [`server/app/api/routes/`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/server/app/api/routes) & [`server/app/main.py`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/server/app/main.py) | Tạo file route mới và gắn vào `app.include_router()` |
| **Sửa API URL Backend / Cấu hình kết nối Frontend** | [`client/src/services/api.js`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/services/api.js) | Cấu hình `primaryBaseURL` (5000) và `fallbackBaseURL` (8000) |
| **Thêm/sửa chức năng Quản trị Admin (Sản phẩm, Đơn, Users)** | [`client/src/pages/Admin/`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/pages/Admin) & [`server/app/api/routes/admin.py`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/server/app/api/routes/admin.py) | Quản lý bảng dữ liệu, nút xuất CSV, thay đổi trạng thái |
| **Đổi Tone màu chủ đạo (Brand Color), Font chữ, Dark mode** | [`client/tailwind.config.js`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/tailwind.config.js) & [`client/src/assets/styles/main.css`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/assets/styles/main.css) | Chỉnh mã màu HEX của `brand` (Ví dụ: Indigo, Blue, Violet...) |

---

## 5. GIẢI THÍCH CHI TIẾT CÁC THUẬT TOÁN & MODULE ĐẶC BIỆT

### 5.1 Thuật toán kiểm tra tương thích linh kiện PC Builder

Đặt tại: [`server/app/services/hardware.py`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/server/app/services/hardware.py) -> `build_compatibility_report()`

Hàm nhận vào mảng `product_ids` và thực hiện các quy tắc kiểm tra logic phần cứng:
1. **Khớp Socket CPU và Bo mạch chủ (Motherboard):**
   - Lấy `socket` của CPU (ví dụ: `AM4`, `AM5`, `LGA1700`) và `socket` của Mainboard. Nếu không bằng nhau -> Ghi nhận lỗi `Error: Socket không khớp`.
2. **Khớp chuẩn RAM và Mainboard:**
   - Lấy `memory_type` của RAM (ví dụ: `DDR4`, `DDR5`) và danh sách `memory_types` hỗ trợ của Mainboard. Nếu không nằm trong danh sách hỗ trợ -> Báo lỗi.
3. **Kích thước Mainboard và Thùng máy (Case Form Factor):**
   - Kiểm tra `form_factor` của Mainboard (`ATX`, `Micro-ATX`, `Mini-ITX`) có nằm trong danh sách `supported_form_factors` của Case hay không.
4. **Cân bằng công suất nguồn (PSU Wattage Check):**
   - Tính tổng công suất tiêu thụ `total_load = sum(estimated_wattage)` của toàn bộ linh kiện đã chọn.
   - Nếu `total_load > psu_capacity * 0.8` (vượt ngưỡng an toàn 80% công suất nguồn) -> Đưa ra `Warning` cảnh báo người dùng nâng cấp nguồn.

---

### 5.2 Module Chatbot AI & SimpleVectorStore (RAG Engine)

Đặt tại: [`server/app/services/chatbot.py`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/server/app/services/chatbot.py) & [`vector_store.py`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/server/app/services/vector_store.py)

- **Vector Store thuần túy (In-Memory Vector Search):**
  - Không cần cài đặt CSDL Vector cồng kềnh. Sử dụng mô hình tách từ (Tokenization), tạo vector tần suất từ (Term Frequency) và đo độ tương đồng góc Cosine (`_cosine` similarity) giữa câu hỏi của khách hàng và các tài liệu chính sách đã nạp (`/train`).
- **Phản hồi thông minh:**
  - Nếu câu hỏi có chứa từ khóa về **ngân sách** (ví dụ: *"tư vấn PC 20 triệu"*), bot tự động chạy thuật toán `recommend_build()` để lắp ráp cấu hình tối ưu nhất dưới 20 triệu, kèm bảng chi tiết linh kiện và link sản phẩm.
  - Hỗ trợ cả WebSockets (`/ws/chat`) và Server-Sent Streaming (`/api/chatbot/query`).

---

### 5.3 Cơ chế Live Search & Modal Rendering (React Portal)

1. **Live Search Debounce tại Header:**
   - Trong [`Header.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/components/Header/Header.jsx), khi người dùng gõ từ khóa, hiệu ứng Debounce 200ms kích hoạt gọi `getProducts({ q })`.
   - Sử dụng `onMouseDown` kèm `e.preventDefault()` để tránh bị sự kiện `onBlur` của input vô hiệu hóa trước khi kịp điều hướng đến trang chi tiết sản phẩm.
2. **React Portal cho tất cả Modal:**
   - Sử dụng `createPortal(modalJSX, document.body)` trong [`QuickViewModal.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/components/QuickViewModal/QuickViewModal.jsx), [`VietQRModal.jsx`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/client/src/components/VietQRModal/VietQRModal.jsx)... giúp đưa DOM của popup thoát khỏi CSS transform của component cha, ngăn ngừa hoàn toàn lỗi vỡ layout hoặc bị bóp méo.

---

### 5.4 Hệ thống phân cấp thành viên & Tích điểm

Đặt tại: [`server/app/services/data_store.py`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/server/app/services/data_store.py)

- **Tích điểm khi mua hàng:** Mỗi đơn hàng thành công sẽ tự động tích lũy `1%` giá trị đơn thành điểm thưởng (`points`).
- **Sử dụng điểm giảm giá:** `1 point = 1.000 ₫` giảm trực tiếp vào tổng tiền thanh toán.
- **Cấp bậc thành viên (`get_user_tier`):**
  - Chi tiêu $\ge 50.000.000 ₫$: Hạng **Kim Cương**
  - Chi tiêu $\ge 20.000.000 ₫$: Hạng **Vàng**
  - Dưới $20.000.000 ₫$: Hạng **Bạc**

---

## 6. HƯỚNG DẪN CÀI ĐẶT, KHỞI ĐỘNG & CHẠY KIỂM THỬ (TEST)

### 🚀 Khởi động nhanh cho Lập trình viên

1. **Khởi động Backend (FastAPI):**
   ```powershell
   # Kích hoạt virtualenv
   .\.venv\Scripts\Activate.ps1
   # Chạy server FastAPI tại port 5000
   cd server
   python -m uvicorn app.main:app --reload --port 5000
   ```

2. **Khởi động Frontend (React Vite):**
   ```powershell
   cd client
   npm.cmd run dev
   ```

3. **Chạy toàn bộ hệ thống cùng lúc (Monorepo script):**
   ```powershell
   npm.cmd run dev
   ```

---

### 🧪 Chạy bộ kiểm thử tự động (Automated Test Suite)

Repo đã tích hợp sẵn test suite toàn diện tại [`test_all_system.py`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/test_all_system.py) bao phủ 100% các API routes:

```powershell
.\.venv\Scripts\pytest.exe -v test_all_system.py
```

Kết quả kiểm tra gồm 11/11 modules (Health, Auth, Products, Compatibility, Coupons, Orders, Reviews, Support, Chatbot, Admin, Extra).

---

### 🔑 Tài khoản mặc định thử nghiệm (Credentials)

- **Admin:** `admin@techshop.vn` / Mật khẩu: `Admin@123`
- **Khách hàng:** `user@techshop.vn` / Mật khẩu: `User@1234`
- **Mã Voucher mẫu:** `LAPTOP10` (Giảm 10%), `SUMMER20` (Giảm 20%), `NEWUSER` (Giảm 5%).
