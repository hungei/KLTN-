# 🗺️ TÀI LIỆU SƠ ĐỒ USE CASE TỔNG QUÁT HỆ THỐNG LAPTOPAI (TECHSHOP)

> **Môn học:** Công nghệ mới trong phát triển ứng dụng CNTT  
> **Hệ thống:** Nền tảng thương mại điện tử chuyên sâu máy tính, linh kiện PC và tư vấn cấu hình AI (LaptopAI - TechShop)  
> **Thư mục lưu trữ:** `/docs/SO_DO_USE_CASE_TONG_QUAT.md`  
> **Ngày cập nhật:** 2026-10-28  

---

## 📑 MỤC LỤC

1. [Tổng quan hệ thống & Mục tiêu thiết kế](#1-tổng-quan-hệ-thống--mục-tiêu-thiết-kế)
2. [Xác định các Tác nhân (Actors) trong hệ thống](#2-xác-định-các-tác-nhân-actors-trong-hệ-thống)
3. [Sơ đồ Use Case tổng quát toàn hệ thống](#3-sơ-đồ-use-case-tổng-quát-toàn-hệ-thống)
   - [3.1 Sơ đồ Mermaid toàn cảnh](#31-sơ- đồ-mermaid-toàn-cảnh)
   - [3.2 Mã nguồn PlantUML tổng quát](#32-mã-nguồn-plantuml-tổng-quát)
4. [Phân rã Use Case theo 8 phân hệ chức năng](#4-phân-rã-use-case-theo-8-phân-hệ-chức-năng)
   - [4.1 Phân hệ Xác thực & Quản lý Tài khoản (Auth & Profile)](#41-phân-hệ-xác-thực--quản-lý-tài-khoản)
   - [4.2 Phân hệ Danh mục & Tra cứu Sản phẩm (Catalog & Search)](#42-phân-hệ-danh-mục--tra-cứu-sản-phẩm)
   - [4.3 Phân hệ Xây dựng PC & Kiểm tra Tương thích (PC Builder Engine)](#43-phân-hệ-xây-dựng-pc--kiểm-tra-tương-thích)
   - [4.4 Phân hệ Giỏ hàng, Khuyến mãi & Tích điểm (Cart & Loyalty)](#44-phân-hệ-giỏ-hàng-khuyến-mãi--tích-điểm)
   - [4.5 Phân hệ Thanh toán Đa kênh & In Hóa đơn VAT (Checkout & Invoice)](#45-phân-hệ-thanh-toán-đa-kênh--in-hóa-đơn-vat)
   - [4.6 Phân hệ Quản lý Đơn hàng & Bảo hành Điện tử (Order & Warranty)](#46-phân-hệ-quản-lý-đơn-hàng--bảo-hành-điện-tử)
   - [4.7 Phân hệ Chatbot AI Tư vấn & Trợ lý Kỹ thuật (AI RAG Chatbot)](#47-phân-hệ-chatbot-ai-tư-vấn--trợ-lý-kỹ-thuật)
   - [4.8 Phân hệ Quản trị & Báo cáo Doanh thu (Admin & Analytics)](#48-phân-hệ-quản-trị--báo-cáo-doanh-thu)
5. [Ma trận phân quyền Tác nhân - Use Case (Actor vs Use Case Matrix)](#5-ma-trận-phân-quyền-tác-nhân---use-case)
6. [Bảng danh mục mã hóa Use Case toàn hệ thống](#6-bảng-danh-mục-mã-hóa-use-case-toàn-hệ-thống)

---

## 1. TỔNG QUAN HỆ THỐNG & MỤC TIÊU THIẾT KẾ

**LAPTOPAI (TechShop)** là hệ sinh thái thương mại điện tử chuyên nghiệp cung cấp máy tính xách tay, máy trạm, linh kiện phần cứng PC và thiết bị số cao cấp. Hệ thống tích hợp các công nghệ hiện đại nhất hiện nay:
- **FastAPI (Python 3.10+)**: Xử lý logic backend bất đồng bộ hiệu năng cao, cung cấp RESTful APIs chuẩn xác.
- **React 18 + Vite + TailwindCSS**: Single Page Application với giao diện người dùng mượt mà, tối ưu hóa chuẩn SEO và Responsive.
- **Hardware Compatibility Rule Engine**: Thuật toán tự động đối soát thông số kỹ thuật (Socket CPU/Mainboard, Form factor, RAM DDR, TDP nguồn PSU) trong thời gian thực khi build máy.
- **RAG Chatbot AI (Retrieval-Augmented Generation)**: Chatbot tư vấn ngữ cảnh kết hợp Vector Store kho dữ liệu thực tế, hỗ trợ gợi ý cấu hình theo ngân sách.
- **Hệ thống Thanh toán Đa kênh & In Hóa đơn VAT điện tử**: Hỗ trợ COD, VietQR động (MBBank), MoMo, VNPay; lập hóa đơn bán hàng kiêm phiếu xuất kho và in ấn trực tiếp chuẩn khổ A4 theo Nghị định 123/2020/NĐ-CP.

---

## 2. XÁC ĐỊNH CÁC TÁC NHÂN (ACTORS) TRONG HỆ THỐNG

Hệ thống phân tách rõ ràng 5 tác nhân chính tham gia tương tác:

| STT | Tác nhân (Actor) | Loại tác nhân | Định nghĩa & Trách nhiệm |
| :---: | :--- | :---: | :--- |
| **1** | **Khách vãng lai**<br>`Guest` | Con người (Chưa xác thực) | Người dùng truy cập website nhưng chưa đăng nhập. Có quyền xem danh mục, tìm kiếm, xem chi tiết sản phẩm, sử dụng PC Builder thử nghiệm, trò chuyện với Chatbot AI, làm bài trắc nghiệm chọn máy (Quiz), tra cứu bảo hành qua SĐT, thêm hàng vào giỏ tạm. |
| **2** | **Khách hàng thành viên**<br>`Customer / User` | Con người (Đã xác thực) | Khách hàng đã đăng ký tài khoản và đăng nhập qua mã JWT. Kế thừa toàn bộ quyền của Khách vãng lai, đồng thời có quyền: Tiến hành Đặt hàng (Checkout), Chọn thanh toán VietQR / COD, Xem và In hóa đơn VAT, Quản lý lịch sử đơn hàng, Hủy đơn khi chưa giao, Đánh giá (Review) sản phẩm, Sử dụng điểm thưởng / Mã coupon, Gửi ticket yêu cầu bảo hành/khiếu nại, Đặt trước sản phẩm mới. |
| **3** | **Quản trị viên**<br>`Admin / Shop Manager` | Con người (Quyền cao nhất) | Nhân viên quản lý cửa hàng hoặc quản trị viên hệ thống có role `admin`. Có quyền: Quản lý kho hàng (Thêm/Sửa/Xóa sản phẩm, cập nhật tồn kho), Quản lý & chuyển trạng thái đơn hàng, In phiếu xuất kho/Hóa đơn VAT bán lẻ, Quản lý danh sách người dùng & phân quyền, Cấu hình mã giảm giá (Coupon), Duyệt/Xóa đánh giá vi phạm, Xử lý yêu cầu bảo hành/khiếu nại kỹ thuật, Xem biểu đồ doanh thu & báo cáo thống kê, Xuất dữ liệu CSV. |
| **4** | **Hệ thống AI & Engine Phần cứng**<br>`AI / Hardware Engine` | Tác nhân Hệ thống (Internal System) | Module nội bộ hoạt động tự động: Engine tính toán tương thích socket/công suất nguồn cho PC Builder; Module RAG Vector Store + LLM sinh câu trả lời tư vấn cho khách hàng. |
| **5** | **Cổng thanh toán ngoại vi**<br>`Payment Gateway (VietQR/VNPay)` | Tác nhân Ngoại vi (External System) | Hệ thống bên ngoài cung cấp dịch vụ ngân hàng: Dịch vụ sinh mã QR chuẩn VietQR (VietQR.io), Cổng VNPay, Ví điện tử MoMo hỗ trợ nhận tiền và xác nhận giao dịch. |

### 🧬 Sơ đồ kế thừa tác nhân (Actor Inheritance)
```mermaid
classDiagram
    class Guest {
        <<Actor>>
        Khách vãng lai
    }
    class Customer {
        <<Actor>>
        Khách hàng thành viên
    }
    class Admin {
        <<Actor>>
        Quản trị viên
    }
    Guest <|-- Customer : Kế thừa quyền
    Customer <|-- Admin : Kế thừa quyền & bổ sung quyền Quản trị
```

---

## 3. SƠ ĐỒ USE CASE TỔNG QUÁT TOÀN HỆ THỐNG

### 3.1 Sơ đồ Mermaid toàn cảnh

```mermaid
flowchart LR
    %% Actors
    subgraph ACTORS["CÁC TÁC NHÂN HỆ THỐNG"]
        direction TB
        GUEST["Khách Vãng Lai<br>(Guest)"]:::actorStyle
        CUSTOMER["Khách Hàng Thành Viên<br>(Customer)"]:::actorStyle
        ADMIN["Quản Trị Viên<br>(Administrator)"]:::actorStyle
        AI_ENGINE["Hệ Thống AI / Hardware<br>(System Service)"]:::systemActor
        PAYMENT_GW["Cổng Thanh Toán / Ngân Hàng<br>(Payment Gateway)"]:::systemActor
    end

    %% Boundary
    subgraph SYSTEM_BOUNDARY["HỆ THỐNG THƯƠNG MẠI ĐIỆN TỬ LAPTOPAI"]
        direction TB

        %% Subsystem 1: Auth
        subgraph SUB_AUTH["Phân hệ Xác thực & Người dùng"]
            UC_AUTH1(["Đăng ký tài khoản"]):::ucStyle
            UC_AUTH2(["Đăng nhập (JWT Token)"]):::ucStyle
            UC_AUTH3(["Quản lý hồ sơ & Đổi mật khẩu"]):::ucStyle
            UC_AUTH4(["Xem cấp bậc thành viên & Điểm"]):::ucStyle
        end

        %% Subsystem 2: Catalog & Search
        subgraph SUB_CATALOG["Phân hệ Danh mục & Sản phẩm"]
            UC_CAT1(["Tìm kiếm & Live Search"]):::ucStyle
            UC_CAT2(["Lọc nâng cao (Giá, Hãng, CPU, RAM)"]):::ucStyle
            UC_CAT3(["Xem chi tiết & Thông số kỹ thuật"]):::ucStyle
            UC_CAT4(["So sánh sản phẩm song song"]):::ucStyle
            UC_CAT5(["Trắc nghiệm tư vấn mua máy (Quiz)"]):::ucStyle
            UC_CAT6(["Đánh giá & Bình luận sao (Review)"]):::ucStyle
        end

        %% Subsystem 3: PC Builder
        subgraph SUB_BUILDER["Phân hệ Xây dựng Cấu hình PC"]
            UC_BLD1(["Chọn linh kiện từng phần"]):::ucStyle
            UC_BLD2(["Kiểm tra tương thích phần cứng"]):::ucImportant
            UC_BLD3(["Gợi ý cấu hình theo ngân sách"]):::ucStyle
            UC_BLD4(["Thêm toàn bộ cấu hình vào giỏ"]):::ucStyle
        end

        %% Subsystem 4: Cart & Order & Invoice
        subgraph SUB_COMMERCE["Phân hệ Giỏ hàng, Đặt hàng & Hóa đơn"]
            UC_CART1(["Quản lý giỏ hàng"]):::ucStyle
            UC_COUPON(["Áp dụng Coupon & Đổi điểm"]):::ucStyle
            UC_CHECKOUT(["Đặt hàng & Thanh toán đa kênh"]):::ucImportant
            UC_PAY_QR(["Quét mã VietQR chuyển khoản"]):::ucStyle
            UC_INVOICE(["Xem & In Hóa đơn VAT điện tử"]):::ucImportant
            UC_TRACK(["Theo dõi trạng thái đơn hàng"]):::ucStyle
            UC_CANCEL(["Hủy đơn hàng chờ xử lý"]):::ucStyle
            UC_WARRANTY(["Tra cứu bảo hành điện tử"]):::ucStyle
        end

        %% Subsystem 5: AI Chatbot
        subgraph SUB_CHAT["Phân hệ Trợ lý AI Thông minh"]
            UC_CHAT1(["Trò chuyện & Hỏi đáp kỹ thuật"]):::ucStyle
            UC_CHAT2(["Truy vấn kho hàng theo ngữ cảnh RAG"]):::ucStyle
        end

        %% Subsystem 6: Admin Management
        subgraph SUB_ADMIN["Phân hệ Quản trị (Admin)"]
            UC_ADM_PROD(["Quản lý Sản phẩm & Tồn kho"]):::ucAdmin
            UC_ADM_ORD(["Quản lý & Duyệt đơn hàng"]):::ucAdmin
            UC_ADM_INV(["In phiếu xuất kho & Hóa đơn bán lẻ"]):::ucAdmin
            UC_ADM_USER(["Quản lý Người dùng & Phân quyền"]):::ucAdmin
            UC_ADM_CPN(["Quản lý Mã giảm giá (Coupons)"]):::ucAdmin
            UC_ADM_REV(["Kiểm duyệt Đánh giá"]):::ucAdmin
            UC_ADM_SUP(["Xử lý Yêu cầu Bảo hành & Khiếu nại"]):::ucAdmin
            UC_ADM_RPT(["Xem Báo cáo Doanh thu & Thống kê"]):::ucAdmin
            UC_ADM_EXP(["Xuất báo cáo dữ liệu CSV"]):::ucAdmin
        end
    end

    %% Actor Connections
    %% Guest
    GUEST --> UC_AUTH1
    GUEST --> UC_AUTH2
    GUEST --> UC_CAT1
    GUEST --> UC_CAT2
    GUEST --> UC_CAT3
    GUEST --> UC_CAT4
    GUEST --> UC_CAT5
    GUEST --> UC_BLD1
    GUEST --> UC_BLD2
    GUEST --> UC_CART1
    GUEST --> UC_CHAT1
    GUEST --> UC_WARRANTY

    %% Customer
    CUSTOMER --> UC_AUTH3
    CUSTOMER --> UC_AUTH4
    CUSTOMER --> UC_CAT6
    CUSTOMER --> UC_BLD4
    CUSTOMER --> UC_COUPON
    CUSTOMER --> UC_CHECKOUT
    CUSTOMER --> UC_INVOICE
    CUSTOMER --> UC_TRACK
    CUSTOMER --> UC_CANCEL

    %% Admin
    ADMIN --> UC_ADM_PROD
    ADMIN --> UC_ADM_ORD
    ADMIN --> UC_ADM_INV
    ADMIN --> UC_ADM_USER
    ADMIN --> UC_ADM_CPN
    ADMIN --> UC_ADM_REV
    ADMIN --> UC_ADM_SUP
    ADMIN --> UC_ADM_RPT
    ADMIN --> UC_ADM_EXP

    %% System Actor Connections
    AI_ENGINE -.-> UC_BLD2
    AI_ENGINE -.-> UC_BLD3
    AI_ENGINE -.-> UC_CHAT2
    PAYMENT_GW -.-> UC_PAY_QR
    PAYMENT_GW -.-> UC_CHECKOUT

    %% Relationships inside system
    UC_CHECKOUT -.->|«include»| UC_CART1
    UC_CHECKOUT -.->|«extend»| UC_COUPON
    UC_CHECKOUT -.->|«include»| UC_INVOICE
    UC_CHECKOUT -.->|«extend»| UC_PAY_QR
    UC_BLD1 -.->|«include»| UC_BLD2
    UC_CHAT1 -.->|«include»| UC_CHAT2
    UC_ADM_ORD -.->|«include»| UC_ADM_INV

    %% Styling
    classDef actorStyle fill:#1e293b,stroke:#0ea5e9,stroke-width:2px,color:#ffffff,font-weight:bold;
    classDef systemActor fill:#312e81,stroke:#818cf8,stroke-width:2px,color:#ffffff,font-weight:bold;
    classDef ucStyle fill:#f8fafc,stroke:#64748b,stroke-width:1.5px,color:#0f172a,font-size:12px;
    classDef ucImportant fill:#ecfdf5,stroke:#059669,stroke-width:2px,color:#065f46,font-weight:bold,font-size:12px;
    classDef ucAdmin fill:#fef2f2,stroke:#dc2626,stroke-width:1.5px,color:#991b1b,font-weight:bold,font-size:12px;
```

---

### 3.2 Mã nguồn PlantUML tổng quát

Dưới đây là mã PlantUML tiêu chuẩn có thể import vào các công cụ như PlantText, StarUML, Visual Paradigm hoặc PlantUML Server:

```plantuml
@startuml
skinparam actorStyle awesome
skinparam packageStyle rectangle
skinparam roundcorner 12
skinparam monochrome false
skinparam shadowing true

title SƠ ĐỒ USE CASE TỔNG QUÁT - HỆ THỐNG LAPTOPAI (TECHSHOP)

' Actors
actor "Khách Vãng Lai" as Guest #LightBlue
actor "Khách Hàng Thành Viên" as Customer #LightGreen
actor "Quản Trị Viên" as Admin #LightCoral
actor "AI & Hardware Engine" as AIEngine << System >> #Plum
actor "Cổng Thanh Toán / Ngân Hàng" as BankGW << External >> #Wheat

Guest <|-- Customer
Customer <|-- Admin

rectangle "Hệ Thống LaptopAI" {
  ' Subsystem 1: Auth
  package "Xác Thực & Tài Khoản" {
    usecase "UC01: Đăng ký tài khoản" as UC_Reg
    usecase "UC02: Đăng nhập hệ thống (JWT)" as UC_Login
    usecase "UC03: Quản lý hồ sơ & Đổi MK" as UC_Profile
    usecase "UC04: Xem điểm thưởng & Cấp bậc" as UC_Points
  }

  ' Subsystem 2: Catalog
  package "Sản Phẩm & Tìm Kiếm" {
    usecase "UC05: Tìm kiếm & Lọc sản phẩm" as UC_Search
    usecase "UC06: Xem chi tiết & Thông số KT" as UC_Detail
    usecase "UC07: So sánh thông số kỹ thuật" as UC_Compare
    usecase "UC08: Đánh giá & Bình luận (Review)" as UC_Review
    usecase "UC09: Làm Quiz tư vấn chọn máy" as UC_Quiz
  }

  ' Subsystem 3: PC Builder
  package "Xây Dựng Cấu Hình PC" {
    usecase "UC10: Lựa chọn linh kiện PC" as UC_BuildPC
    usecase "UC11: Kiểm tra tương thích phần cứng" as UC_CheckCompat
    usecase "UC12: Gợi ý cấu hình theo kinh phí" as UC_RecBuild
  }

  ' Subsystem 4: Cart, Payment & Invoice
  package "Giỏ Hàng, Thanh Toán & Hóa Đơn" {
    usecase "UC13: Quản lý giỏ hàng" as UC_Cart
    usecase "UC14: Áp dụng mã giảm giá / Đổi điểm" as UC_Coupon
    usecase "UC15: Đặt hàng & Chọn PT thanh toán" as UC_Checkout
    usecase "UC16: Thanh toán VietQR / VNPay" as UC_PayQR
    usecase "UC17: Xem & In Hóa đơn VAT điện tử" as UC_Invoice
    usecase "UC18: Theo dõi trạng thái & Lịch sử đơn" as UC_OrderHist
    usecase "UC19: Hủy đơn hàng đang chờ" as UC_CancelOrd
    usecase "UC20: Tra cứu bảo hành điện tử" as UC_Warranty
  }

  ' Subsystem 5: AI Chatbot
  package "Trợ Lý AI & Tư Vấn" {
    usecase "UC21: Chatbot tư vấn cấu hình RAG" as UC_Chat
  }

  ' Subsystem 6: Admin
  package "Quản Trị Hệ Thống (Admin)" {
    usecase "UC22: Quản lý sản phẩm & Kho hàng" as UC_AdmProd
    usecase "UC23: Quản lý & Chuyển trạng thái đơn" as UC_AdmOrd
    usecase "UC24: In phiếu xuất kho & Hóa đơn bán lẻ" as UC_AdmInv
    usecase "UC25: Quản trị tài khoản & Phân quyền" as UC_AdmUser
    usecase "UC26: Cấu hình mã khuyến mãi (Coupons)" as UC_AdmCpn
    usecase "UC27: Duyệt & Kiểm soát đánh giá" as UC_AdmRev
    usecase "UC28: Xử lý ticket bảo hành/khiếu nại" as UC_AdmSup
    usecase "UC29: Xem thống kê & Doanh thu kinh doanh" as UC_AdmStats
    usecase "UC30: Xuất dữ liệu báo cáo CSV" as UC_AdmExport
  }
}

' Connections: Guest
Guest --> UC_Reg
Guest --> UC_Login
Guest --> UC_Search
Guest --> UC_Detail
Guest --> UC_Compare
Guest --> UC_Quiz
Guest --> UC_BuildPC
Guest --> UC_Cart
Guest --> UC_Chat
Guest --> UC_Warranty

' Connections: Customer
Customer --> UC_Profile
Customer --> UC_Points
Customer --> UC_Review
Customer --> UC_Checkout
Customer --> UC_Invoice
Customer --> UC_OrderHist
Customer --> UC_CancelOrd

' Connections: Admin
Admin --> UC_AdmProd
Admin --> UC_AdmOrd
Admin --> UC_AdmInv
Admin --> UC_AdmUser
Admin --> UC_AdmCpn
Admin --> UC_AdmRev
Admin --> UC_AdmSup
Admin --> UC_AdmStats
Admin --> UC_AdmExport

' Include / Extend Relationships
UC_BuildPC ..> UC_CheckCompat : <<include>>
UC_BuildPC ..> UC_RecBuild : <<extend>>
UC_Checkout ..> UC_Cart : <<include>>
UC_Checkout ..> UC_Coupon : <<extend>>
UC_Checkout ..> UC_PayQR : <<extend>>
UC_Checkout ..> UC_Invoice : <<include>>
UC_OrderHist ..> UC_Invoice : <<extend>>
UC_AdmOrd ..> UC_AdmInv : <<include>>

' System Actor Connections
AIEngine --> UC_CheckCompat
AIEngine --> UC_RecBuild
AIEngine --> UC_Chat
BankGW --> UC_PayQR
BankGW --> UC_Checkout

@enduml
```

---

## 4. PHÂN RÃ USE CASE THEO 8 PHÂN HỆ CHỨC NĂNG

### 4.1 Phân hệ Xác thực & Quản lý Tài khoản

```mermaid
flowchart TD
    Customer([Khách hàng]) --> UC01([UC01: Đăng ký tài khoản])
    Customer --> UC02([UC02: Đăng nhập])
    Customer --> UC03([UC03: Quản lý thông tin cá nhân])
    Customer --> UC04([UC04: Đổi mật khẩu])
    Customer --> UC05([UC05: Xem hạng thẻ thành viên & Điểm])

    UC02 -.->|«include»| UC_JWT([Sinh mã JWT Token & Lưu trữ Context])
    UC03 -.->|«include»| UC_VAL([Kiểm tra định dạng SĐT, Email])
```

- **Chức năng chính:**
  - Khách hàng đăng ký tài khoản mới với username, email, mật khẩu, họ tên, số điện thoại.
  - Đăng nhập xác thực bằng mật khẩu băm bảo mật (Bcrypt), trả về JWT Token chứa danh tính và role (`user` hoặc `admin`).
  - Xem thông tin hạng thành viên (Đồng, Bạc, Vàng, Kim Cương), tích lũy 1% giá trị mỗi đơn hàng hoàn tất.

---

### 4.2 Phân hệ Danh mục & Tra cứu Sản phẩm

```mermaid
flowchart TD
    Guest([Người dùng]) --> UC06([UC06: Tìm kiếm sản phẩm Live Search])
    Guest --> UC07([UC07: Bộ lọc đa chiều: Giá, Thương hiệu, CPU, RAM])
    Guest --> UC08([UC08: Xem chi tiết sản phẩm & Gallery ảnh])
    Guest --> UC09([UC09: So sánh tối đa 4 sản phẩm])
    Guest --> UC10([UC10: Bảng tính trả góp 0% theo kỳ hạn])
    Guest --> UC11([UC11: Làm bài Test trắc nghiệm tìm máy])
    Customer([Khách hàng]) --> UC12([UC12: Viết đánh giá & Chấm sao])
```

- **Chức năng chính:**
  - Tra cứu thời gian thực (Live Search) với debounce 300ms, gợi ý sản phẩm ngay khi gõ.
  - Bộ lọc đa tiêu chí: Lọc theo khoảng giá ngân sách, thương hiệu (Asus, Dell, HP, Lenovo, MSI, Apple...), loại linh kiện (CPU, GPU, RAM, SSD...).
  - Trang chi tiết với đầy đủ bảng thông số kỹ thuật chuẩn hóa, ảnh đại diện, kiểm tra tình trạng kho (Còn hàng / Hết hàng).
  - So sánh trực quan dạng bảng ma trận thông số kỹ thuật song song giữa các sản phẩm được chọn.

---

### 4.3 Phân hệ Xây dựng PC & Kiểm tra Tương thích (PC Builder)

```mermaid
flowchart TD
    User([Khách hàng / Vãng lai]) --> UC13([UC13: Chọn cấu hình từng linh kiện])
    UC13 --> CPU([1. Vi xử lý CPU])
    UC13 --> MAIN([2. Bo mạch chủ Mainboard])
    UC13 --> RAM([3. Bộ nhớ trong RAM])
    UC13 --> VGA([4. Card màn hình GPU])
    UC13 --> SSD([5. Ổ cứng lưu trữ SSD])
    UC13 --> PSU([6. Nguồn máy tính PSU])
    UC13 --> CASE([7. Vỏ case máy tính])

    UC13 -.->|«include»| UC14([UC14: Kiểm tra tương thích phần cứng])
    AIEngine([Hardware Engine]) --> UC14

    UC14 -.-> CHECK1([Đối chiếu Socket CPU & Socket Mainboard])
    UC14 -.-> CHECK2([Đối chiếu chuẩn RAM DDR4/DDR5])
    UC14 -.-> CHECK3([Tính toán tổng công suất tiêu thụ TDP & Công suất nguồn])

    User --> UC15([UC15: Tự động gợi ý cấu hình theo ngân sách])
    AIEngine --> UC15

    User --> UC16([UC16: Đưa toàn bộ cấu hình PC vào giỏ hàng])
    UC16 -.->|«include»| UC_CART([Phân hệ Giỏ hàng])
```

- **Chức năng chính:**
  - Trình dựng PC 7 bước trực quan.
  - Tự động gọi API `/api/products/check-compatibility` để kiểm tra độ khớp: Báo lỗi nếu cắm CPU Intel LGA1700 vào Main AMD AM5, hoặc chọn RAM DDR5 trên Main DDR4; cảnh báo nếu nguồn công suất nhỏ hơn tổng TDP yêu cầu.
  - Một chạm thêm toàn bộ bộ máy đã cấu hình vào giỏ hàng để thanh toán.

---

### 4.4 Phân hệ Giỏ hàng, Khuyến mãi & Tích điểm

```mermaid
flowchart TD
    Customer([Khách hàng]) --> UC17([UC17: Thêm / Sửa số lượng / Xóa sản phẩm])
    Customer --> UC18([UC18: Áp dụng mã giảm giá Coupon])
    Customer --> UC19([UC19: Đổi điểm thưởng tích lũy trừ vào hóa đơn])
    Customer --> UC20([UC20: Lưu giữ giỏ hàng trong LocalStorage])

    UC18 -.->|«extend»| UC_VALID_CPN([Kiểm tra hạn sử dụng & Giá trị đơn tối thiểu])
    UC19 -.->|«extend»| UC_CALC_PTS([Quy đổi 1 điểm = 1.000 VNĐ])
```

---

### 4.5 Phân hệ Thanh toán Đa kênh & In Hóa đơn VAT (Trọng tâm)

```mermaid
flowchart TD
    Customer([Khách hàng]) --> UC21([UC21: Nhập thông tin giao hàng & Xác nhận đặt đơn])
    UC21 --> UC22{Chọn Phương thức Thanh toán}

    UC22 -->|Tiền mặt| PAY_COD([COD - Thanh toán khi nhận hàng])
    UC22 -->|Chuyển khoản| PAY_QR([VietQR - Quét mã QR Ngân hàng])
    UC22 -->|Ví điện tử| PAY_MOMO([Ví điện tử MoMo])
    UC22 -->|Cổng thẻ| PAY_VNPAY([Cổng thanh toán VNPay-QR])

    PAY_QR -.-> BANK([Cổng Ngân hàng VietQR.io])
    PAY_VNPAY -.-> VNPAY_GW([Cổng VNPay Gateway])

    UC21 -.->|«include»| UC23([UC23: Tạo mã đơn & Trừ tồn kho sản phẩm])
    UC23 -.->|«include»| UC24([UC24: Lập Hóa đơn Bán hàng kiêm Phiếu Xuất kho])
    
    Customer --> UC25([UC25: Xem & In Hóa đơn VAT / Lưu file PDF])
    Admin([Quản trị viên]) --> UC25

    UC25 -.-> PRINT_STYLE([Áp dụng CSS @media print chuẩn khổ A4])
    UC25 -.-> QR_CODE([Sinh mã QR điện tử tra cứu tính hợp lệ])
    UC25 -.-> NUMBER_WORD([Chuyển đổi số tiền thành chữ tiếng Việt])
```

- **Quy trình Thanh toán & In hóa đơn hoàn chỉnh:**
  1. Người mua xác nhận thông tin SĐT, địa chỉ, ghi chú giao hàng.
  2. Chọn phương thức: COD hoặc Chuyển khoản QR (VietQR tự sinh mã QR gắn kèm đúng số tiền và nội dung chuyển khoản mã đơn).
  3. Hệ thống tạo đơn hàng, trừ tồn kho an toàn (chống Race Condition và kiểm tra tồn kho trước khi tạo).
  4. Hệ thống lập tức hiển thị thông báo thành công và cung cấp nút **"Xem & In hóa đơn VAT điện tử"**.
  5. Cửa sổ hóa đơn hiển thị đầy đủ thông tin pháp lý: Tên công ty, MST `0316889999`, Mẫu số `01GTKT0/001`, Ký hiệu `LA/26E`, Số hóa đơn, QR tra cứu, bảng chi tiết từng sản phẩm, dòng tiền bằng số và bằng chữ (`numberToVietnameseWords`), con dấu đỏ điện tử xác nhận xuất kho.
  6. Cho phép bấm **In hóa đơn / Lưu PDF** thông qua hộp thoại trình duyệt chuẩn khổ A4 không bị vỡ giao diện.

---

### 4.6 Phân hệ Quản lý Đơn hàng & Bảo hành Điện tử

```mermaid
flowchart TD
    Customer([Khách hàng]) --> UC26([UC26: Xem lịch sử & Tiến độ đơn hàng])
    Customer --> UC27([UC27: Hủy đơn hàng pending/processing])
    Customer --> UC28([UC28: Mua lại đơn hàng cũ Re-order])
    Customer --> UC29([UC29: In lại hóa đơn VAT từ lịch sử])

    User([Bất kỳ ai]) --> UC30([UC30: Tra cứu bảo hành điện tử bằng SĐT / Mã đơn])
    UC30 -.-> SHOW_WTY([Hiển thị thời hạn BH 12-24 tháng & Lịch sử sửa chữa])
```

---

### 4.7 Phân hệ Chatbot AI Tư vấn & Trợ lý Kỹ thuật (RAG Chatbot)

```mermaid
flowchart TD
    User([Người dùng]) --> UC31([UC31: Nhập câu hỏi tư vấn vào Chat Widget])
    UC31 --> CHAT_ENGINE([Chat Engine Backend])

    CHAT_ENGINE --> VEC_SEARCH([Vector Store: Tìm kiếm sản phẩm tương đồng TF-IDF/Cosine])
    CHAT_ENGINE --> RULE_CHECK([Trích xuất nhu cầu: Gaming, Đồ họa, Văn phòng, Ngân sách])
    CHAT_ENGINE --> LLM([OpenAI / Gemini / Fallback Rule-based])

    LLM --> UC32([UC32: Trả về câu trả lời kèm thẻ Card sản phẩm có thể bấm mua])
```

---

### 4.8 Phân hệ Quản trị & Báo cáo Doanh thu (Admin)

```mermaid
flowchart TD
    Admin([Quản trị viên]) --> UC33([UC33: Quản lý sản phẩm: Thêm, Sửa, Xóa, Cập nhật kho])
    Admin --> UC34([UC34: Quản lý đơn hàng: Đổi trạng thái pending -> processing -> shipped -> delivered])
    Admin --> UC35([UC35: In hóa đơn VAT & Phiếu xuất kho cho khách])
    Admin --> UC36([UC36: Quản lý tài khoản người dùng: Khóa, Phân quyền Admin/User])
    Admin --> UC37([UC37: Quản lý mã giảm giá: Tạo coupon %, giảm tiền, hạn dùng])
    Admin --> UC38([UC38: Kiểm duyệt bình luận & Đánh giá])
    Admin --> UC39([UC39: Xử lý Ticket hỗ trợ & Khiếu nại bảo hành])
    Admin --> UC40([UC40: Xem biểu đồ phân tích doanh thu theo danh mục & Top khách hàng])
    Admin --> UC41([UC41: Xuất báo cáo dữ liệu danh sách đơn hàng sang CSV])
```

---

## 5. MA TRẬN PHÂN QUYỀN TÁC NHÂN - USE CASE

Bảng ma trận tổng hợp quyền truy cập giữa các tác nhân và toàn bộ Use Case trong hệ thống:

| Mã UC | Tên Use Case | Khách vãng lai | Khách thành viên | Quản trị viên | AI Engine | Payment Gateway |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| **UC01** | Đăng ký tài khoản | ✔️ | — | — | — | — |
| **UC02** | Đăng nhập hệ thống (JWT) | ✔️ | ✔️ | ✔️ | — | — |
| **UC03** | Quản lý thông tin hồ sơ & Đổi MK | — | ✔️ | ✔️ | — | — |
| **UC04** | Xem điểm thưởng & Cấp bậc | — | ✔️ | ✔️ | — | — |
| **UC05** | Tìm kiếm & Lọc sản phẩm | ✔️ | ✔️ | ✔️ | — | — |
| **UC06** | Xem chi tiết thông số kỹ thuật | ✔️ | ✔️ | ✔️ | — | — |
| **UC07** | So sánh thông số kỹ thuật song song | ✔️ | ✔️ | ✔️ | — | — |
| **UC08** | Đánh giá & Chấm sao sản phẩm | — | ✔️ | ✔️ | — | — |
| **UC09** | Làm bài Quiz tư vấn chọn máy | ✔️ | ✔️ | ✔️ | — | — |
| **UC10** | Dựng cấu hình linh kiện PC Builder | ✔️ | ✔️ | ✔️ | — | — |
| **UC11** | Kiểm tra tương thích phần cứng | ✔️ | ✔️ | ✔️ | ✔️ (Thực thi) | — |
| **UC12** | Gợi ý cấu hình theo ngân sách | ✔️ | ✔️ | ✔️ | ✔️ (Thực thi) | — |
| **UC13** | Quản lý giỏ hàng mua sắm | ✔️ (Tạm) | ✔️ | ✔️ | — | — |
| **UC14** | Áp dụng mã giảm giá Coupon | ✔️ | ✔️ | ✔️ | — | — |
| **UC15** | Đặt hàng & Xác nhận thông tin | — | ✔️ | ✔️ | — | — |
| **UC16** | Thanh toán VietQR / VNPay | — | ✔️ | ✔️ | — | ✔️ (Sinh QR/Xác thực) |
| **UC17** | **Xem & In Hóa đơn VAT điện tử** | — | ✔️ | ✔️ | — | — |
| **UC18** | Theo dõi trạng thái & Lịch sử đơn | — | ✔️ | ✔️ | — | — |
| **UC19** | Hủy đơn hàng (pending/processing) | — | ✔️ | ✔️ | — | — |
| **UC20** | Tra cứu thông tin bảo hành điện tử | ✔️ | ✔️ | ✔️ | — | — |
| **UC21** | Trò chuyện với Chatbot AI (RAG) | ✔️ | ✔️ | ✔️ | ✔️ (Trả lời) | — |
| **UC22** | Quản lý kho sản phẩm (CRUD) | — | — | ✔️ | — | — |
| **UC23** | Quản lý & Cập nhật trạng thái đơn | — | — | ✔️ | — | — |
| **UC24** | **In phiếu xuất kho & Hóa đơn bán lẻ**| — | — | ✔️ | — | — |
| **UC25** | Quản lý người dùng & Phân quyền | — | — | ✔️ | — | — |
| **UC26** | Quản lý mã khuyến mãi Coupon | — | — | ✔️ | — | — |
| **UC27** | Kiểm duyệt đánh giá sản phẩm | — | — | ✔️ | — | — |
| **UC28** | Tiếp nhận & Xử lý ticket hỗ trợ | — | — | ✔️ | — | — |
| **UC29** | Thống kê doanh thu & Phân tích | — | — | ✔️ | — | — |
| **UC30** | Xuất báo cáo dữ liệu CSV | — | — | ✔️ | — | — |

---

## 6. BẢNG DANH MỤC MÃ HÓA USE CASE TOÀN HỆ THỐNG

| Nhóm phân hệ | Dải mã UC | Số lượng | Tài liệu đặc tả tương ứng |
| :--- | :---: | :---: | :--- |
| **Xác thực & Tài khoản** | `UC-AUTH-01` đến `UC-AUTH-04` | 4 | Xem chi tiết trong [`DAC_TA_USE_CASE.md`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/docs/DAC_TA_USE_CASE.md#uc-auth-01-đăng-ký-tài-khoản) |
| **Sản phẩm & Tìm kiếm** | `UC-PROD-01` đến `UC-PROD-05` | 5 | Xem chi tiết trong [`DAC_TA_USE_CASE.md`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/docs/DAC_TA_USE_CASE.md#uc-prod-01-tìm-kiếm--lọc-sản-phẩm-nâng-cao) |
| **PC Builder & Tương thích** | `UC-BLD-01` đến `UC-BLD-03` | 3 | Xem chi tiết trong [`DAC_TA_USE_CASE.md`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/docs/DAC_TA_USE_CASE.md#uc-bld-01-xây-dựng-cấu-hình-pc--kiểm-tra-tương-thích) |
| **Giỏ hàng & Khuyến mãi** | `UC-CART-01` đến `UC-CART-02` | 2 | Xem chi tiết trong [`DAC_TA_USE_CASE.md`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/docs/DAC_TA_USE_CASE.md#uc-cart-01-quản-lý-giỏ-hàng--áp-dụng-mã-giảm-giá) |
| **Đặt hàng, Thanh toán & In Hóa đơn** | `UC-ORD-01` đến `UC-ORD-04` | 4 | Xem chi tiết trong [`DAC_TA_USE_CASE.md`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/docs/DAC_TA_USE_CASE.md#uc-ord-01-đặt-hàng-thanh-toán-đa-kênh--in-hóa-đơn-vat) |
| **Bảo hành & Tra cứu** | `UC-WAR-01` đến `UC-WAR-02` | 2 | Xem chi tiết trong [`DAC_TA_USE_CASE.md`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/docs/DAC_TA_USE_CASE.md#uc-war-01-tra-cứu-bảo-hành-điện-tử) |
| **Chatbot AI & Tư vấn RAG** | `UC-AI-01` đến `UC-AI-02` | 2 | Xem chi tiết trong [`DAC_TA_USE_CASE.md`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/docs/DAC_TA_USE_CASE.md#uc-ai-01-tư-vấn-sản-phẩm-qua-chatbot-ai-rag) |
| **Quản trị Admin** | `UC-ADM-01` đến `UC-ADM-08` | 8 | Xem chi tiết trong [`DAC_TA_USE_CASE.md`](file:///d:/HK2-N4_2026/Công%20nghệ%20mới%20trong%20phát%20triển%20ứng%20dụng%20CNTT/LaptopAI/docs/DAC_TA_USE_CASE.md#uc-adm-01-quản-lý-kho-hàng-và-sản-phẩm) |
| **TỔNG CỘNG** | | **30 Use Cases** | |
