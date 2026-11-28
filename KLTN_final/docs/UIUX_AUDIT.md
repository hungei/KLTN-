# LAPTOPAI — BÁO CÁO KIỂM TOÁN CHUYÊN SÂU UI/UX (DEEP UI/UX AUDIT REPORT)

## 1. Tổng quan & Phương pháp Kiểm toán

Đội ngũ phát triển đã tiến hành kiểm toán toàn diện 100% source code frontend (`client/src/pages/*`, `client/src/components/*`, `client/src/context/*`, `client/src/assets/styles/main.css`) và kiểm thử trực quan trên môi trường Docker thực tế (`http://localhost:8080`).

Mục tiêu của đợt kiểm toán:
1. Tìm ra **nguyên nhân gốc rễ (Root Causes)** khiến một số khu vực giao diện từng được sửa trước đây vẫn mang cảm giác thiếu chân thực, xung đột chế độ Sáng/Tối (Light/Dark Mode) hoặc hiển thị mô hình 3D chưa tự nhiên.
2. Chuẩn hóa toàn bộ hệ thống theo định hướng **Modern Technology E-commerce** và 7 mẫu thiết kế tham chiếu của người dùng (Dual-Theme E-commerce Cards, Side-by-Side Spec Comparison Matrix, InventoryPro Admin Dashboard, Editorial Bento Hero, Clean Order Tracking, và Realistic 3D PC Builder).

---

## 2. Phân tích Nguyên nhân Gốc rễ tại các Khu vực Đã Sửa Nhiều Lần

### 2.1. Khu vực 1: Chức năng Build PC 3D (`client/src/components/PC3DBuilder/*` & `client/src/data/realModels.js`)

- **Hiện tượng lỗi trước khi xử lý dứt điểm:**
  1. **Quạt case và quạt radiator AIO bị nhuộm màu cam đục như nhựa đồ chơi:** Trong `CaseFan.jsx`, vòng lặp `traverse` từng ghi đè `m.color.set('#18181b')` kèm `m.emissive.set(rgbColor)` và `emissiveIntensity = 0.22` lên toàn bộ mesh của file `computer_cooler_pc_fan.glb`. Khi preset màu mặc định là `#ff7a00`, toàn bộ khung và cánh quạt bị phủ màu cam phát sáng giả tạo, làm mất hoàn toàn vân texture PBR đen nhám nguyên bản của mô hình.
  2. **Vị trí lắp quạt mặt trước và mặt sau bị lệch khỏi khung Case NZXT (`nzxt_type_pc_case_fully_functional_and__free.glb`):**
     - Qua phân tích tọa độ đỉnh (vertex bounding box) của file GLB, vách ngăn ngang màu đen của khung quạt trước nằm tại `Y = +0.20 .. +0.30`. Tuy nhiên `CaseModel.jsx` lại đặt 3 quạt trước tại `Y = 0.62, 0.24, -0.14`, khiến quạt giữa (`Y = 0.24`) đâm xuyên qua thanh chắn ngang của case.
     - Lưới tổ ong thoát gió mặt sau của case nằm ở nửa trên (`Y = +0.30 .. +0.95`, `Z = -0.177 .. +0.511`, tâm `Z = +0.167`), nhưng quạt sau lại bị đặt lệch về `Z = -0.18`.
  3. **Tản nhiệt nước AIO 360mm chưa dùng hết các cụm chi tiết trong file `.glb` thực tế:** Dù đã có file `corsair_h150i_elitie_cpu_liquid_cooler.glb` (19.7MB) trong thư mục `mohinhAI`, `CoolerModel.jsx` trước đó lại vẽ khối hộp (`boxGeometry`) cho két nước radiator trên nóc case khiến cụm tản nhiệt nhìn thô và không đồng bộ với block bơm.
  4. **Linh kiện bị biến thành màu xanh cyan trong suốt (hologram) khi chọn và mất kính trong suốt / logo decal:**
     - `FitGLB.jsx` từng ép `m.transparent = false; m.opacity = 1; m.depthWrite = true` cho mọi vật liệu, vô tình biến kính cường lực của `lain_li_pc_case.glb`, mặt lưới alpha-cutout của nguồn `m1000_inspired_by_corsair_hx1000_free.glb` và lớp decal logo Corsair của `corsair_h150i_elitie_cpu_liquid_cooler.glb` thành các khối đen đặc.
     - Ngoài ra, khi `selected` hoặc `hovered`, `FitGLB.jsx` cộng thêm màu `#22d3ee` (cyan) vào `m.emissive` của toàn bộ mô hình, làm cả bộ máy `dream_computer_setup.glb` biến thành khối hologram màu xanh ngọc.
     - Regex `_isRGB` dùng `/light/i` không có ranh giới từ (`\b`), làm vật liệu `LightGreen` (bo mạch PCB của CPU Ryzen 7 7800X3D) phát sáng neon.

- **Giải pháp kiến trúc đã triển khai:**
  - **Trong `FitGLB.jsx`:** Bảo toàn 100% thuộc tính `transparent`, `opacity`, `alphaMap`, `depthWrite` gốc của mọi vật liệu GLTF; bỏ hoàn toàn việc nhuộm màu cyan `HL` lên toàn bộ linh kiện khi chọn; siết chặt regex `_isRGB` thành `/\b(rgb|argb|led|lightbar|diffuser|neon)\b/i`; ẩn 2 thanh nền thừa (`Object_196`, `Object_198`) trong `corsair_dominator_rgb_ram.glb`.
  - **Trong `CoolerModel.jsx`:** Tải trực tiếp file thực tế `corsair_h150i_elitie_cpu_liquid_cooler.glb` cho cả 2 phần: tách cụm node Block bơm Corsair iCUE đặt lên socket CPU và cụm node Két nước Radiator 360mm + lá tản nhiệt + 3 quạt Corsair thực tế gắn lên trần case, nối với nhau bằng cặp ống dẫn nước bọc dù.
  - **Trong `CaseFan.jsx` & `CaseModel.jsx`:** Giữ nguyên 100% vật liệu PBR đen nhám gốc của `computer_cooler_pc_fan.glb` (`emissive = #000000`), chỉ hiển thị vòng LED ARGB mảnh bên trong lòng quạt; căn chỉnh quạt trước vào đúng tâm 2 khoang trống (`Y = +0.61` và `Y = -0.13`) và quạt sau vào đúng tâm lưới tổ ong (`[-1.04, 0.62, 0.16]`).
  - **Trong `realModels.js`:** Kiểm tra ma trận xoay của toàn bộ 45 file `.glb` bằng script Node/Three.js và hiệu chỉnh chính xác `orient`, `fitAxis`, `fitSize` cho từng model.

---

### 2.2. Khu vực 2: Xung đột Chế độ Sáng / Tối (Light & Dark Mode) và Nền Hạt AI

- **Hiện tượng lỗi trước khi xử lý:**
  1. Component `TechInteractiveCanvas.jsx` vẽ mạng lưới hạt chuyển động toàn màn hình kết hợp nhiều lớp blur tím/xanh tạo cảm giác "giao diện mẫu AI tạo tự động", làm giảm độ tương phản của chữ và gây mỏi mắt.
  2. Nhiều trang và hộp thoại quan trọng sử dụng class nền cố định `bg-white border-surface-200 text-ink` mà thiếu biến thể `dark:bg-slate-900 dark:border-slate-800 dark:text-white`, dẫn đến hiện tượng "mảng trắng chói lóa" khi người dùng bật Dark Mode hoặc chữ tối màu chìm trên nền tối:
     - `Warranty.jsx` (các tab Thời hạn bảo hành theo hãng, Trung tâm tiếp nhận, Đăng ký bảo hành và FAQ).
     - `PreOrderModal.jsx` và `InstallmentCalculator.jsx` trên trang Chi tiết sản phẩm.
     - Các trang Quản trị viên: `ManageCoupons.jsx`, `ManageReviews.jsx`, `ManageSupport.jsx`, dòng chi tiết mở rộng của `ManageOrder.jsx`, và menu thao tác của `ManageUser.jsx`.
  3. Hệ thống thông báo `ToastContext.jsx` chỉ định nghĩa style cho `success`, `error`, `info` mà **thiếu key `warning`**, khiến mọi lời gọi `addToast(..., 'warning')` (trong `Compare.jsx`, `Checkout.jsx`, `Warranty.jsx`, `PCBuilder.jsx`, `ManageCoupons.jsx`) hiển thị hộp thoại trong suốt không có nền và viền.

- **Giải pháp kiến trúc đã triển khai:**
  - Gỡ bỏ hoàn toàn `TechInteractiveCanvas` khỏi `App.jsx`, thay bằng hệ thống nền chuẩn thương mại điện tử (`#f8fafc` ở Light Mode và `#0b0f19` ở Dark Mode).
  - Bổ sung đầy đủ kiểu dáng `warning` (`AlertTriangle`) và hỗ trợ Dual-Theme Sáng/Tối cho `ToastContext.jsx`.
  - Đồng bộ 100% các trang `Home`, `ProductList`, `ProductDetail`, `Compare`, `Warranty`, `OrderHistory`, `Wishlist`, `Chatbot`, `PreOrderModal`, `InstallmentCalculator` và toàn bộ 8 trang `Admin` (`Dashboard`, `Analytics`, `ManageProduct`, `ManageOrder`, `ManageUser`, `ManageCoupons`, `ManageReviews`, `ManageSupport`) sang hệ thống màu Dual-Theme và chuẩn `InventoryPro` (`dark:bg-[#111624] dark:border-slate-800`).

---

### 2.3. Khu vực 3: Luồng Trải nghiệm Người dùng (UX Flows) & Tính Nhất quán Thương hiệu

- **Các điểm đứt gãy UX được phát hiện và khắc phục:**
  1. **Đường dẫn danh mục gợi ý trong `Wishlist.jsx`:** Trước đây trỏ tới `/products?category=gaming`, `do-hoa`, `mong-nhe`, `hoc-tap` — đây không phải mã danh mục hợp lệ của backend (`laptop`, `pc`, `linhkien`, `monitor`, `accessory`), khiến người dùng bấm vào bị trả về danh sách trống (0 sản phẩm), đồng thời dùng emoji thô (`🎮`, `🎨`). Đã chuyển sang các danh mục hợp lệ kèm icon `lucide-react` đồng bộ.
  2. **Hộp thoại Tư vấn nhanh `SpecQuizModal.jsx`:** Khi hoàn thành 3 câu hỏi trên Header, trước đây chỉ điều hướng tới `/products` kèm `location.state` mà không gắn query string lọc sản phẩm. Đã cập nhật để truyền trực tiếp query params (`/products?category=laptop&search=...`) giúp danh sách sản phẩm lọc ngay kết quả phù hợp.
  3. **Đồng nhất thương hiệu & ngôn ngữ:**
     - Thay thế các nhãn tiếng Tây Ban Nha thử nghiệm trước đây trong `OrderHistory.jsx` (`"Seguimiento de pedido"`, `"¡Hola!"`) bằng tiếng Việt chuẩn mực, trang trọng.
     - Đồng nhất tên trợ lý AI trong `Chatbot.jsx` từ `"TechShop AI Copilot"` thành **`"LAPTOPAI Copilot"`**, và thống nhất số tổng đài hỗ trợ kỹ thuật **`1900 6868`** trên toàn hệ thống (`Header`, `Footer`, `Warranty`, `Support`, `OrderHistory`).

---

## 3. Bảng Đánh giá Chi tiết Từng Trang Sau Cải tiến

| Trang / Khu vực | File chính | Trạng thái Visual & Dark/Light | Trạng thái UX & Accessibility |
| :--- | :--- | :--- | :--- |
| **Header & Navigation** | `Header.jsx`, `Footer.jsx` | Đạt chuẩn Dual-Theme, thanh điều hướng gọn, công tắc Sáng/Tối trực quan | Hỗ trợ tìm kiếm tức thời (autocomplete), phím tắt, `aria-label` đầy đủ |
| **Trang chủ (Home)** | `Home.jsx` | Bento Showcase hiện đại, ảnh sản phẩm sắc nét, không dùng nền hạt AI | Phân cấp rõ ràng: Hero -> Danh mục -> Flash Sale -> Sản phẩm nổi bật |
| **Danh sách sản phẩm** | `ProductList.jsx`, `ProductCard.jsx` | Thẻ sản phẩm thích ứng Sáng/Tối, thông số dạng chip rõ ràng | Bộ lọc đa tiêu chí, sắp xếp, phân trang, nút So sánh & Giỏ hàng 1 chạm |
| **Chi tiết sản phẩm** | `ProductDetail.jsx`, `PreOrderModal.jsx`, `InstallmentCalculator.jsx` | Hoàn thiện 100% Dark/Light mode cho cả bảng thông số, trả góp và đặt trước | Tính toán trả góp chính xác, đánh giá sao, sản phẩm tương tự |
| **So sánh sản phẩm** | `Compare.jsx` | Bảng ma trận so sánh ngang (Side-by-side Spec Table) chuẩn mẫu tham chiếu | Công tắc "Chỉ hiện điểm khác biệt", đánh dấu thông số tốt nhất, tìm thêm máy |
| **Xây dựng cấu hình & 3D PC** | `PCBuilder.jsx`, `PC3DBuilder/*`, `realModels.js` | **100% mô hình `.glb` thật** từ `mohinhAI`, vật liệu PBR & kính trong suốt chân thực | Kiểm tra tương thích Socket/RAM/PSU tự động, bóc tách linh kiện 3D mượt mà |
| **Trung tâm Bảo hành** | `Warranty.jsx` | Toàn bộ 4 tab & FAQ hiển thị sắc nét trên cả nền Sáng và Tối | Tra cứu nhanh theo SĐT/Mã đơn, tiến độ thời hạn bảo hành, gửi phiếu online |
| **Theo dõi đơn hàng** | `OrderHistory.jsx` | Timeline 4 bước trực quan, thẻ tóm tắt rõ ràng, ngôn ngữ tiếng Việt 100% | Cho phép lọc trạng thái, xem hóa đơn VAT, hủy đơn chờ xử lý |
| **Trợ lý AI (Chatbot)** | `Chatbot.jsx`, `ChatWidget.jsx` | Đồng bộ thương hiệu `LAPTOPAI Copilot`, khung chat Sáng/Tối tương phản cao | Streaming câu trả lời thời gian thực, gợi ý câu hỏi nhanh, sao chép 1 chạm |
| **Hệ thống Quản trị (Admin)** | `Dashboard.jsx`, `Analytics.jsx`, `Manage*.jsx` (8 trang) | Phong cách **InventoryPro** đồng nhất (`bg-white dark:bg-[#111624]`) trên cả 8 trang | Biểu đồ SVG/Donut trực quan, xuất CSV, in hóa đơn VAT, CRUD mượt mà |
