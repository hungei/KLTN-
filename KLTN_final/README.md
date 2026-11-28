# 💻 LaptopAI / TechShop — Hệ Thống Bán Laptop, PC & 3D Builder Thông Minh

[![FastAPI](https://img.shields.io/badge/FastAPI-0.115.0-009688.svg?style=flat&logo=fastapi)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18.3-61DAFB.svg?style=flat&logo=react)](https://react.dev)
[![Three.js](https://img.shields.io/badge/Three.js-r185-black.svg?style=flat&logo=three.js)](https://threejs.org)
[![Docker Compose](https://img.shields.io/badge/Docker-Ready-2496ED.svg?style=flat&logo=docker)](https://www.docker.com)
[![TailwindCSS](https://img.shields.io/badge/Tailwind-3.4-38B2AC.svg?style=flat&logo=tailwind-css)](https://tailwindcss.com)

Hệ thống thương mại điện tử chuyên nghiệp cho Laptop, Máy tính để bàn và Linh kiện PC cao cấp, tích hợp **Showroom Cấu Hình PC 3D Tương Tác Chuẩn Tỉ Lệ Thực Tế** (lấy cảm hứng từ Configurator xe VinFast VF3), trợ lý AI Chatbot thông minh và hệ thống kiểm tra tương thích linh kiện phần cứng tự động 100%.

---

## 🌟 Tính Năng Nổi Bật

1. **3D Showroom PC Builder (Cấu hình PC 3D sống động):**
   - Sử dụng mô hình **3D Photorealistic PBR chuẩn thực tế** (NZXT Case, Quạt tản nhiệt PBR, RTX 4090, RAM Dominator/TridentZ, Nguồn Corsair M1000, Tản AIO 360mm).
   - **Thao tác Bóc Tách (Exploded View) đa chiều đồng bộ**: Trượt kính cường lực, tách quạt hút/thổi, nâng két tản nhiệt với ống nước bện mềm, trượt VGA và nhấc RAM khỏi socket.
   - **Hệ thống Điểm Chạm 3D Thông Minh (VinFast VF3 Hotspot Target)**: Xem chi tiết linh kiện, đổi món hoặc soi cận cảnh 360° xoay lật đa góc độ.
   - **Bảng Telemetry Thời Gian Thực**: Đo đạc tổng công suất TDP, mức tải PSU, dự báo FPS 4K Ultra Max Settings và nhiệt độ CPU/GPU vận hành.
2. **AI Chatbot Tư Vấn Bán Hàng & Hỗ Trợ Kỹ Thuật**: Trợ lý ảo tư vấn chọn máy theo ngân sách, phân tích cấu hình và giải đáp chính sách bảo hành.
3. **Kiểm Tra Tương Thích Linh Kiện Tự Động**: Ngăn ngừa lỗi xung đột chân cắm (Socket CPU/Mainboard), thiếu hụt nguồn điện (PSU Wattage), kích thước case và chuẩn RAM (DDR4/DDR5).
4. **Quản Lý Bán Hàng Đầy Đủ**: Giỏ hàng, đặt hàng thanh toán, tra cứu đơn hàng, phân quyền Admin quản lý sản phẩm và đơn hàng.

---

## 📁 Cấu Trúc Dự Án (Monorepo)

```text
LaptopAI/
├── client/                     # Frontend React (Vite + Three.js + Tailwind)
│   ├── public/models/real/     # Kho mô hình 3D PBR (.glb) chuẩn thực tế
│   ├── src/components/PC3DBuilder/ # Cụm component 3D Showroom Configurator
│   ├── nginx.conf              # Cấu hình Reverse Proxy Nginx cho Docker
│   └── Dockerfile              # Dockerfile đóng gói Frontend
├── server/                     # Backend API (Python FastAPI)
│   ├── app/api/routes/         # Endpoints: auth, products, builder, chatbot...
│   ├── app/services/           # Engine kiểm tra tương thích, chatbot RAG...
│   └── Dockerfile              # Dockerfile đóng gói Backend
├── database/                   # Cơ sở dữ liệu
│   ├── runtime_store.json      # Kho dữ liệu mẫu nạp sẵn (chạy ngay không cần cài DB)
│   ├── schema.sql              # Cấu trúc bảng SQL
│   └── seed.sql                # Dữ liệu sản phẩm mẫu ban đầu
├── Data/                       # Ảnh tĩnh crawled & dữ liệu sản phẩm mở rộng
├── docker-compose.yml          # Kịch bản khởi chạy toàn bộ hệ thống bằng Docker
└── README.md                   # Hướng dẫn chi tiết này
```

---

## 🚀 Hướng Dẫn Cài Đặt & Khởi Động

### Cách 1: Khởi Chạy Nhanh Bằng Docker (Khuyến nghị - 1 lệnh chạy ngay)

Cách này đơn giản và chuẩn xác nhất, không cần cài đặt môi trường Python hay Node.js trên máy cá nhân.

#### 1. Yêu cầu tiên quyết:
- Đã cài đặt [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Windows / macOS / Linux) và đang mở Docker Desktop.

#### 2. Các bước thực hiện:

```bash
# 1. Clone repository về máy
git clone <URL_REPO_CUA_BAN>
cd LaptopAI

# 2. Khởi chạy toàn bộ hệ thống bằng Docker Compose
docker compose up --build -d
```

> **Thời gian khởi động lần đầu**: Khoảng 1 - 2 phút để Docker tải image và build các container.

#### 3. Truy cập hệ thống:
- 🌐 **Website & 3D PC Builder:** [http://localhost:8080/builder](http://localhost:8080/builder)
- 🛍️ **Trang chủ cửa hàng:** [http://localhost:8080](http://localhost:8080)
- 📚 **Tài liệu API Swagger (FastAPI):** [http://localhost:5000/docs](http://localhost:5000/docs)
- 🩺 **Kiểm tra trạng thái Backend:** [http://localhost:5000/api/health](http://localhost:5000/api/health)

#### 4. Các lệnh Docker hữu ích:
```bash
# Xem trạng thái các container
docker compose ps

# Xem log thời gian thực của backend
docker compose logs -f backend

# Dừng hệ thống
docker compose down
```

---

### Cách 2: Khởi Chạy Thủ Công Trên Môi Trường Local (Dev Mode)

Dành cho lập trình viên muốn chỉnh sửa code và xem thay đổi tức thì (Hot-Reload).

#### 1. Yêu cầu môi trường:
- **Node.js**: Phiên bản 18+ hoặc 20+ ([Tải tại nodejs.org](https://nodejs.org/))
- **Python**: Phiên bản 3.10+ hoặc 3.11 ([Tải tại python.org](https://www.python.org/))

---

#### 2. Khởi chạy Backend (FastAPI):

Mở terminal thứ nhất tại thư mục gốc `LaptopAI`:

```powershell
# Di chuyển vào thư mục server
cd server

# Tạo môi trường ảo Python
python -m venv .venv

# Kích hoạt môi trường ảo:
# Trên Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# (Nếu trên macOS/Linux, dùng: source .venv/bin/activate)

# Cài đặt các thư viện phụ thuộc
pip install -r requirements.txt

# Tạo file cấu hình môi trường từ mẫu
copy .env.example .env
# (Trên macOS/Linux, dùng: cp .env.example .env)

# Chạy server FastAPI tại cổng 5000
uvicorn app.main:app --reload --port 5000
```

> ✅ Backend đã sẵn sàng tại: `http://localhost:5000` (dữ liệu sản phẩm sẽ tự động nạp từ `database/runtime_store.json`).

---

#### 3. Khởi chạy Frontend (React + Vite):

Mở terminal thứ hai tại thư mục gốc `LaptopAI`:

```powershell
# Di chuyển vào thư mục client
cd client

# Cài đặt gói thư viện Node.js
npm install

# Khởi chạy Vite Dev Server
npm run dev
```

> ✅ Frontend đã sẵn sàng tại: `http://localhost:5173` (Vite tự động proxy API sang `http://localhost:5000`).

---

## 🔑 Tài Khoản Đăng Nhập Thử Nghiệm

Hệ thống đã có sẵn 2 tài khoản demo để kiểm thử đầy đủ các luồng nghiệp vụ:

| Vai Trò | Email Đăng Nhập | Mật Khẩu | Quyền Hạn |
| :--- | :--- | :--- | :--- |
| **Quản trị viên (Admin)** | `admin@techshop.vn` | `Admin@123` | Toàn quyền thêm/sửa sản phẩm, duyệt đơn hàng, thống kê doanh thu |
| **Khách hàng (User)** | `user@techshop.vn` | `User@1234` | Xem sản phẩm, build PC 3D, chat AI, thêm giỏ hàng & thanh toán |

---

## 🎮 Hướng Dẫn Sử Dụng 3D PC Builder

1. Truy cập `http://localhost:8080/builder` (hoặc `http://localhost:5173/builder` khi chạy local dev).
2. **Chọn gói đề xuất có sẵn**: Chọn *Flagship Titan RTX 4090*, *Esport AMD Ryzen*, hoặc tự nhặt từng linh kiện ở danh sách bên phải.
3. **Thao tác 3D:**
   - **Xoay 360°:** Giữ chuột trái và kéo xung quanh thùng máy.
   - **Thu phóng (Zoom):** Cuộn chuột giữa tiến/lùi.
   - **Dịch chuyển (Pan):** Giữ chuột phải và kéo chuột.
   - **Góc nhìn nhanh:** Bấm các nút điều hướng `< Toàn Cảnh 3/4 >`, *Mainboard & CPU*, *Card VGA*, *Nóc Tản Nhiệt*, *Mặt Sau* ở thanh điều khiển.
4. **Bóc tách cấu hình (Exploded View):** Kéo thanh trượt `Bóc tách: 0% -> 100%` ở góc dưới để xem các bộ phận trượt ra trực quan.
5. **Điểm chạm 3D:** Bấm nút `Điểm chạm 3D` để hiển thị các điểm ghim tương tác hologram trên từng bộ phận.
6. **Tháo kính cường lực:** Bấm biểu tượng con mắt trên góc phải để tháo rời mặt kính và nhìn rõ toàn bộ nội thất bên trong.
7. **Đổi màu LED ARGB:** Bấm nút `ARGB` để đổi hiệu ứng màu (Solar Flare, Cyberpunk, Arctic Blizzard, Neon...).

---

## 🛠️ Xử Lý Sự Cố Thường Gặp (Troubleshooting)

### 1. Lỗi PowerShell không cho kích hoạt môi trường ảo (`Activate.ps1 cannot be loaded`)
Mở PowerShell bằng quyền Administrator và chạy lệnh:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### 2. Lỗi cổng bị chiếm dụng (Port 5000 hoặc 8080 đã được sử dụng)
- Kiểm tra ứng dụng nào đang chiếm cổng:
  ```powershell
  Get-Process -Id (Get-NetTCPConnection -LocalPort 8080).OwningProcess
  ```
- Hoặc sửa cổng `8080:80` thành `8081:80` trong file `docker-compose.yml`.

### 3. Giao diện 3D không hiển thị linh kiện mới sau khi cập nhật
- Nhấn tổ hợp phím **Ctrl + F5** (hoặc **Cmd + Shift + R** trên Mac) để xóa cache trình duyệt và tải lại tài nguyên 3D mới nhất.

---

## 👥 Đóng Góp & Phát Triển
Nếu bạn gặp vấn đề hoặc muốn bổ sung thêm các mô hình 3D linh kiện mới, hãy tạo Issue hoặc gửi Pull Request vào dự án. Chúc bạn có trải nghiệm lắp ráp PC tuyệt vời!
