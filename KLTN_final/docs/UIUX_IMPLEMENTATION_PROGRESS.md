# LAPTOPAI — TIẾN ĐỘ TRIỂN KHAI NÂNG CẤP UI/UX (IMPLEMENTATION PROGRESS)

Tài liệu này ghi nhận chi tiết toàn bộ các hạng mục tái thiết kế và sửa lỗi gốc rễ đã được triển khai trực tiếp vào source code của dự án **LaptopAI** và đồng bộ lên container `laptopai-frontend-1` (`http://localhost:8080`).

---

## Phase 1: Tái kiến trúc Design System & Loại bỏ "AI-Slop" (Hoàn tất 100%)

- **[x] Loại bỏ nền hạt mạng nơ-ron toàn cục (`TechInteractiveCanvas`):**
  - Gỡ bỏ `TechInteractiveCanvas` khỏi `client/src/App.jsx` để chấm dứt tình trạng giao diện nhìn giống template AI tự sinh và tăng tốc độ dựng hình (FPS) trên trình duyệt.
- **[x] Chuẩn hóa Dual-Theme Tokens (`client/src/assets/styles/main.css` & `client/tailwind.config.js`):**
  - Thiết lập hệ màu tương phản cao cho cả Light Mode (`#f8fafc` / `#ffffff`) và Dark Mode (`#0b0f19` / `#111827` / `#111624`), đảm bảo tỷ lệ tương phản chữ đạt chuẩn WCAG 2.2 AA.
- **[x] Sửa lỗi hệ thống thông báo (`client/src/context/ToastContext.jsx`):**
  - Bổ sung icon `AlertTriangle` và style cho trạng thái `warning` (vốn bị thiếu khiến các toast cảnh báo bị mất nền và viền), đồng thời bổ sung class `dark:` cho cả 4 loại thông báo (`success`, `error`, `warning`, `info`).

---

## Phase 2: Nâng cấp Trải nghiệm Mua sắm & So sánh Sản phẩm (Hoàn tất 100%)

- **[x] Trang chủ Bento Showcase (`client/src/pages/Home.jsx`):**
  - Thiết kế bố cục Editorial Bento Grid hiện đại, làm nổi bật sản phẩm thực tế, thông số kỹ thuật cốt lõi và lối tắt vào phòng máy 3D PC Builder.
- **[x] Thẻ sản phẩm & Danh sách sản phẩm (`client/src/components/ProductCard/ProductCard.jsx`, `client/src/pages/ProductList.jsx`):**
  - Tối ưu hiển thị Dual-Theme theo đúng mẫu tham chiếu Light/Dark Mode: khung ảnh sản phẩm sạch sẽ, 4 chip thông số phần cứng nổi bật, giá tiền font mono, nút thêm vào giỏ và so sánh trực quan.
- **[x] Bảng Ma trận So sánh Sản phẩm (`client/src/pages/Compare.jsx`):**
  - Thiết kế lại theo chuẩn bảng đối chiếu ngang (Side-by-Side Spec Matrix) với cột thuộc tính cố định bên trái, các cột sản phẩm đối xứng, nút thêm vào giỏ ngay trên đầu mỗi cột, công tắc **"Chỉ hiện điểm khác biệt"** và tự động高亮 (highlight) thông số vượt trội.
- **[x] Chi tiết sản phẩm, Trả góp & Đặt trước (`client/src/pages/ProductDetail.jsx`, `InstallmentCalculator.jsx`, `PreOrderModal.jsx`):**
  - Chuẩn hóa hoàn toàn giao diện Dark/Light Mode cho công cụ tính trả góp và hộp thoại đăng ký nhận thông báo khi hết hàng.
- **[x] Danh sách yêu thích & Tư vấn nhanh (`client/src/pages/Wishlist.jsx`, `client/src/components/SpecQuiz/SpecQuizModal.jsx`):**
  - Sửa lỗi đường dẫn danh mục gợi ý trong `Wishlist.jsx` về đúng các category hợp lệ của hệ thống (`laptop`, `linhkien`, `monitor`, `accessory`) với icon `lucide-react`.
  - Cập nhật `SpecQuizModal.jsx` truyền trực tiếp bộ lọc query params khi điều hướng sang `/products`.

---

## Phase 3: Hiệu chỉnh Chân thực 100% Mô hình `.glb` trong 3D PC Builder (Hoàn tất 100%)

- **[x] Bảo toàn vật liệu PBR, kính trong suốt & decal gốc (`client/src/components/PC3DBuilder/FitGLB.jsx`):**
  - Giữ nguyên thuộc tính `transparent`, `opacity`, `depthWrite` gốc của file `.glb` (khôi phục mặt kính trong suốt của `lain_li_pc_case.glb`, lưới quạt alpha-cutout của nguồn `m1000_inspired_by_corsair_hx1000_free.glb`, và logo Corsair trên `corsair_h150i_elitie_cpu_liquid_cooler.glb`).
  - Loại bỏ hoàn toàn hiệu ứng phủ màu xanh cyan (`#22d3ee`) lên toàn bộ mô hình khi chọn/hover.
  - Giới hạn regex `_isRGB` bằng ranh giới từ `/\b(rgb|argb|led|lightbar|diffuser|neon)\b/i` để không làm phát sáng nhầm các vật liệu có chữ "Light" như `LightGreen`.
  - Ẩn 2 thanh mesh thừa (`Object_196`, `Object_198`) trong `corsair_dominator_rgb_ram.glb` để thanh RAM có đúng độ dày thực tế 30mm.
- **[x] Khôi phục Tản nhiệt nước AIO 360mm thực tế (`client/src/components/PC3DBuilder/CoolerModel.jsx`):**
  - Sử dụng trực tiếp mô hình 3D thực tế `corsair_h150i_elitie_cpu_liquid_cooler.glb` cho cả cụm Block bơm Corsair iCUE (đặt tại socket CPU) và cụm Két nước Radiator 360mm + 3 quạt Corsair (gắn trên nóc case), nối bằng ống dẫn nước mềm mại.
- **[x] Hiệu chỉnh màu sắc & vị trí giải phẫu học của Quạt Case (`CaseFan.jsx`, `CaseModel.jsx`):**
  - Giữ nguyên màu đen nhám PBR gốc của `computer_cooler_pc_fan.glb` (không nhuộm cam lên thân và cánh quạt), chỉ hiển thị vòng LED ARGB tinh tế bên trong khung quạt.
  - Đặt 2 quạt hút gió mặt trước vào đúng tâm 2 ô thoáng trên/dưới (`[0.83, 0.61, 0.02]` và `[0.83, -0.13, 0.02]`), tránh hoàn toàn thanh giằng ngang của case NZXT (`Y = 0.20..0.30`).
  - Đặt quạt thoát gió mặt sau vào đúng tâm vùng lưới tổ ong (`[-1.04, 0.62, 0.16]`).
- **[x] Chuẩn hóa góc xoay 45 mô hình `.glb` (`client/src/data/realModels.js`):**
  - Kiểm tra bounding box 3 chiều và hiệu chỉnh chính xác góc xoay (`orient`, `orientV`, `fitAxis`, `fitSize`) cho toàn bộ Mainboard, CPU, Tản khí, RAM, GPU, PSU và Case trong kho `mohinhAI`.

---

## Phase 4: Đồng bộ Trung tâm Bảo hành, Theo dõi Đơn hàng, Chatbot & Admin InventoryPro (Hoàn tất 100%)

- **[x] Trung tâm Bảo hành điện tử (`client/src/pages/Warranty.jsx`):**
  - Hoàn thiện giao diện Dual-Theme Sáng/Tối cho cả 4 tab (Tra cứu bảo hành, Thời hạn theo hãng, Trung tâm tiếp nhận, Đăng ký bảo hành) và khối FAQ, đảm bảo chữ không bao giờ bị chìm trên nền tối.
- **[x] Theo dõi đơn hàng (`client/src/pages/OrderHistory.jsx`):**
  - Thiết kế thanh tiến trình đơn hàng 4 bước trực quan, sử dụng 100% tiếng Việt chuẩn mực.
- **[x] Trợ lý AI (`client/src/pages/Chatbot.jsx`):**
  - Đồng bộ thương hiệu thành **LAPTOPAI Copilot** trên toàn bộ tiêu đề và câu hỏi gợi ý.
- **[x] Hệ thống Quản trị viên theo chuẩn InventoryPro (`client/src/pages/Admin/*`):**
  - Đồng bộ toàn bộ 8 trang quản trị (`Dashboard.jsx`, `Analytics.jsx`, `ManageProduct.jsx`, `ManageOrder.jsx`, `ManageUser.jsx`, `ManageCoupons.jsx`, `ManageReviews.jsx`, `ManageSupport.jsx`) sang phong cách **InventoryPro** (`bg-white dark:bg-[#111624] border-slate-200 dark:border-slate-800`), hỗ trợ đầy đủ cả chế độ Sáng và Tối.
