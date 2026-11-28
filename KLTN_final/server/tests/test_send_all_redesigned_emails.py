import sys
from pathlib import Path
server_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(server_root))

from app.services.data_store import OrderItem, store
from app.services.email_service import send_order_confirmation, send_promotional_broadcast

# Import thêm AI advisor quote tool
graph_root = Path("d:/KLTN/graph_RAG_multi_agent")
sys.path.insert(0, str(graph_root))
from src.tools.email_tool import send_quote_email

def send_all_new_templates():
    target = "lqhung1002@gmail.com"
    print(f"Bắt đầu gửi bộ 3 email mẫu mới cực đẹp tới {target}...\n")

    # 1. Email Xác nhận đơn hàng mới
    print("--- 1. Gửi Email Xác Nhận Đơn Hàng Mới ---")
    mock_items = [
        OrderItem(product_id=201, qty=1, product_name="Card Màn Hình ASUS ROG Strix GeForce RTX 4090 24GB GDDR6X White OC", unit_price=54900000.0),
        OrderItem(product_id=202, qty=1, product_name="Bo Mạch Chủ ASUS ROG MAXIMUS Z790 DARK HERO", unit_price=17890000.0),
        OrderItem(product_id=203, qty=2, product_name="Bộ Nhớ RAM Corsair Dominator Titanium RGB 64GB (2x32GB) DDR5 6000MHz", unit_price=7490000.0),
    ]
    order = store.create_order(
        user_id=1,
        phone="0908.888.999",
        shipping_address="Tòa nhà Landmark 81, 720A Điện Biên Phủ, Phường 22, Quận Bình Thạnh, TP.HCM",
        items=mock_items,
        payment_method="cod",
        note="Giao hàng buổi sáng, kiểm tra kiện hàng niêm phong cẩn thận",
    )
    # Giả lập giảm giá và điểm thưởng
    order.coupon_code = "TECHSHOPVIP"
    order.discount_amount = 2000000.0
    order.points_earned = 850
    order.total_price = (54900000.0 + 17890000.0 + (7490000.0 * 2)) - 2000000.0

    res_order = send_order_confirmation(
        recipient_email=target,
        order=order,
        user_name="Lê Quốc Hùng"
    )
    print("Xác nhận đơn hàng:", res_order)

    # 2. Email Chiến dịch Khuyến mãi mới
    print("\n--- 2. Gửi Email Chiến Dịch Khuyến Mãi Mới ---")
    res_promo = send_promotional_broadcast(
        recipient_emails=[target],
        campaign_title="ĐẠI TIỆC CÔNG NGHỆ 2026 - GIẢM ĐẾN 5.000.000₫ CHO DÀN PC GAMING & ĐỒ HỌA",
        headline="SIÊU BÃO CÔNG NGHỆ TECHSHOP 2026",
        content="Kính gửi Quý khách hàng,\n\nTechShop Việt Nam trân trọng mang đến tuần lễ tri ân đặc biệt nhất trong năm! Toàn bộ linh kiện đỉnh cao bao gồm RTX 40 Series, Intel Core Gen 14, AMD Ryzen 7000/9000 Series và màn hình OLED Gaming đều được giảm giá trực tiếp.\n\nĐặc biệt, tặng thêm gói quà tặng cao cấp (Bàn phím cơ, Chuột không dây công thái học, Balo TechShop) và miễn phí toàn bộ chi phí vận chuyển tận nhà trên toàn quốc.",
        coupon_code="TECHSHOP2026",
        discount_text="GIẢM NGAY 2.000.000₫ CHO ĐƠN TỪ 20.000.000₫ | GIẢM 5.000.000₫ CHO ĐƠN TỪ 50.000.000₫",
        cta_url="http://localhost:5173/products"
    )
    print("Chiến dịch khuyến mãi:", res_promo)

    # 3. Email Báo giá Cấu hình AI Advisor
    print("\n--- 3. Gửi Email Báo Giá Cấu Hình PC AI Advisor ---")
    advisor_components = [
        {"name": "CPU Intel Core i7-14700K (20 nhân 28 luồng, up to 5.6GHz)", "category": "Bộ Vi Xử Lý (CPU)", "price_vnd": 10890000},
        {"name": "VGA GIGABYTE GeForce RTX 4070 Ti SUPER GAMING OC 16GB", "category": "Card Màn Hình (GPU)", "price_vnd": 24990000},
        {"name": "Mainboard MSI MAG Z790 TOMAHAWK WIFI DDR5", "category": "Bo Mạch Chủ (Mainboard)", "price_vnd": 7490000},
        {"name": "RAM Corsair Vengeance RGB 32GB (2x16GB) DDR5 6000MHz", "category": "Bộ Nhớ RAM", "price_vnd": 3490000},
        {"name": "SSD Samsung 990 PRO 1TB PCIe Gen4 NVMe M.2", "category": "Ổ Cứng SSD", "price_vnd": 3190000},
        {"name": "Nguồn Corsair RM850e 850W 80 Plus Gold Full Modular ATX 3.0", "category": "Nguồn Máy Tính (PSU)", "price_vnd": 3290000},
        {"name": "Tản Nhiệt Nước Deepcool LT720 360mm RGB", "category": "Tản Nhiệt Nước", "price_vnd": 3150000},
        {"name": "Vỏ Case Lian Li O11 Dynamic EVO Black", "category": "Vỏ Case Gaming", "price_vnd": 3890000},
    ]
    total_budget = sum(c["price_vnd"] for c in advisor_components)
    res_quote = send_quote_email(
        to_email=target,
        components=advisor_components,
        total_price=total_budget,
        notes="Cấu hình cân bằng hoàn hảo cho nhu cầu đồ họa 3D render, dựng phim 4K DaVinci/Premiere và chiến mượt mà mọi tựa game AAA ở độ phân giải 2K/4K max setting. Nguồn 850W chuẩn ATX 3.0 dư tải và tương thích tối đa."
    )
    print("Báo giá AI Advisor:", res_quote)

    print("\n🎉 ĐÃ HOÀN TẤT GỬI CẢ 3 EMAIL MẪU MỚI VÀO HÒM THƯ GMAIL!")

if __name__ == "__main__":
    send_all_new_templates()
