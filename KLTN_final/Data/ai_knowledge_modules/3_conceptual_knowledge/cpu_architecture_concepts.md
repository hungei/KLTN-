# Tri Thức AI: Giải Thích Các Khái Niệm Kiến Trúc CPU

## 1. Socket (Chân Cắm CPU)
Là bề mặt tiếp xúc vật lý và điện năng giữa CPU và Bo mạch chủ. Mỗi thế hệ kiến trúc CPU sử dụng một chuẩn Socket nhất định. Ví dụ: AM5 (AMD), LGA1700 (Intel).

## 2. Cores & Threads (Số Nhân và Số Luồng)
- **Cores (Số Nhân)**: Là các bộ vi xử lý vật lý độc lập bên trong CPU. Càng nhiều nhân, CPU càng xử lý được nhiều tác vụ đồng thời.
- **Threads (Số Luồng)**: Là số luồng dữ liệu ảo mà hệ điều hành nhìn thấy. Nhờ công nghệ Hyper-Threading (Intel) hoặc SMT (AMD), mỗi nhân vật lý có thể xử lý 2 luồng dữ liệu.

## 3. Base Clock & Boost Clock (Xung Nhịp Cơ Bản & Xung Tối Đa)
- **Base Clock**: Tốc độ xử lý tính bằng GHz mà CPU vận hành ổn định ở mức tải tiêu chuẩn.
- **Boost Clock**: Tốc độ tối đa CPU tự động tăng tốc (Overclock tự động) khi gặp tác vụ nặng.

## 4. Cache (Bộ Nhớ Đệm L2 / L3)
Là bộ nhớ siêu tốc tích hợp ngay trên nhân CPU. Cache L3 lớn (như 3D V-Cache 96MB-144MB) giúp giảm độ trễ truy xuất dữ liệu cực kỳ hiệu quả trong game AAA.

## 5. TDP (Thermal Design Power)
Là công suất tỏa nhiệt tối đa của CPU (tính bằng Watt), quyết định mức công suất nguồn cần cấp và loại tản nhiệt CPU cần trang bị.
