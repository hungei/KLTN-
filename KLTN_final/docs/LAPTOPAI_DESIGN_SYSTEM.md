# LAPTOPAI — DESIGN SYSTEM & ARCHITECTURE SPECIFICATION (v2.0)

> **Định hướng thẩm mỹ:** *Modern Technology E-commerce — Professional, Clean, Premium, Functional*
> **Đối tượng tham chiếu:** Apple Store, ASUS Store, Dell, Newegg, Best Buy, PCPartPicker, BuildCores.
> **Triết lý cốt lõi:** Chân thực (Authentic), Rõ ràng về phân cấp thị giác (Clear Visual Hierarchy), Nhất quán tuyệt đối giữa Sáng/Tối (Dual-Theme Adaptive), và Không mang cảm giác giao diện mẫu do AI sinh tự động (Zero AI-Slop).

---

## 1. Kiến trúc Design Tokens (`main.css` & `tailwind.config.js`)

Hệ thống sử dụng kiến trúc **Dual-Theme CSS Variables** kết hợp Tailwind CSS (`darkMode: 'class'`), cho phép tự động thích ứng mượt mà giữa **Light Mode** và **Dark Mode** thông qua class `.dark` trên thẻ `<html>`.

### 1.1. Bảng màu chuẩn (Color Palette)

| Token / Biến CSS | Light Mode (`:root`) | Dark Mode (`html.dark`) | Vai trò ngữ nghĩa |
| :--- | :--- | :--- | :--- |
| `--bg` | `#f8fafc` (Slate 50) | `#0b0f19` (Obsidian 950) | Nền tổng thể của trang (Page Canvas) |
| `--surface-card` | `#ffffff` (White) | `#111827` (Slate 900) | Nền thẻ sản phẩm, bảng, hộp thoại (Card/Modal Surface) |
| `--surface-elevated` | `#ffffff` | `#1e293b` (Slate 800) | Bề mặt nổi, dropdown, popover, thanh công cụ |
| `--surface-admin` | `#ffffff` | `#111624` (InventoryPro Card) | Bề mặt thẻ chuyên dụng cho hệ thống Quản trị (Admin) |
| `--ink` | `#0f172a` (Slate 900) | `#f8fafc` (Slate 50) | Chữ chính, tiêu đề, giá sản phẩm (Primary Text) |
| `--ink-muted` | `#475569` (Slate 600) | `#94a3b8` (Slate 400) | Chữ phụ, mô tả thông số (Secondary Text — đạt chuẩn WCAG AA ≥ 4.5:1) |
| `--ink-faint` | `#64748b` (Slate 500) | `#64748b` (Slate 500) | Nhãn phụ, placeholder, metadata |
| `--border` | `#e2e8f0` (Slate 200) | `#1e293b` (Slate 800) | Đường viền phân tách thẻ và bảng |
| `--brand` | `#4f46e5` (Indigo 600) | `#6366f1` (Indigo 500) | Màu nhận diện thương hiệu chính & nút CTA chính |
| `--accent` | `#0891b2` (Cyan 600) | `#22d3ee` (Cyan 400) | Điểm nhấn thông số kỹ thuật, giá trị công nghệ cao |

### 1.2. Màu ngữ nghĩa trạng thái (Semantic Status Colors)

- **Success (Thành công / Còn hàng / Tương thích):**
  - Light: `bg-emerald-50 text-emerald-800 border-emerald-200`
  - Dark: `dark:bg-emerald-500/15 dark:text-emerald-300 dark:border-emerald-500/30`
- **Warning (Cảnh báo / Sắp hết hàng / Lưu ý nguồn PSU):**
  - Light: `bg-amber-50 text-amber-800 border-amber-200`
  - Dark: `dark:bg-amber-500/15 dark:text-amber-300 dark:border-amber-500/30`
- **Danger (Lỗi / Hết hàng / Không tương thích socket):**
  - Light: `bg-red-50 text-red-800 border-red-200`
  - Dark: `dark:bg-red-500/15 dark:text-red-300 dark:border-red-500/30`
- **Info (Thông tin / Đang xử lý):**
  - Light: `bg-indigo-50 text-indigo-800 border-indigo-200`
  - Dark: `dark:bg-indigo-500/15 dark:text-indigo-300 dark:border-indigo-500/30`

---

## 2. Hệ thống Typography (Typography Scale)

- **Font Sans (Giao diện & Nội dung):** `'Plus Jakarta Sans', 'Inter', system-ui, sans-serif` — Tối ưu dấu tiếng Việt, độ mở chữ lớn, rõ ràng ở cả kích thước nhỏ.
- **Font Display (Tiêu đề lớn):** `'Space Grotesk', 'Plus Jakarta Sans', sans-serif` — Hiện đại, sắc nét cho tiêu đề phần cứng.
- **Font Mono (Mã SKU, Giá tiền, Thông số xung nhịp/TDP):** `'JetBrains Mono', monospace` kết hợp `font-variant-numeric: tabular-nums` để các cột số trong bảng so sánh và quản trị luôn thẳng hàng tuyệt đối.

| Cấp độ | Kích thước / Line-height | Độ đậm | Ứng dụng |
| :--- | :--- | :--- | :--- |
| **Hero Title** | `2.25rem` – `3rem` (`36px` – `48px`) / `1.15` | `800` (Extrabold) | Tiêu đề chính trên Bento Hero Trang chủ |
| **Page Title (H1)** | `1.5rem` – `1.875rem` (`24px` – `30px`) / `1.25` | `800` – `900` | Tiêu đề trang (`ProductList`, `Warranty`, `Compare`, `Admin`) |
| **Section Title (H2)** | `1.25rem` (`20px`) / `1.35` | `700` – `800` | Tiêu đề khối chức năng |
| **Card Title (H3)** | `0.9375rem` – `1rem` (`15px` – `16px`) / `1.4` | `700` | Tên sản phẩm trên `ProductCard` (`line-clamp-2`) |
| **Body Default** | `0.875rem` (`14px`) / `1.6` | `400` – `500` | Nội dung mô tả, bài viết, tư vấn AI |
| **Caption / Spec Pill** | `0.75rem` (`12px`) / `1.4` | `600` | Chip thông số kỹ thuật, badge trạng thái |

---

## 3. Hệ thống Layout, Spacing & Breakpoints

- **Container chuẩn (`.page-container`):** `max-w-7xl mx-auto px-4 sm:px-6 lg:px-8` (`1280px`).
- **Grid hệ thống:**
  - Danh sách sản phẩm (`ProductList`): Sidebar bộ lọc `280px` + Lưới sản phẩm `1 col (mobile) -> 2 cols (640px) -> 3 cols (1024px) -> 4 cols (1280px)` với khoảng cách `gap-5` (`20px`).
  - Trang chủ (`Home`): **Editorial Bento Showcase Grid** 12 cột, loại bỏ hoàn toàn hiệu ứng hạt mạng nơ-ron (neural particle canvas) gây rối mắt.
  - Quản trị (`AdminLayout`): Sidebar cố định `240px` (`bg-white dark:bg-[#0d111a]`) + Khu vực nội dung chính `bg-slate-50 dark:bg-[#080b12]` theo chuẩn **InventoryPro**.

---

## 4. Quy chuẩn Component Dùng Chung

1. **Buttons (`.btn`, `.btn-primary`, `.btn-outline`, `.btn-ghost`):**
   - Chiều cao tiêu chuẩn `40px` (`py-2.5 px-4`), bo góc `rounded-xl` (`12px`), hiệu ứng nhấn `active:scale-[0.98]`, có trạng thái `disabled:opacity-50` và `focus-visible:ring-2`.
2. **Inputs & Selects (`.input`):**
   - Tự động chuyển màu nền `bg-white dark:bg-slate-900`, chữ `text-slate-900 dark:text-slate-100`, viền `border-slate-200 dark:border-slate-700`, khi focus có `ring-4 ring-brand/10`.
3. **Product Card (`ProductCard.jsx`):**
   - Khung ảnh tỷ lệ chuẩn, nền sáng/tối tách bạch (`bg-slate-50 dark:bg-slate-800/70`), hiển thị tối đa 4 chip thông số quan trọng nhất (CPU, RAM, SSD, Màn hình), giá bán dùng font mono nổi bật, nút **"Thêm vào giỏ"** và **"So sánh"** đặt trực diện.
4. **Comparison Matrix (`Compare.jsx`):**
   - Bố cục bảng ma trận đối chiếu ngang (Side-by-side Spec Comparison Table), hỗ trợ ghim thanh tiêu đề sản phẩm khi cuộn, công tắc **"Chỉ hiện điểm khác biệt" (Hide identical rows)** và đánh dấu thông số vượt trội.
5. **3D PC Configurator (`PC3DBuilder`):**
   - Sử dụng **100% mô hình 3D `.glb` thực tế** từ kho `mohinhAI` (`/models/real/`) thông qua `FitGLB.jsx` và `realModels.js`:
     - Bảo toàn nguyên bản vật liệu PBR, độ trong suốt kính cường lực (`transparent`, `opacity`), lưới tổ ong alpha-cutout và decal thương hiệu gốc của file GLTF.
     - Định vị tọa độ giải phẫu học chính xác 1:1 cho Mainboard, CPU, RAM Dual-Channel, GPU PCIe x16, M.2 NVMe, Nguồn PSU, Quạt tản nhiệt Case (`computer_cooler_pc_fan.glb`) và Tản nhiệt nước AIO 360mm thực tế (`corsair_h150i_elitie_cpu_liquid_cooler.glb`).
