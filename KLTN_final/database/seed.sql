USE techshop_db;

INSERT IGNORE INTO roles (id, name) VALUES (1,'admin'), (2,'user');

-- Passwords are bcrypt hashes. Replace by running the app and registering, or use these prepared hashes:
-- admin: Admin@123
-- user:  User@1234
INSERT IGNORE INTO users (id, email, password_hash, full_name, role_id) VALUES
(1, 'admin@techshop.vn', '$2b$10$2UA0m1ZvrTLFo8OsAJ8bZuR2YzdiV4jx2x3t77DqVC.6NzzQiOt/q', 'Quản trị viên', 1),
(2, 'user@techshop.vn',  '$2b$10$Y7rz/SCx5WS0xZMe2ZrWHuqJ9q734PrwA8MRpdIsbbc3kxUXWjNMC', 'Khách hàng mẫu', 2);

INSERT IGNORE INTO categories (id, name, parent_id) VALUES
(1,'Laptop',NULL),
(2,'PC',NULL),
(3,'Linh kiện',NULL);

INSERT IGNORE INTO products (id, sku, name, type, category_id, price, stock, description) VALUES
(1,'LAP-ACER-001','Acer Aspire 7 (R5/16GB/512GB/RTX)','laptop',1,18990000,20,'Laptop gaming/đa dụng cho sinh viên, lập trình.'),
(2,'LAP-DELL-002','Dell Inspiron 15 (i5/8GB/512GB)','laptop',1,15990000,15,'Laptop văn phòng, học tập.'),
(3,'PC-GAMING-001','PC Gaming i5 + RTX 4060','pc',2,25990000,8,'PC gaming tầm trung, chơi game 1080p/1440p.'),
(4,'CPU-AMD-5600','CPU AMD Ryzen 5 5600','component',3,2890000,30,'CPU 6 nhân 12 luồng, hiệu năng/giá tốt.'),
(5,'VGA-RTX4060','VGA NVIDIA RTX 4060 8GB','component',3,8990000,10,'Card đồ hoạ cho gaming và đồ hoạ.'),
(6,'LP-XGEAR-LOQ15ARP9','Lenovo LOQ 15ARP9 83JC00LVVN (Ryzen 5 7235HS, RTX 3050 6GB, 100% sRGB)','laptop',1,22690000,12,'Laptop gaming Lenovo LOQ 15ARP9, phù hợp học tập, gaming và làm việc đa nhiệm.'),
(7,'LP-XGEAR-ROG-G14','Laptop Asus ROG Zephyrus G14 GA403GM SY004W (Ryzen AI 9 465, RTX 5060 8GB GDDR7, 3K OLED)','laptop',1,61990000,6,'Laptop gaming cao cấp, màn OLED 3K, hiệu năng mạnh cho gaming và sáng tạo nội dung.'),
(8,'PC-XGEAR-I9-5080','PC Gaming Core i9 14900K RTX 5080','pc',2,83850000,4,'Cấu hình PC cao cấp cho gaming 4K, đồ hoạ và xử lý nặng.'),
(9,'PC-XGEAR-R5-6500XT','PC R5-6500XT PLUS (AMD R5 5500 - RX 6500XT - 16GB RAM - 256GB RAM)','pc',2,15990000,9,'PC phổ thông tiết kiệm, phù hợp gaming eSports và văn phòng.'),
(10,'ACC-XGEAR-G560','LOA LOGITECH G560 LIGHTSYNC RGB GAMING','component',3,3890000,15,'Loa gaming Logitech G560 tích hợp RGB, phù hợp set-up desktop.'),
(11,'ACC-XGEAR-G840','Lót chuột Logitech G840 XL','component',3,750000,25,'Lót chuột kích thước lớn, tối ưu cho gaming và làm việc.'),
(12,'ACC-XGEAR-SERVICE-CLEAN','Dịch vụ vệ sinh','component',3,300000,99,'Dịch vụ vệ sinh laptop/PC, hỗ trợ bảo trì thiết bị.'),
(13,'ACC-XGEAR-SERVICE-INSTALL','Dịch vụ lắp ráp cài đặt Laptop/ PC','component',3,200000,99,'Dịch vụ lắp ráp và cài đặt laptop/PC theo yêu cầu.');

-- Additional Xgear products imported from Data/crawled_data/xgear
INSERT IGNORE INTO products (sku, name, type, category_id, price, stock, description) VALUES
('XGEAR-c48bd84ecb', 'Máy chơi game Lenovo Legion Go 8APU1 83E1004KVN', 'laptop', 1, 18590000, 6, 'Máy chơi game cầm tay Lenovo Legion Go, cấu hình gọn nhẹ cho chơi game di động.'),
('XGEAR-3816acbf36', 'MacBook Neo 13 inch A18 Pro 8GB-256GB', 'laptop', 1, 15490000, 5, 'MacBook Neo 13 inch, 8GB RAM, 256GB lưu trữ, phù hợp công việc nhẹ và học tập.');

-- Images for newly added products (linking by sku)
INSERT IGNORE INTO product_images (product_id, image_url, sort_order)
SELECT id, 'https://product.hstatic.net/200000837185/product/may-choi-game-lenovo-legion-go-8.8-amd-ryzen-z1-extreme-16gb-512gb-1_465312e4f9f248b59cfa67cb342a68e2_large.jpg', 1
FROM products WHERE sku='XGEAR-c48bd84ecb' LIMIT 1;

INSERT IGNORE INTO product_images (product_id, image_url, sort_order)
SELECT id, 'https://cdn.hstatic.net/products/200000837185/unnamed_1_11zon_a62cbf600eba4061b35d8e51ecda7fd3_grande.png', 1
FROM products WHERE sku='XGEAR-3816acbf36' LIMIT 1;

-- Imported from Data/crawled_data/xgear to enrich the seed catalog.
INSERT IGNORE INTO product_images (product_id, image_url, sort_order) VALUES
(6,'https://cdn.hstatic.net/products/200000837185/loq_15arp9_ct1_04_result_f44539ef19434faaa301ad5d62fc820f_grande.png',1),
(6,'https://cdn.hstatic.net/products/200000837185/laptop-gaming-lenovo-loq-15arp9-83jc00lvvn_52e62e85778042e1bacf3a5c267dfb09_grande.jpg',2),
(7,'https://cdn.hstatic.net/products/200000837185/laptop-asus-rog-zephyrus-g14-ga403gm-sy004w-2_dd8a1b0dcdaf4ec4876747b604ca1465_grande.jpg',1),
(7,'https://cdn.hstatic.net/products/200000837185/laptop-asus-rog-zephyrus-g14-ga403gm-sy004w-5_9ccf698ba59a4c92ac33fa9224336ca2_grande.jpg',2),
(8,'https://product.hstatic.net/200000837185/product/pc_gaming_core_i9_14900k_rtx_5080_4677bc837e834317972a8993a233260f_large.png',1),
(8,'https://product.hstatic.net/200000837185/product/pc_gaming_core_i9_14900k_rtx_5080_4677bc837e834317972a8993a233260f_grande.png',2),
(9,'https://cdn.hstatic.net/products/200000837185/6500xt_plus_final_1_eb74eb9599614ee1aa1194fae6625ee1_grande.jpg',1),
(10,'https://product.hstatic.net/200000837185/product/logitech-g560_17aad10b845d4c0dbdb68433a60cd4e0_large.jpg',1),
(11,'https://product.hstatic.net/200000837185/product/g840-gallery-1-new-copy_compressed_97b30c0147324cfc9876ad19ade95575_large.jpg',1);
