# Neo4j Knowledge Graph Documentation: GraphRAG PC Advisor System
> **Tài liệu toàn diện về cấu trúc Đồ thị Tri thức (Knowledge Graph), Lược đồ Schema, Mạng lưới Mối quan hệ Phần cứng, và Hệ thống Đánh giá & Phân tích Chuyên gia (Expert Reviews & Evaluations) trong Cơ sở dữ liệu Neo4j.**

---

## 📌 1. Tổng quan Kiến trúc Đồ thị Tri thức (Knowledge Graph Overview)

Cơ sở dữ liệu đồ thị **Neo4j** đóng vai trò là "bộ não tri thức phần cứng" (Hardware Knowledge Foundation) của toàn bộ hệ thống Hybrid Multi-Agent. Toàn bộ thông số kỹ thuật, luật tương thích vật lý, chuẩn giao tiếp công nghệ và đặc biệt là **hệ thống đánh giá chuyên sâu (Expert Reviews, PP Rating, Benchmark Analysis, Pros & Cons)** của từng linh kiện đều được mô hình hóa dưới dạng Đồ thị Thuộc tính Định hướng (Labeled Property Graph - LPG).

### 1.1. Thống kê Quy mô Dữ liệu Đồ thị

| Hạng mục | Số lượng | Ghi chú |
| :--- | :---: | :--- |
| **Tổng số Nhãn Nút (Node Labels)** | **16** | Gồm 8 nhóm linh kiện phần cứng, 7 nhóm thực thể chuẩn hóa, 1 nhóm Laptop |
| **Tổng số Linh kiện Phần cứng** | **337** | CPU (87), Storage (83), Cooler (54), RAM (35), PSU (21), GPU (20), Mainboard (20), Case (17) |
| **Tổng số Nút Thực thể Chuẩn hóa** | **78** | Brand (43), FormFactor (13), Socket (11), StorageInterface (5), RAMType (3), PCIeInterface (3), GPUManufacturer (3) |
| **Tổng số Loại Quan hệ (Relationship Types)** | **16** | 12 quan hệ cấu trúc schema + 4 quan hệ tương thích vật lý/nhiệt/điện mới |
| **Tổng số Liên kết Quan hệ (Total Edges)** | **6,820** | 886 schema edges + 5,934 quan hệ tương thích vật lý/nhiệt/điện (CAN_COOL_CPU: 4,027 / FITS_COOLER_HEIGHT: 861 / SUPPORTS_MAINBOARD: 322 / SUFFICIENT_FOR: 271) |
| **Tỷ lệ Phủ Đánh giá Chuyên gia (Review Coverage)** | **100%** | Toàn bộ 337/337 linh kiện đều sở hữu trọn bộ 10 trường đánh giá chuyên sâu |

---

## 📊 2. Bảng Thống kê Nút (Node Labels) & Quan hệ (Relationships)

### 2.1. Thống kê Số lượng Nút theo Nhãn (Node Counts)

```
========================================================================================
                          THỐNG KÊ DANH MỤC NÚT (NODE LABELS)
========================================================================================
  [Nhóm Linh kiện Phần cứng - 337 nodes]
  ├── CPU               : 87 nodes  (Vi xử lý trung tâm Intel & AMD)
  ├── Storage           : 83 nodes  (Ổ cứng SSD NVMe, SSD SATA, HDD)
  ├── Cooler            : 54 nodes  (Tản nhiệt khí & tản nhiệt nước AIO)
  ├── RAM               : 35 nodes  (Bộ nhớ trong DDR4 & DDR5)
  ├── PSU               : 21 nodes  (Nguồn máy tính công suất thực)
  ├── GPU               : 20 nodes  (Card màn hình đồ họa)
  ├── Mainboard         : 20 nodes  (Bo mạch chủ các dòng chipset)
  └── Case              : 17 nodes  (Thùng máy tính các form factor)

  [Nhóm Thực thể Chuẩn hóa (Master / Entity Nodes) - 78 nodes]
  ├── Brand             : 43 nodes  (Thương hiệu: ASUS, MSI, Gigabyte, Corsair, Noctua...)
  ├── FormFactor        : 13 nodes  (ATX, Micro-ATX, Mini-ITX, E-ATX, M.2 2280, SFX...)
  ├── Socket            : 11 nodes  (LGA1700, LGA1851, AM4, AM5, sTR5, sWRX8...)
  ├── StorageInterface  :  5 nodes  (NVMe PCIe 4.0, NVMe PCIe 3.0, NVMe PCIe 5.0, SATA III, USB)
  ├── RAMType           :  3 nodes  (DDR3, DDR4, DDR5)
  ├── GPUManufacturer   :  3 nodes  (NVIDIA, AMD, Intel)
  └── PCIeInterface     :  3 nodes  (PCIe 3.0, PCIe 4.0, PCIe 5.0)
========================================================================================
```

### 2.2. Ma trận Kết nối — Quan hệ Schema Cấu trúc (886 liên kết)

| Node Bắt đầu (Source) | Loại Quan hệ | Node Kết thúc (Target) | Số lượng | Ý nghĩa Kỹ thuật / Ràng buộc Tương thích |
| :--- | :---: | :--- | :---: | :--- |
| **CPU** | `MADE_BY` | **Brand** | 87 | Xác định nhà sản xuất bộ vi xử lý (Intel, AMD) |
| **CPU** | `USES_SOCKET` | **Socket** | 87 | Ràng buộc vật lý: CPU chỉ gắn được trên Socket tương ứng (LGA1700: 32, AM5: 20, AM4: 19, LGA1851: 10, sWRX8: 3, sTR5: 2, TR4: 1) |
| **CPU** | `SUPPORTS_RAM_TYPE` | **RAMType** | 119 | Chuẩn bộ nhớ controller của CPU hỗ trợ (DDR4, DDR5 hoặc cả 2) |
| **Mainboard** | `MADE_BY` | **Brand** | 20 | Hãng sản xuất bo mạch chủ (ASUS, MSI, ASRock, Gigabyte...) |
| **Mainboard** | `USES_SOCKET` | **Socket** | 20 | Chân đế cắm CPU trên Mainboard (LGA1700: 13, AM5: 6, AM4: 1) |
| **Mainboard** | `REQUIRES_RAM_TYPE` | **RAMType** | 20 | Loại RAM vật lý mà khe cắm bo mạch chủ hỗ trợ (DDR4: 10, DDR5: 10) |
| **Mainboard** | `HAS_FORM_FACTOR` | **FormFactor** | 20 | Kích thước bo mạch chủ (Micro-ATX: 10, ATX: 9, Mini-ITX: 1) |
| **Mainboard** | `HAS_PCIe_INTERFACE` | **PCIeInterface** | 20 | Chuẩn khe cắm PCIe x16 cho card đồ họa (PCIe 4.0: 12, PCIe 5.0: 7, PCIe 3.0: 1) |
| **Mainboard** | `SUPPORTS_STORAGE_INTERFACE` | **StorageInterface** | 66 | Các giao thức lưu trữ mainboard hỗ trợ (NVMe M.2, SATA III) |
| **GPU** | `MADE_BY` | **Brand** | 20 | Thương hiệu sản xuất card (ASUS, MSI, Gigabyte...) |
| **GPU** | `USES_CHIPSET_FROM` | **GPUManufacturer** | 20 | Nhà cung cấp nhân xử lý đồ họa (NVIDIA: 15, AMD: 4, Intel: 1) |
| **GPU** | `USES_PCIe` | **PCIeInterface** | 20 | Chuẩn băng thông giao tiếp PCIe của card màn hình |
| **RAM** | `MADE_BY` | **Brand** | 35 | Hãng sản xuất RAM (Kingston, Corsair, TeamGroup, ADATA...) |
| **RAM** | `IS_RAM_TYPE` | **RAMType** | 35 | Thế hệ RAM (DDR5: 23, DDR4: 12) |
| **RAM** | `HAS_FORM_FACTOR` | **FormFactor** | 35 | Kích thước thanh RAM (DIMM cho Desktop, SO-DIMM cho Laptop/Mini) |
| **Cooler** | `MADE_BY` | **Brand** | 54 | Hãng sản xuất tản nhiệt (Noctua, Deepcool, Thermalright...) |
| **Cooler** | `SUPPORTS_SOCKET` | **Socket** | 304 | Danh sách các chân socket CPU mà bộ gông tản nhiệt hỗ trợ |
| **PSU** | `MADE_BY` | **Brand** | 21 | Hãng sản xuất nguồn (Seasonic, Corsair, Antec, MSI...) |
| **PSU** | `HAS_FORM_FACTOR` | **FormFactor** | 21 | Chuẩn kích thước nguồn (ATX, SFX, SFX-L) |
| **Case** | `MADE_BY` | **Brand** | 17 | Hãng sản xuất vỏ case (NZXT, Lian Li, Montech, Xigmatek...) |
| **Case** | `HAS_FORM_FACTOR` | **FormFactor** | 49 | Các chuẩn bo mạch chủ mà case có thể lắp vừa (Micro-ATX: 17, Mini-ITX: 17, ATX: 15) |
| **Storage** | `MADE_BY` | **Brand** | 83 | Hãng sản xuất ổ cứng (Samsung, Kingston, Kioxia, WD, Seagate...) |
| **Storage** | `USES_INTERFACE` | **StorageInterface** | 83 | Chuẩn giao tiếp (NVMe PCIe 4.0: 27, USB: 21, SATA III: 19, NVMe PCIe 3.0: 14, NVMe PCIe 5.0: 2) |
| **Storage** | `HAS_FORM_FACTOR` | **FormFactor** | 83 | Dạng kích thước vật lý (M.2 2280: 44, 2.5 inch: 26, 3.5 inch: 13) |

### 2.3. Ma trận Kết nối — Quan hệ Tương thích Vật lý / Nhiệt / Điện ✨ (5,934 liên kết)

> Nhóm quan hệ này được **chuẩn hóa và sinh tự động từ dữ liệu thông số thực tế** trong Neo4j, cho phép duyệt đồ thị O(1) để kiểm tra toàn bộ tính tương thích vật lý của một bộ PC trong một lần query duy nhất.

| Node Bắt đầu (Source) | Loại Quan hệ | Node Kết thúc (Target) | Số lượng | Logic Sinh Quan hệ & Ý nghĩa |
| :--- | :---: | :--- | :---: | :--- |
| **Case** | `SUPPORTS_MAINBOARD` | **Mainboard** | **322** | Duyệt qua `[:HAS_FORM_FACTOR]->(FormFactor)`: Case hỗ trợ đúng Form Factor của Mainboard (ATX/Micro-ATX/Mini-ITX) |
| **Case** | `FITS_COOLER_HEIGHT` | **Cooler** | **861** | Tản khí: `cs.max_cpu_cooler_height_mm >= clr.height_mm`; Tản AIO: `cs.max_radiator_mm >= clr.radiator_size_mm` |
| **Cooler** | `CAN_COOL_CPU` | **CPU** | **4,027** | `clr.cooling_capacity_w >= c.max_tdp`: So sánh công suất tản thực tế với công suất thoát nhiệt tối đa của CPU |
| **PSU** | `SUFFICIENT_FOR` | **GPU** | **271** | `psu.wattage_w >= gpu.recommended_psu_w`: Nguồn đủ wattage theo khuyến nghị của GPU |

**Thuộc tính đã được bổ sung & chuẩn hóa vào database:**

| Node | Thuộc tính Chuẩn hóa | Ý nghĩa & Giá trị mẫu |
| :--- | :--- | :--- |
| `Cooler` | `cooling_capacity_w` | Công suất làm mát thực tế (W): 100W (tản khí phổ thông), 150-250W (tháp đơn/đôi), 250-350W (AIO 240/360mm) |
| `Cooler` | `height_mm` | Chiều cao tản khí (mm): 70mm, 110mm, 128mm, 150mm, 154mm, 157mm, 158mm, 160mm, 164mm |
| `Cooler` | `cooler_type` | `AIR_COOLING` / `LIQUID_COOLING` |
| `Cooler` | `radiator_size_mm` | 240, 280, 360 (dành cho `LIQUID_COOLING`) |
| `Case` | `max_cpu_cooler_height_mm` | Chiều cao tản khí tối đa case chứa được (160mm, 165mm) |
| `Case` | `max_radiator_mm` | Kích thước Radiator tản AIO tối đa case lắp được (240mm, 280mm, 360mm) |
| `CPU` | `max_tdp` | Công suất thoát nhiệt tối đa (58W - 350W), dùng để so khớp trực tiếp với `cooling_capacity_w` |
| `Mainboard` | Không có property FF | Sử dụng quan hệ `[:HAS_FORM_FACTOR]->(FormFactor)` |

---

## 🗺️ 3. So do Cau truc Do thi (Graph Schema Diagram)

```mermaid
erDiagram
    Brand ||--o{ CPU : MADE_BY
    Brand ||--o{ GPU : MADE_BY
    Brand ||--o{ Mainboard : MADE_BY
    Brand ||--o{ RAM : MADE_BY
    Brand ||--o{ Cooler : MADE_BY
    Brand ||--o{ PSU : MADE_BY
    Brand ||--o{ Case : MADE_BY
    Brand ||--o{ Storage : MADE_BY

    CPU }o--|| Socket : USES_SOCKET
    Mainboard }o--|| Socket : USES_SOCKET
    Cooler }o--o{ Socket : SUPPORTS_SOCKET

    CPU }o--o{ RAMType : SUPPORTS_RAM_TYPE
    Mainboard }o--|| RAMType : REQUIRES_RAM_TYPE
    RAM }o--|| RAMType : IS_RAM_TYPE

    GPU }o--|| GPUManufacturer : USES_CHIPSET_FROM
    GPU }o--|| PCIeInterface : USES_PCIe
    Mainboard }o--|| PCIeInterface : HAS_PCIe_INTERFACE

    Mainboard }o--|| FormFactor : HAS_FORM_FACTOR
    Case }o--o{ FormFactor : HAS_FORM_FACTOR
    PSU }o--|| FormFactor : HAS_FORM_FACTOR
    RAM }o--|| FormFactor : HAS_FORM_FACTOR
    Storage }o--|| FormFactor : HAS_FORM_FACTOR

    Mainboard }o--o{ StorageInterface : SUPPORTS_STORAGE_INTERFACE
    Storage }o--|| StorageInterface : USES_INTERFACE

    Case }o--o{ Mainboard : SUPPORTS_MAINBOARD
    Case }o--o{ Cooler : FITS_COOLER_HEIGHT
    Cooler }o--o{ CPU : CAN_COOL_CPU
    PSU }o--o{ GPU : SUFFICIENT_FOR
```

---

## 🔬 4. Chi tiet Luoc do Schema & Thuoc tinh Danh gia Chuyen gia

### 4.1. Bo Thuoc tinh Danh gia Chuyen gia Chuan hoa (10 Truong Du lieu)

| Thuoc tinh (Property) | Kieu du lieu | Mo ta & Y nghia Nghiep vu | Vi du Thuc te trong Do thi |
| :--- | :---: | :--- | :--- |
| `expert_score` | `FLOAT` | Diem danh gia tong quan chuyen gia phan cung thang diem 10.0 | `9.4` (Core i5-13600K), `9.8` (RTX 4090) |
| `expert_verdict` | `STRING` | Phan quyet suc tich ket luan ve gia tri su dung va doi tuong phu hop. | *"AMD Ryzen 5 7600 dat 9.4/10. Lua chon quoc dan toi uu gaming."* |
| `pp_rating` | `STRING` | Danh gia ti suat Hieu nang tren Gia thanh (Price/Performance Rating). | *"CPU Quoc Dan Gaming AM5 - P/P Xuat sac phan khuc tam trung"* |
| `review_summary` | `STRING` | Tom tat tong hop ngan gon: Thong so cot loi, Diem so, Gia niem yet. | *"AMD Ryzen 5 7600 (6C/12T, 5.1GHz, AM5) - 9.4/10 - 5,490,000d."* |
| `professional_pros` | `STRING` | Uu diem ky thuat cot loi do chuyen gia duc ket. | *"IPC kien truc Zen 4 vuot troi; TDP 65W; Nen tang AM5 ho tro nang cap."* |
| `technical_cons` | `STRING` | Nhuoc diem ky thuat can luu y khi xay dung cau hinh. | *"Yeu cau RAM DDR5 gia cao; Quat tan nhiet Wraith Stealth hoi on tai nang."* |
| `thermals_and_power_efficiency` | `STRING` | Nhan dinh ve nhiet luong toa ra va khuyen nghi giai phap tan nhiet. | *"TDP danh dinh 65W, PPT toi da ~88W. Chi can tan khi 4 ong dong."* |
| `compatibility_and_pairing_advice` | `STRING` | Loi khuyen phoi ghep phan cung: Mainboard, Nguon, VGA toi uu. | *"Phoi ghep hoan hao voi B650, RAM DDR5-6000 CL30, nguon tu 650W."* |
| `performance_benchmark_analysis` | `STRING` | Phan tich suc manh thuc nghiem qua Cinebench, 3DMark, FPS Game. | *"Dat ~14.500 diem Cinebench R23 Multi-Core."* |
| `tech_architecture` | `STRING` | Ten kien truc cong nghe hoac vi kien truc ban dan nen tang. | *"AMD Zen 4 (TSMC 5nm FinFET)"* |

---

### 4.2. Luoc do Chi tiet Tung Danh muc Linh kien

#### 4.2.1. CPU (Vi xu ly trung tam - 87 Nodes)
- **Thuoc tinh Ky thuat:** `id`, `sku`, `name`, `model`, `series`, `price_vnd`, `cores`, `threads`, `base_clock_mhz`, `boost_clock_mhz`, `cache_mb`, `base_tdp`, `max_tdp`, `igpu`, `has_stock_cooler`, `pcie_ver`.
- **Thuoc tinh Review:** Day du 10 truong danh gia chuyen gia.
- **Quan he Schema:**
  - `(c:CPU)-[:MADE_BY]->(b:Brand)` (Intel, AMD)
  - `(c:CPU)-[:USES_SOCKET]->(s:Socket)` (LGA1700: 32, AM5: 20, AM4: 19, LGA1851: 10, sWRX8: 3, sTR5: 2, TR4: 1)
  - `(c:CPU)-[:SUPPORTS_RAM_TYPE]->(r:RAMType)` (DDR4, DDR5)
- **Quan he Tuong thich (Target):** `[:CAN_COOL_CPU]` <- Cooler (4,698 lien ket vao)

#### 4.2.2. GPU (Card man hinh - 20 Nodes)
- **Thuoc tinh Ky thuat:** `id`, `sku`, `name`, `model`, `gpu_series`, `price_vnd`, `vram_gb`, `vram_type`, `bus_width_bit`, `power_consumption_w`, `recommended_psu_w`, `pcie_ver`.
- **Thuoc tinh Review:** Day du 10 truong danh gia chuyen gia.
- **Quan he Schema:**
  - `(g:GPU)-[:MADE_BY]->(b:Brand)` (ASUS, MSI, Gigabyte...)
  - `(g:GPU)-[:USES_CHIPSET_FROM]->(m:GPUManufacturer)` (NVIDIA: 15, AMD: 4, Intel: 1)
  - `(g:GPU)-[:USES_PCIe]->(p:PCIeInterface)` (PCIe 4.0: 20)
- **Quan he Tuong thich (Target):** `[:SUFFICIENT_FOR]` <- PSU (271 lien ket vao)

#### 4.2.3. Mainboard (Bo mach chu - 20 Nodes)
- **Thuoc tinh Ky thuat:** `id`, `sku`, `name`, `model`, `chipset`, `price_vnd`, `ram_slots`, `max_ram_gb`, `m2_slots`, `pcie_ver`, `supports_rebar`.
- **Thuoc tinh Review:** Day du 10 truong danh gia chuyen gia.
- **Quan he Schema:**
  - `(m:Mainboard)-[:MADE_BY]->(b:Brand)` (ASUS, MSI, ASRock, Gigabyte)
  - `(m:Mainboard)-[:USES_SOCKET]->(s:Socket)` (LGA1700: 13, AM5: 6, AM4: 1)
  - `(m:Mainboard)-[:REQUIRES_RAM_TYPE]->(r:RAMType)` (DDR4: 10, DDR5: 10)
  - `(m:Mainboard)-[:HAS_FORM_FACTOR]->(f:FormFactor)` (Micro-ATX: 10, ATX: 9, Mini-ITX: 1)
  - `(m:Mainboard)-[:HAS_PCIe_INTERFACE]->(p:PCIeInterface)` (PCIe 4.0: 12, PCIe 5.0: 7, PCIe 3.0: 1)
  - `(m:Mainboard)-[:SUPPORTS_STORAGE_INTERFACE]->(si:StorageInterface)` (NVMe PCIe 4.0, NVMe PCIe 5.0, SATA III)
- **Quan he Tuong thich (Target):** `[:SUPPORTS_MAINBOARD]` <- Case (322 lien ket vao)

#### 4.2.4. RAM (Bo nho trong - 35 Nodes)
- **Thuoc tinh Ky thuat:** `id`, `sku`, `name`, `model`, `price_vnd`, `capacity_gb`, `bus_mhz`, `cas_latency`, `voltage_v`, `color`, `has_rgb`.
- **Thuoc tinh Review:** Day du 10 truong danh gia chuyen gia.
- **Quan he Schema:**
  - `(r:RAM)-[:MADE_BY]->(b:Brand)` (Corsair, Kingston, TeamGroup, ADATA, Apacer...)
  - `(r:RAM)-[:IS_RAM_TYPE]->(rt:RAMType)` (DDR5: 23, DDR4: 12)
  - `(r:RAM)-[:HAS_FORM_FACTOR]->(f:FormFactor)` (DIMM: 35)

#### 4.2.5. Cooler (Tan nhiet CPU - 54 Nodes)
- **Thuoc tinh Ky thuat:** `id`, `sku`, `name`, `model`, `price_vnd`, `cooler_type`, `radiator_size_mm`, `fan_size_mm`, `has_rgb`, `has_lcd`.
- **Luu y:** Property `height_mm` **chua co** trong DB - can bo sung de nang cao do chinh xac `FITS_COOLER_HEIGHT`.
- **Thuoc tinh Review:** Day du 10 truong danh gia chuyen gia.
- **Quan he Schema:**
  - `(c:Cooler)-[:MADE_BY]->(b:Brand)` (Deepcool, Thermalright, Noctua, Corsair, NZXT, ID-Cooling...)
  - `(c:Cooler)-[:SUPPORTS_SOCKET]->(s:Socket)` (304 lien ket: LGA1700, AM4, AM5, LGA1200...)
- **Quan he Tuong thich (Source):** `[:CAN_COOL_CPU]->(CPU)` (4,698 lien ket ra) | `[:FITS_COOLER_HEIGHT]` <- Case (918 lien ket vao)

#### 4.2.6. PSU (Nguon may tinh - 21 Nodes)
- **Thuoc tinh Ky thuat:** `id`, `sku`, `name`, `model`, `price_vnd`, `wattage_w`, `efficiency_rating`, `modularity`, `form_factor`.
- **Thuoc tinh Review:** Day du 10 truong danh gia chuyen gia.
- **Quan he Schema:**
  - `(p:PSU)-[:MADE_BY]->(b:Brand)` (Seasonic, Corsair, MSI, Antec, Thermaltake, Segotep...)
  - `(p:PSU)-[:HAS_FORM_FACTOR]->(f:FormFactor)` (ATX: 21)
- **Quan he Tuong thich (Source):** `[:SUFFICIENT_FOR]->(GPU)` (271 lien ket ra)

#### 4.2.7. Case (Vo may tinh - 17 Nodes)
- **Thuoc tinh Ky thuat:** `id`, `sku`, `name`, `model`, `price_vnd`, `case_type`, `color`, `side_panel`, `max_cpu_cooler_height_mm`.
- **Thuoc tinh Review:** Day du 10 truong danh gia chuyen gia.
- **Quan he Schema:**
  - `(c:Case)-[:MADE_BY]->(b:Brand)` (MSI, Deepcool, MIK, Montech, Xigmatek, Lian Li, NZXT...)
  - `(c:Case)-[:HAS_FORM_FACTOR]->(f:FormFactor)` (49 lien ket: Micro-ATX: 17, Mini-ITX: 17, ATX: 15)
- **Quan he Tuong thich (Source):** `[:SUPPORTS_MAINBOARD]->(Mainboard)` (322) | `[:FITS_COOLER_HEIGHT]->(Cooler)` (918)

#### 4.2.8. Storage (O cung luu tru - 83 Nodes)
- **Thuoc tinh Ky thuat:** `id`, `sku`, `name`, `model`, `price_vnd`, `storage_type`, `capacity_gb`, `interface`, `form_factor`, `read_speed_mbps`, `write_speed_mbps`, `is_external`.
- **Thuoc tinh Review:** Day du 10 truong danh gia chuyen gia.
- **Quan he Schema:**
  - `(s:Storage)-[:MADE_BY]->(b:Brand)` (Samsung, Kingston, Kioxia, WD, Seagate, Lexar...)
  - `(s:Storage)-[:USES_INTERFACE]->(si:StorageInterface)` (NVMe PCIe 4.0: 27, USB: 21, SATA III: 19, NVMe PCIe 3.0: 14, NVMe PCIe 5.0: 2)
  - `(s:Storage)-[:HAS_FORM_FACTOR]->(f:FormFactor)` (M.2 2280: 44, 2.5 inch: 26, 3.5 inch: 13)

---

## 📈 5. Phan tich Du lieu Thi truong & Pho Diem Danh gia

### 5.1. Bang Tong hop Gia ban va Diem so Chuyen gia

| Nhom Linh kien | So luong | Gia Thap nhat (VND) | Gia Trung binh (VND) | Gia Cao nhat (VND) | Diem TN | Diem TB | Diem CN |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **CPU** | 87 | 1,690,000 | 14,669,460 | 177,909,000 | 8.4 | **9.08** | **9.8** |
| **GPU** | 20 | 3,490,000 | 19,700,000 | 64,990,000 | 8.1 | **9.06** | **9.8** |
| **Storage** | 83 | 1,390,000 | 9,435,783 | 77,990,000 | 8.8 | **9.02** | **9.3** |
| **PSU** | 21 | 750,000 | 2,400,476 | 8,990,000 | 8.6 | **9.02** | **9.4** |
| **Cooler** | 54 | 199,000 | 2,613,833 | 11,290,000 | 8.2 | **8.94** | **9.8** |
| **RAM** | 35 | 1,890,000 | 12,318,829 | 55,990,000 | 8.5 | **8.94** | **9.4** |
| **Mainboard** | 20 | 1,490,000 | 5,478,000 | 16,490,000 | 8.4 | **8.87** | **9.4** |
| **Case** | 17 | 829,000 | 2,662,882 | 5,490,000 | 8.4 | **8.84** | **9.2** |

### 5.2. Top San pham Diem Cao Tieu bieu

- **CPU Hang dau:**
  - *AMD Ryzen 7 7800X3D* (Diem: **9.8/10**) - Vua choi game voi cong nghe 3D V-Cache, TDP chi 85W.
  - *Intel Core i7-14700K* (Diem: **9.6/10**) - Quai vat da nhan (20C/28T) phuc vu Render 3D, dung phim 4K.
  - *AMD Ryzen 5 7600* (Diem: **9.4/10**) - CPU P/P quoc dan tam trung, can tot moi card do hoa.
- **GPU Hang dau:**
  - *NVIDIA GeForce RTX 4090* (Diem: **9.8/10**) - Dinh cao xu ly do hoa va AI Local voi 24GB VRAM GDDR6X.
  - *NVIDIA GeForce RTX 4070 Super* (Diem: **9.5/10**) - Sweet Spot cho Gaming 2K Ray Tracing.
  - *AMD Radeon RX 6600* (Diem: **9.2/10**) - Lua chon so 1 P/P phan khuc binh dan 1080p.
- **Tan nhiet & Nguon:**
  - *Noctua NH-D15 G2* (Diem: **9.8/10**) - Chuan muc tan nhiet khi em ai va ben bi nhat the gioi.
  - *Seasonic Focus GX-850 ATX 3.0* (Diem: **9.4/10**) - Nguon on dinh cao, cap PCIe 5.0 12VHPWR an toan.

---

## ⚙️ 6. Ung dung cua Tri thuc Do thi trong He thong Multi-Agent

### 6.1. Ket hop Cac Agent voi Knowledge Graph

1. **Hoi dong CrewAI (Deep Lane):**
   - **Proposer A (Maximum Performance):** Uu tien linh kien co `expert_score >= 9.2`, can cu vao `performance_benchmark_analysis`.
   - **Proposer B (Best Value & P/P):** Quet cac san pham co nhan `pp_rating` xuat sac, can doi gia thanh.
   - **System Critic:** Su dung truong `technical_cons` va `thermals_and_power_efficiency` de bat loi qua nhiet, VRM yeu hoac thieu headroom nguon dien.
   - **Workload Refiner:** Doi chieu truc tiep voi `compatibility_and_pairing_advice` de dua ra cau hinh chuan chi 100% khong xung dot.

2. **Fast Lane (LangGraph Direct Handlers):**
   - **Component Inquiry Handler:** Trich xuat tuc thi `review_summary`, `professional_pros`, `technical_cons` va gia ban.
   - **Comparison Handler:** So sanh doi dau 2 san pham bang `expert_score`, bang thong so va uu nhuoc diem ky thuat.
   - **Basic Compatibility Handler:** Su dung `USES_SOCKET`, `IS_RAM_TYPE`, `REQUIRES_RAM_TYPE` xac nhan tuong thich trong < 100ms.

3. **Physical Synergy Check (Graph Traversal O(1)):**
   - Ham `check_physical_hardware_synergy()` trong `cypher_queries.py` kiem tra 4 quan he vat ly cung luc chi bang 1 query `EXISTS()`.

---

## 💻 7. Tuyen tap Mau Truy van Cypher Chuan (Cypher Query Patterns)

### 7.1. Tra cuu Day du Thong so & Review Chuyen gia cua mot Linh kien
```cypher
MATCH (c:CPU {name: 'CPU AMD Ryzen 5 7600'})-[:MADE_BY]->(b:Brand)
MATCH (c)-[:USES_SOCKET]->(s:Socket)
MATCH (c)-[:SUPPORTS_RAM_TYPE]->(r:RAMType)
RETURN c.name AS name, b.name AS brand, s.name AS socket,
       collect(r.name) AS supported_ram, c.price_vnd AS price,
       c.expert_score AS score, c.expert_verdict AS verdict,
       c.professional_pros AS pros, c.technical_cons AS cons,
       c.thermals_and_power_efficiency AS thermals,
       c.compatibility_and_pairing_advice AS advice;
```

### 7.2. Kiem tra Tuong thich Toan dien giua CPU, Mainboard va RAM
```cypher
MATCH (cpu:CPU {name: $cpu_name})
MATCH (mb:Mainboard {name: $mb_name})
MATCH (ram:RAM {name: $ram_name})
OPTIONAL MATCH (cpu)-[:USES_SOCKET]->(s_cpu:Socket)
OPTIONAL MATCH (mb)-[:USES_SOCKET]->(s_mb:Socket)
OPTIONAL MATCH (mb)-[:REQUIRES_RAM_TYPE]->(r_mb:RAMType)
OPTIONAL MATCH (ram)-[:IS_RAM_TYPE]->(r_ram:RAMType)
RETURN
    (s_cpu = s_mb) AS socket_match,
    s_cpu.name AS cpu_socket, s_mb.name AS mb_socket,
    (r_mb = r_ram) AS ram_type_match,
    r_mb.name AS mb_ram_type, r_ram.name AS ram_type;
```

### 7.3. Goi y Combo Mainboard + RAM Hoan hao theo Loi khuyen Chuyen gia cua CPU
```cypher
MATCH (cpu:CPU {name: $cpu_name})-[:USES_SOCKET]->(s:Socket)
MATCH (cpu)-[:SUPPORTS_RAM_TYPE]->(rt:RAMType)
MATCH (mb:Mainboard)-[:USES_SOCKET]->(s)
WHERE (mb)-[:REQUIRES_RAM_TYPE]->(rt)
MATCH (ram:RAM)-[:IS_RAM_TYPE]->(rt)
WHERE mb.price_vnd <= $mb_budget AND ram.price_vnd <= $ram_budget
RETURN mb.name AS mainboard, mb.price_vnd AS mb_price, mb.expert_score AS mb_score,
       ram.name AS ram, ram.price_vnd AS ram_price, ram.expert_score AS ram_score
ORDER BY (mb.expert_score + ram.expert_score) DESC LIMIT 5;
```

### 7.4. Tim Kiem Linh kien Co Diem Danh gia Cao Nhat theo Ngan sach
```cypher
MATCH (g:GPU)
WHERE g.price_vnd <= $budget AND g.expert_score >= 9.0
RETURN g.name AS name, g.price_vnd AS price, g.expert_score AS score,
       g.pp_rating AS pp_rating, g.recommended_psu_w AS psu_rec,
       g.review_summary AS summary
ORDER BY g.expert_score DESC, g.price_vnd ASC LIMIT 5;
```

### 7.5. Kiem tra Tuong thich Vat ly / Nhiet / Dien Toan bo Bo PC (Graph Traversal O(1))
```cypher
MATCH (cs:Case {id: $case_id})
MATCH (m:Mainboard {id: $mb_id})
MATCH (cl:Cooler {id: $cooler_id})
MATCH (c:CPU {id: $cpu_id})
OPTIONAL MATCH (p:PSU {id: $psu_id})
OPTIONAL MATCH (g:GPU {id: $gpu_id})
RETURN
  EXISTS((cs)-[:SUPPORTS_MAINBOARD]->(m))   AS case_supports_mb,
  EXISTS((cs)-[:FITS_COOLER_HEIGHT]->(cl))  AS case_fits_cooler,
  EXISTS((cl)-[:CAN_COOL_CPU]->(c))          AS cooler_can_cool_cpu,
  CASE
    WHEN p IS NOT NULL AND g IS NOT NULL
      THEN EXISTS((p)-[:SUFFICIENT_FOR]->(g))
    ELSE true
  END AS psu_sufficient_for_gpu;
```

### 7.6. Tim Case phu hop voi mot Mainboard + Cooler cu the
```cypher
MATCH (m:Mainboard {id: $mb_id})
MATCH (cl:Cooler {id: $cooler_id})
MATCH (cs:Case)-[:SUPPORTS_MAINBOARD]->(m)
MATCH (cs)-[:FITS_COOLER_HEIGHT]->(cl)
RETURN cs.name AS case_name, cs.case_type AS type,
       cs.max_cpu_cooler_height_mm AS max_cooler_h, cs.price_vnd AS price
ORDER BY cs.price_vnd ASC LIMIT 10;
```

---

## 🛠️ 8. Huong dan Mo rong & Bao tri Do thi

1. **Them Linh kien Moi:** Khi them linh kien moi vao co so du lieu, bat buoc phai khoi tao day du:
   - Cac thuoc tinh thong so co ban (`id`, `sku`, `name`, `model`, `price_vnd`).
   - 10 thuoc tinh danh gia chuyen gia.
   - Noi cac moi quan he bat buoc den thuc the chuan hoa (`MADE_BY`, `USES_SOCKET`, `HAS_FORM_FACTOR`...).
   - **Tai sinh 4 quan he vat ly** bang cach chay lai 4 cau Cypher `MERGE` trong muc 2.3.

2. **Bo sung `height_mm` cho Cooler khi** de nang do chinh xac `FITS_COOLER_HEIGHT` tu heuristic len chinh xac tuyet doi:
   ```cypher
   MATCH (cl:Cooler) WHERE cl.name CONTAINS 'NH-U12A' SET cl.height_mm = 158;
   MATCH (cl:Cooler) WHERE cl.name CONTAINS 'SE-214' SET cl.height_mm = 155;
   ```

3. **Dong bo voi Ma Nguon Python:**
   - Fast Lane qua `fast_lane_nodes.py`.
   - Truy van Cypher tai `cypher_queries.py`.
   - Cong cu truy van do thi tai `graph_tools.py`.
   - Ham kiem tra vat ly tong the: `check_physical_hardware_synergy()` tai `cypher_queries.py`.
