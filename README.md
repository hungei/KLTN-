# 🎓 KHÓA LUẬN TỐT NGHIỆP: HỆ THỐNG THƯƠNG MẠI ĐIỆN TỬ BÁN LẺ THIẾT BỊ CÔNG NGHỆ VÀ TRỢ LÝ TƯ VẤN CẤU HÌNH PC ĐA TÁC NHÂN (GRAPH-RAG MULTI-AGENT & 3D SIMULATION)

> **Tài liệu Hướng dẫn Toàn diện Hệ thống (System Architecture & Full Setup Guide)**  
> *Repository chính thức: [https://github.com/hungei/KLTN-.git](https://github.com/hungei/KLTN-.git)*

---

## 📑 MỤC LỤC
1. [Giới thiệu Đề tài & Tính Cấp thiết](#1-giới-thiệu-đề-tài--tính-cấp-thiết)
2. [Kiến trúc Tổng thể Toàn Hệ thống (System Architecture)](#2-kiến-trúc-tổng-thể-toàn-hệ-thống)
3. [Chi tiết Các Phân hệ Cốt lõi](#3-chi-tiết-các-phân-hệ-cốt-lõi)
   - [3.1. Phân hệ E-Commerce Web Store (Client & Core Server)](#31-phân-hệ-e-commerce-web-store-client--core-server)
   - [3.2. Phân hệ Trợ lý AI Đa tác nhân (Hybrid Multi-Agent & GraphRAG)](#32-phân-hệ-trợ-lý-ai-đa-tác-nhân-hybrid-multi-agent--graphrag)
   - [3.3. Phân hệ Phòng máy Mô phỏng PC Builder 3D](#33-phân-hệ-phòng-máy-mô-phỏng-pc-builder-3d)
   - [3.4. Cổng Thanh toán Tự động SePay VietQR (Napas247)](#34-cổng-thanh-toán-tự-động-sepay-vietqr-napas247)
   - [3.5. Phân hệ Quản trị Admin & Giám sát AI Observatory](#35-phân-hệ-quản-trị-admin--giám-sát-ai-observatory)
4. [Bộ Kịch bản Kiểm định Chất lượng AI (55 Test Cases Benchmark)](#4-bộ-kịch-bản-kiểm-định-chất-lượng-ai-55-test-cases-benchmark)
5. [Cấu trúc Thư mục Toàn bộ Mã nguồn (Project Structure)](#5-cấu-trúc-thư-mục-toàn-bộ-mã-nguồn)
6. [Hướng dẫn Cài đặt & Cấu hình Biến Môi trường (.env)](#6-hướng-dẫn-cài-đặt--cấu-hình-biến-môi-trường-env)
7. [Hướng dẫn Khởi chạy Hệ thống (Quick Start Guide)](#7-hướng-dẫn-khởi-chạy-hệ-thống-quick-start-guide)
8. [Kịch bản Báo cáo & Trình diễn Demo với Giảng viên Hướng dẫn](#8-kịch-bản-báo-cáo--trình-diễn-demo-với-giảng-viên-hướng-dẫn)
9. [Bảng So sánh Đóng góp & Kết quả Đạt được](#9-bảng-so-sánh-đóng-góp--kết-quả-đạt-được)

---

## 1. GIỚI THIỆU ĐỀ TÀI & TÍNH CẤP THIẾT

### 1.1. Bối cảnh & Vấn đề thực tế
- **Thị trường phần cứng máy tính (PC Hardware):** Cực kỳ phức tạp với hàng ngàn linh kiện có các ràng buộc vật lý, điện áp và socket chéo nhau (CPU Socket AM4/AM5/LGA1700/LGA1851, chuẩn RAM DDR4/DDR5, kích thước tản nhiệt & Vỏ Case, công suất danh định PSU và xung đột Transient Spike...).
- **Hạn chế của E-Commerce truyền thống:** Khách hàng thông thường khó tự xây dựng một bộ máy tính hoàn chỉnh mà không gặp lỗi nghẽn cổ chai (Bottleneck) hoặc xung đột linh kiện; các chatbot thông thường (LLM đơn thuần) hay bị "ảo giác" (Hallucination), báo sai giá bán hoặc tự bịa ra thông số không có thực trong kho hàng.
- **Giải pháp của đề tài:** Xây dựng hệ sinh thái thương mại điện tử thế hệ mới, tích hợp **Mô hình Trợ lý AI Đa tác nhân (Hybrid Multi-Agent)** kết hợp **Đồ thị Tri thức (Knowledge Graph - Neo4j)**, công nghệ **GraphRAG**, phòng dựng **PC 3D trực quan** và cổng **thanh toán ngân hàng tự động SePay**, mang lại trải nghiệm mua sắm thông minh, chính xác 100% số học và thông số kỹ thuật.

### 1.2. Mục tiêu Nghiên cứu & Xây dựng
1. **Thương mại điện tử chuẩn hóa:** Đầy đủ nghiệp vụ Catalogue, Bộ lọc thông minh, Đặt hàng, Áp mã Voucher, Vòng quay may mắn, Trả góp 0%, Xuất hóa đơn VAT điện tử tự động gửi về Email.
2. **Kiến trúc AI Đa tác nhân (Hybrid Multi-Agent):**
   - **Fast Lane (LangGraph):** Phản hồi tức thì (< 1 giây) cho tra cứu thông số, so sánh linh kiện, bắt bệnh sự cố BSOD/phần cứng, kiểm tra tương thích cứng và đối soát chính sách.
   - **Deep Lane (CrewAI Council):** Hội đồng 4 Agent chuyên gia (Proposer A, Proposer B, System Critic, Workload Refiner) cùng tranh biện và tối ưu dàn PC 8 món chuyên biệt cho Gaming, Giả lập Android, Đồ họa 3D hay Trí tuệ Nhân tạo.
3. **GraphRAG & Neo4j:** Lưu trữ và truy vấn tri thức phần cứng dạng Đồ thị (Graph), triệt tiêu ảo giác về giá bán và tình trạng tồn kho.
4. **Tự động hóa Ngân hàng:** Tự động đối soát giao dịch chuyển khoản VietQR trong < 2.5 giây qua SePay Webhook chuẩn bảo mật HMAC-SHA256.

---

## 2. KIẾN TRÚC TỔNG THỂ TOÀN HỆ THỐNG

Hệ thống được thiết kế theo kiến trúc **Microservices phân tầng**, kết nối bằng chuẩn giao thức RESTful API, WebSockets và Event-driven Webhooks:

```
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                    CLIENT LAYER (TRÌNH DUYỆT)                                   │
│  • React 18 SPA + Vite 5 (Port 5173)    • Tailwind CSS & Framer Motion UI/UX                    │
│  • PC Builder 3D Simulation (Canvas)    • Chatbot Widget Popup & Fullscreen Portal              │
│  • Cổng thanh toán VietQR Modal         • Bảng điều khiển Quản trị Admin & AI Observatory       │
└───────────────────────────────────────────────┬─────────────────────────────────────────────────┘
                                                │ (HTTP / WebSocket / Proxy)
                        ┌───────────────────────┴───────────────────────┐
                        ▼                                               ▼
┌──────────────────────────────────────────────┐ ┌──────────────────────────────────────────────┐
│       CORE E-COMMERCE BACKEND (:5000)        │ │         AI MULTI-AGENT ADVISOR (:8000)       │
│  • FastAPI (Python 3.10 - 3.12)              │ │  • LangGraph (Master Orchestrator - Fast Lane│
│  • Authentication & RBAC (PyJWT)             │ │  • CrewAI 4-Agent Debate Council (Deep Lane) │
│  • Order State Machine & Cart Engine         │ │  • Workload Profiler (Gaming/AI/Render/Office)│
│  • Hardware 8-part Compatibility Engine      │ │  • Gemini Vision Pro (Phân tích ảnh lỗi PC)  │
│  • SMTP Gmail (Auto Invoice & Promo Mails)   │ │  • AI Observatory Engine (Trace & Audit logs)│
│  • SePay Gateway (HMAC-SHA256 & VietQR)      │ └──────────────────────┬───────────────────────┘
└──────────────────────┬───────────────────────┘                        │
                       │ (Bidirectional Sync)                           │ (Cypher / GraphRAG)
                       ▼                                                ▼
┌──────────────────────────────────────────────┐ ┌──────────────────────────────────────────────┐
│         POSTGRESQL RELATIONAL DB             │ │          NEO4J GRAPH DATABASE (:7687)        │
│  • Bảng Users, Orders, Products, Stock       │ │  • Nodes: CPU, GPU, Mainboard, RAM, PSU, Case│
│  • Giao dịch SePay, Coupons, Audit Logs      │ │  • Edges: COMPATIBLE_WITH, HAS_SOCKET, POWER │
│  • Quản trị trực quan qua DBeaver            │ │  • Lưu trữ Vector Embeddings & Lịch sử Graph │
└──────────────────────────────────────────────┘ └──────────────────────────────────────────────┘
```

---

## 3. CHI TIẾT CÁC PHÂN HỆ CỐT LÕI

### 3.1. Phân hệ E-Commerce Web Store (Client & Core Server)
- **Frontend (Port 5173):** Xây dựng bằng React 18, Vite 5, Tailwind CSS và Framer Motion. Tối ưu giao diện cao cấp (*Midnight & Cyber Tech theme*), hỗ trợ Dark/Light mode tự nhiên.
- **Tính năng mua sắm nâng cao:**
  - **Bộ lọc đa tiêu chí (Smart Filter):** Lọc tức thì theo danh mục, thương hiệu, phân khúc giá trượt slider, sắp xếp theo giá và mức độ phổ biến.
  - **Dự toán Trả góp 0%:** Mô đun tính toán tài chính minh bạch cho HD SAISON, FE Credit, Home Credit theo các kỳ hạn 3, 6, 9, 12 tháng.
  - **Trang Tin tức Công nghệ (Phân trang 8 bài/trang):** Hệ thống tin tức tích hợp phân trang mượt mà, chống cuộn sâu, tự động cuộn về đầu trang và cập nhật liên tục.
  - **Vòng quay may mắn (Gamification Spin Wheel):** Điểm danh tặng lượt quay, trúng Voucher giảm giá tự động lưu vào giỏ hàng.
  - **Gửi Email Hóa đơn & Báo giá tự động:** Đơn hàng thanh toán thành công tự động tạo Hóa đơn điện tử PDF/HTML gửi tới hộp thư Gmail của khách hàng.

### 3.2. Phân hệ Trợ lý AI Đa tác nhân (Hybrid Multi-Agent & GraphRAG)
Hệ thống AI Advisor tại cổng `http://localhost:8000` triển khai kiến trúc điều phối kết hợp:

```mermaid
flowchart TD
    UserQuery(["Yêu cầu của Khách hàng"]) --> TriageRouter["LangGraph Master Orchestrator (Bộ định tuyến)"]

    subgraph Fast_Lane ["⚡ FAST LANE: Xử lý tức thì (< 1s)"]
        TriageRouter -->|"Tra cứu lẻ / Giá"| NodeInquiry["Tra cứu Neo4j & Trả lời ngay"]
        TriageRouter -->|"So sánh 2 món"| NodeCompare["Đối đầu trực diện A vs B"]
        TriageRouter -->|"Bắt bệnh phần cứng"| NodeTroubleshoot["Chẩn đoán BSOD, Debug LED, Sập nguồn"]
        TriageRouter -->|"Chính sách shop"| NodePolicy["Chính sách bảo hành 1 đổi 1, trả góp"]
        TriageRouter -->|"Ngoài phạm vi"| NodeGuardrail["Từ chối lịch sự (Du lịch, ẩm thực...)"]
        TriageRouter -->|"Yêu cầu mơ hồ"| NodeClarify["Hỏi làm rõ: Ngân sách, Nhu cầu, Màn hình"]
    end

    subgraph Deep_Lane ["🧠 DEEP LANE: Hội đồng CrewAI Build Trọn Bộ 8 Món"]
        TriageRouter -->|"Build trọn bộ PC"| WorkloadAnalyzer["Phân tích Ngưỡng Sàn Đủ Dùng (Adequacy Floor)"]
        WorkloadAnalyzer --> ProposerA["Agent 1: Proposer A (Tối đa Sức mạnh)"]
        WorkloadAnalyzer --> ProposerB["Agent 2: Proposer B (Tối ưu Hiệu năng / Giá P/P)"]
        ProposerA & ProposerB --> SystemCritic["Agent 3: System Critic (Kiểm toán VRM, Nguồn, Bottleneck)"]
        SystemCritic --> WorkloadRefiner["Agent 4: Workload Refiner (Sửa lỗi & Chốt cấu hình hoàn hảo)"]
        WorkloadRefiner --> PriceReconciliation["Khớp giá chính xác 100% với CSDL Neo4j & Web Store"]
    end
```

- **Điểm đột phá:**
  - **Không ảo giác số học:** Giá tiền và tồn kho được đối chiếu trực tiếp với Đồ thị Tri thức Neo4j trước khi trả về người dùng.
  - **Xử lý chuyên sâu 4 nhóm tác vụ nặng:** Tối ưu riêng biệt cho *Gaming Esport/AAA*, *Máy chạy Giả lập Android đa tab*, *Máy trạm AI Deep Learning*, và *Đồ họa 3D/Render video*.
  - **Gemini Vision Pro:** Cho phép khách hàng tải ảnh linh kiện hoặc màn hình xanh chết chóc (BSOD) để AI tự động nhận diện linh kiện và hướng dẫn cách khắc phục.

### 3.3. Phân hệ Phòng máy Mô phỏng PC Builder 3D
- **Trực quan hóa Canvas 3D:** Khách hàng tự do chọn 8 linh kiện tiêu chuẩn (CPU, Mainboard, RAM, VGA, SSD, Nguồn PSU, Vỏ Case, Tản nhiệt) và quan sát mô hình 3D tương tác xoay 360 độ.
- **Engine kiểm tra tương thích phần cứng theo thời gian thực:**
  - Kiểm tra Socket CPU và Socket Bo mạch chủ (ví dụ: AM4 vs AM5, LGA1700 vs LGA1200, LGA1851).
  - Kiểm tra chuẩn RAM hỗ trợ (DDR4 vs DDR5) tương ứng với khe cắm trên bo mạch.
  - Tính toán tổng công suất tiêu thụ (TDP) và đối chiếu với công suất danh định của Bộ nguồn (PSU Headroom $\ge 20\%$).
  - Báo động trực quan bằng màu sắc (Xanh: Tương thích hoàn toàn; Đỏ: Xung đột vật lý; Vàng: Khuyến nghị nâng cấp).

### 3.4. Cổng Thanh toán Tự động SePay VietQR (Napas247)
- **Chuẩn thanh toán EMVCo Napas247:** Mã QR động tự động sinh ra kèm sẵn số tiền và nội dung chuyển khoản định danh duy nhất (ví dụ: `THANHTOAN DH000125`).
- **Webhook HMAC-SHA256 & Auto-Polling:**
  - Backend xác thực chữ ký điện tử HMAC-SHA256 chống giả mạo gói tin chuyển khoản.
  - Tự động nhận diện biến động số dư và chuyển đơn hàng sang trạng thái **ĐÃ THANH TOÁN (PAID)** trong vòng **< 2.5 giây**.
  - Tích hợp nút *"Tôi đã chuyển khoản xong"* giúp kích hoạt kiểm tra đối soát tức thì, hiển thị ngay **Phiếu Xác Nhận Đơn Hàng Đã Thanh Toán** và nút bấm in Hóa đơn VAT A4.

### 3.5. Phân hệ Quản trị Admin & Giám sát AI Observatory
- **Quản lý toàn diện cửa hàng:** Quản lý sản phẩm (CRUD, hình ảnh, thông số), Quản lý đơn hàng, Quản lý kho, Quản lý Voucher khuyến mãi, Quản lý Vé hỗ trợ kỹ thuật (Support Tickets).
- **AI Observatory (Quan trắc AI thời gian thực):**
  - Giao diện trực quan quan trắc hành vi của từng Agent trong Hội đồng Multi-Agent.
  - Đo lường thời gian phản hồi (Latency), Tokens tiêu thụ, Chi phí API, Tỷ lệ tranh biện giữa Proposer A và Proposer B, các cảnh báo tương thích mà System Critic phát hiện.

---

## 4. BỘ KỊCH BẢN KIỂM ĐỊNH CHẤT LƯỢNG AI (55 TEST CASES BENCHMARK)

Hệ thống đã trải qua bộ kiểm thử tự động toàn diện gồm **55 câu hỏi đại diện** bao quát 7 nhóm kịch bản thực tế:

| Nhóm | Số câu | Mục tiêu Kiểm thử | Hành vi Chuẩn hóa & Xử lý Thông minh |
| :---: | :---: | :--- | :--- |
| **Phần 1** | 10 | Tư vấn cơ bản, Ngân sách & Nhu cầu (Gaming, 2D/3D CAD, Dev, Học tập) | AI chào hỏi ân cần, hỏi 3 câu làm rõ trọng tâm; tự động nhận diện nhu cầu tối ưu hóa cấu hình thực tế |
| **Phần 2** | 6 | Thẩm mỹ & Thương hiệu (Đội Xanh Intel/Nvidia, Đội Đỏ AMD, Case Bể cá, Trắng toàn tập, Tản nước LCD) | Nhận diện đúng thương hiệu và thẩm mỹ, lọc linh kiện đúng màu sắc & phong cách mà không phá vỡ ngân sách |
| **Phần 3** | 8 | Ngân sách bất khả thi & Xử lý câu hỏi mơ hồ | Nhận diện mức ngân sách không tưởng (ví dụ: 5 triệu đòi render 4K), giải thích thấu đáo và tư vấn ngân sách tối thiểu |
| **Phần 4** | 7 | Kỹ thuật, Tương thích phần cứng & Nâng cấp (Lệch Socket, Cấn tản nhiệt, Thiếu công suất nguồn) | Phát hiện chính xác lệch Socket LGA1700/AM4, cấn tản tháp 164mm vào vỏ M-ATX, cảnh báo nguồn thiếu công suất |
| **Phần 5** | 12 | Hỏi đáp linh kiện lẻ & So sánh kỹ thuật (CPU, GPU, RAM, Tản ITX, Linh kiện chưa mở bán) | Phản hồi Fast-lane tức thì (< 1s), so sánh bảng đối đầu A vs B; thông báo lịch sự về hàng chưa ra mắt (RTX 5090) |
| **Phần 6** | 8 | Bắt bệnh, Hướng dẫn & Lan can an toàn (Troubleshooting BSOD, Beep VGA, Ngoài phạm vi) | Hướng dẫn 3-4 bước khắc phục sự cố phần cứng bài bản; từ chối lịch sự với câu hỏi ngoài phạm vi (ẩm thực, máy chủ) |
| **Phần 7** | 4 | Hội thoại ngữ cảnh nhiều lượt (Multi-turn Contextual Conversation) | Ghi nhớ lịch sử dàn máy lượt trước, cho phép nâng cấp linh kiện (RAM 32GB, SSD 1TB) và tính toán lại chính xác tổng tiền |

> Toàn bộ kết quả kiểm thử được lưu trữ tại [all_test_questions.json](file:///d:/KLTN/all_test_questions.json) và [eval_results_full.json](file:///d:/KLTN/eval_results_full.json).

---

## 5. CẤU TRÚC THƯ MỤC TOÀN BỘ MÃ NGUỒN

```
D:\KLTN\
│
├── start_all.bat                   # File khởi động 1 chạm toàn bộ hệ thống
├── start_web_system.bat            # Khởi động riêng Web Fullstack (Backend 5000 + Frontend 5173)
├── start_ai_service.bat            # Khởi động riêng Microservice AI Multi-Agent (Port 8000)
├── test_runner.py                  # Công cụ chạy kiểm thử từng nhóm câu hỏi
├── run_eval_suite.py               # Công cụ chạy tự động toàn bộ 55 câu hỏi kiểm thử
├── all_test_questions.json         # Danh mục 55 câu hỏi kiểm thử đại diện chuẩn hóa
├── eval_results_full.json          # Báo cáo kết quả đánh giá độ chính xác & văn phong AI
├── build_word_report.py            # Script tự động trích xuất báo cáo kỹ thuật 39 chức năng
├── BaoCao_TongHop_GiaoDien...docx  # Báo cáo Word hoàn chỉnh 39 chức năng minh chứng thực tế
├── .gitignore                      # Cấu hình loại trừ file nhạy cảm, cache và build artifacts
│
├── KLTN_final\                     # PHÂN HỆ THƯƠNG MẠI ĐIỆN TỬ WEB STORE
│   ├── .env.example                # File mẫu cấu hình biến môi trường Fullstack
│   ├── client\                     # Mã nguồn Frontend (React 18 + Vite 5 + Tailwind CSS)
│   │   ├── src\pages\              # Các trang giao diện: Home, Products, PCBuilder, Checkout, News, Admin...
│   │   ├── src\components\         # Các Component: VietQRModal, ChatWidget, InvoiceModal, SpinWheel...
│   │   ├── src\services\           # Tầng kết nối API (Axios): payment, order, product, news, auth...
│   │   └── vite.config.js          # Cấu hình máy chủ Vite & Reverse Proxy /api sang Port 5000
│   │
│   ├── server\                     # Mã nguồn Backend API Store (FastAPI Python)
│   │   ├── .env.example            # File mẫu cấu hình biến môi trường Backend API
│   │   ├── app\api\routes\         # Các Route API: orders, payments (SePay), products, admin, auth...
│   │   ├── app\services\           # Nghiệp vụ: sepay_service, email_service, data_store, pg_sync...
│   │   └── app\core\config.py      # Cấu hình biến môi trường hệ thống
│   │
│   └── docs\                       # Tài liệu thiết kế Use Case, Kiến trúc SePay, UI/UX Audit
│
└── graph_RAG_multi_agent\          # PHÂN HỆ AI ADVISOR MULTI-AGENT & GRAPHRAG
    ├── .env.example                # File mẫu cấu hình biến môi trường AI Multi-Agent
    ├── src\agents\                 # Các Agent: Proposer A, Proposer B, System Critic, Refiner...
    ├── src\services\               # GraphRAG Service, Neo4j Memory, Workload Analyzer, Vision...
    ├── src\tools\                  # Bộ công cụ gọi đồ thị Neo4j, Email Báo giá, đồng bộ kho...
    ├── src\templates\              # Giao diện Bảng điều khiển quan trắc AI Observatory
    └── tests\                      # Bộ kịch bản kiểm thử tự động toàn diện (Test Scenarios)
```

---

## 6. HƯỚNG DẪN CÀI ĐẶT & CẤU HÌNH BIẾN MÔI TRƯỜNG (.env)

> [!IMPORTANT]
> **Quy định Bảo mật:** Toàn bộ các file `.env` chứa khóa API cá nhân, mật khẩu CSDL và Gmail App Password **đã được ẩn an toàn** trong `.gitignore` để không bị lộ lên GitHub. Khi triển khai trên máy mới, bạn chỉ cần sao chép các file `.env.example` thành `.env` và điền thông tin tương ứng.

### 6.1. Cấu hình biến môi trường cho AI Multi-Agent (`graph_RAG_multi_agent`)
Tạo file `graph_RAG_multi_agent\.env` từ file mẫu:
```bash
cp graph_RAG_multi_agent/.env.example graph_RAG_multi_agent/.env
```
Nội dung file cấu hình:
```ini
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL_NAME=openai/gpt-oss-120b

OPENAI_API_KEY=your_gemini_or_openai_api_key_here
OPENAI_MODEL_NAME=gemini-3.1-flash-lite

NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_neo4j_password_here

APP_ENV=development
PORT=8000

SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_gmail_app_password_here
STORE_NAME=TechShop
```

### 6.2. Cấu hình biến môi trường cho Web Backend (`KLTN_final/server`)
Tạo file `KLTN_final\server\.env` từ file mẫu:
```bash
cp KLTN_final/server/.env.example KLTN_final/server/.env
```
Nội dung:
```ini
POSTGRES_URL=postgresql+asyncpg://techshop:techshop@localhost:5432/techshop
MONGO_URL=mongodb://localhost:27017/techshop
JWT_SECRET=your_jwt_secret_key_here
CORS_ORIGINS=http://localhost:5173

SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_gmail_app_password_here
STORE_NAME=TechShop
```

---

## 7. HƯỚNG DẪN KHỞI CHẠY HỆ THỐNG (QUICK START GUIDE)

### 7.1. Cài đặt Thư viện Phụ thuộc (Dependencies)

1. **Cài đặt thư viện Python cho AI Multi-Agent & Backend:**
```bash
# Cài đặt cho phân hệ AI Advisor
cd graph_RAG_multi_agent
pip install -r requirements.txt

# Cài đặt cho phân hệ Core Server
cd ../KLTN_final/server
pip install fastapi uvicorn pydantic python-dotenv asyncpg motor pyjwt httpx
```

2. **Cài đặt thư viện Frontend Web Store:**
```bash
cd KLTN_final/client
npm install
```

### 7.2. Khởi động Cơ sở Dữ liệu
- Mở **Neo4j Desktop** và bấm **Start** Database (Cổng mặc định: `bolt://localhost:7687`, Web Browser: `http://localhost:7474`).
- Đảm bảo **PostgreSQL** đang chạy tại cổng `localhost:5432` (kết nối kiểm tra bằng DBeaver).

### 7.3. Khởi động Toàn bộ Hệ thống (1 Chạm)
Click đúp chuột hoặc chạy file:
```cmd
D:\KLTN\start_all.bat
```
Hệ thống sẽ đồng thời kích hoạt các dịch vụ:
- 🌐 **Frontend Web Store:** [http://localhost:5173](http://localhost:5173)
- ⚙️ **Core Backend API:** [http://localhost:5000/docs](http://localhost:5000/docs)
- 🤖 **AI Multi-Agent Advisor:** [http://localhost:8000/docs](http://localhost:8000/docs)
- 📊 **AI Observatory:** [http://localhost:5173/admin/ai-observatory](http://localhost:5173/admin/ai-observatory)

### 7.4. Chạy Kiểm thử Đánh giá Tự động (Benchmark Suite)
Để chạy kiểm tra độ chính xác và văn phong của AI trên 55 câu hỏi:
```bash
python run_eval_suite.py
```
Hoặc kiểm tra nhanh một phần cụ thể (ví dụ phần 1):
```bash
python -c "import test_runner; test_runner.run_tests_for_section('1')"
```

---

## 8. KỊCH BẢN BÁO CÁO & TRÌNH DIỄN DEMO VỚI GIẢNG VIÊN HƯỚNG DẪN

Khung sườn đề xuất phân bổ thời gian (khoảng 15 – 20 phút) khi báo cáo với Thầy/Cô hướng dẫn:

```
┌──────────┬─────────────────────────────┬────────────────────────────────────────────────────────┐
│ Thời gian│ Phân đoạn Báo cáo           │ Nội dung Trọng tâm Cần Trình diễn                     │
├──────────┼─────────────────────────────┼────────────────────────────────────────────────────────┤
│ 0 - 3'   │ Đặt vấn đề & Kiến trúc      │ • Trình bày sơ đồ Microservices 2 Server (5000 & 8000)  │
│          │                             │ • Nêu rõ tính cấp thiết của Đồ thị tri thức Neo4j      │
├──────────┼─────────────────────────────┼────────────────────────────────────────────────────────┤
│ 3 - 7'   │ Demo Mua sắm & Thanh toán   │ • Thao tác chọn sản phẩm, áp mã Coupon, tính trả góp   │
│          │ SePay VietQR Tự động        │ • Mở modal thanh toán SePay -> quét mã QR động         │
│          │                             │ • Thể hiện việc hệ thống tự nhận PAID trong < 2.5s     │
│          │                             │ • Mở Hóa đơn điện tử VAT tự động tạo & gửi về Gmail    │
├──────────┼─────────────────────────────┼────────────────────────────────────────────────────────┤
│ 7 - 11'  │ Demo PC Builder 3D &        │ • Vào trang PC Builder, xoay lật mô hình 3D            │
│          │ Bộ kiểm tra tương thích     │ • Thử chọn sai Socket (CPU Intel + Main AMD) -> Báo đỏ │
│          │                             │ • Thử chọn thiếu công suất nguồn PSU -> Cảnh báo vàng  │
├──────────┼─────────────────────────────┼────────────────────────────────────────────────────────┤
│ 11 - 16' │ Demo Trợ lý AI Multi-Agent  │ • Hỏi câu hỏi ngắn -> AI hỏi làm rõ 3 câu hỏi cốt lõi  │
│          │ (Fast Lane & Deep Lane)     │ • Hỏi ngoài phạm vi (du lịch) -> AI từ chối an toàn    │
│          │                             │ • Yêu cầu build PC Gaming 25 triệu -> Kích hoạt Hội    │
│          │                             │   đồng 4 Agent tranh luận, đưa bảng cấu hình chuẩn giá │
│          │                             │ • Mở trang AI Observatory cho GVHD thấy nhật ký Agent  │
├──────────┼─────────────────────────────┼────────────────────────────────────────────────────────┤
│ 16 - 20' │ Demo Đồng bộ DBeaver &      │ • Đổi tồn kho hoặc giá sản phẩm trong DBeaver          │
│          │ Kết luận, Kế hoạch tới      │ • Refresh web -> hiển thị giá mới tức thì              │
│          │                             │ • Lắng nghe góp ý của Thầy/Cô & ghi chép kế hoạch bảo vệ│
└──────────┴─────────────────────────────┴────────────────────────────────────────────────────────┘
```

---

## 9. BẢNG SO SÁNH ĐÓNG GÓP & KẾT QUẢ ĐẠT ĐƯỢC

| Tiêu chí | Hệ thống Thương mại điện tử Phổ thông | Hệ thống Khóa luận Tốt nghiệp Đề tài này |
| :--- | :--- | :--- |
| **Tư vấn cấu hình máy tính** | Bộ lọc cứng hoặc Chatbot LLM đơn thuần dễ bịa đặt thông số | **Hội đồng Hybrid Multi-Agent** (LangGraph + CrewAI) có khả năng tranh biện và tự sửa sai |
| **Tính chính xác dữ liệu** | Phụ thuộc prompt LLM, dễ sai giá và tình trạng còn/hết hàng | **GraphRAG kết hợp Neo4j**, đảm bảo giá trị toán học và thông số kỹ thuật chuẩn xác 100% |
| **Tương thích phần cứng** | Người dùng tự tra cứu thủ công | **Engine thuật toán 8 món** đối chiếu thời gian thực (Socket, Form Factor, DDR, TDP, Headroom) |
| **Mô phỏng trải nghiệm** | Hình ảnh 2D tĩnh đơn điệu | **Phòng máy mô phỏng 3D Canvas** tương tác xoay lật 360 độ |
| **Xác thực thanh toán** | Chờ nhân viên đối soát giao dịch thủ công mất nhiều giờ | **Tự động 100% qua SePay Webhook HMAC-SHA256** kích hoạt trạng thái đơn trong < 2.5 giây |
| **Độ tin cậy của AI** | Hộp đen (Black-box), không biết AI suy luận từ đâu | **AI Observatory** giám sát chi tiết luồng suy nghĩ, mức tiêu thụ token và độ trễ từng Agent |

---
*Bản quyền tài liệu thuộc về Đồ án Khóa Luận Tốt Nghiệp — Hệ thống E-Commerce & AI PC Advisor 2026.*
