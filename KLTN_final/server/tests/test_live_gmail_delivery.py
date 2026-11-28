import sys
from pathlib import Path
server_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(server_root))

from app.core.config import settings
from app.services.data_store import OrderItem, store
from app.services.email_service import send_order_confirmation, send_promotional_broadcast

def send_live_test_emails():
    print(f"SMTP User: {settings.smtp_user}")
    print(f"SMTP Server: {settings.smtp_server}:{settings.smtp_port}")
    assert settings.smtp_user == "lqhung1002@gmail.com", "SMTP user mismatch"
    
    target_email = "lqhung1002@gmail.com"

    # 1. Gửi email xác nhận đơn hàng mẫu
    print("\n--- 1. Gửi email xác nhận đơn hàng tới", target_email, "---")
    mock_items = [
        OrderItem(product_id=101, qty=1, product_name="Card Màn Hình ASUS ROG Strix GeForce RTX 4080 16GB GDDR6X", unit_price=36900000.0),
        OrderItem(product_id=102, qty=2, product_name="RAM Corsair Dominator Titanium RGB 32GB (2x16GB) DDR5 6000MHz", unit_price=4290000.0),
        OrderItem(product_id=103, qty=1, product_name="Nguồn Máy Tính Corsair RM1000x 1000W 80 Plus Gold", unit_price=4850000.0),
    ]
    test_order = store.create_order(
        user_id=1,
        phone="0912.345.678",
        shipping_address="Khu Công Nghệ Cao, TP. Thủ Đức, TP. Hồ Chí Minh",
        items=mock_items,
        payment_method="cod",
        note="Giao vào buổi sáng, kiểm tra kỹ hàng trước khi thanh toán",
    )
    
    res_order = send_order_confirmation(
        recipient_email=target_email,
        order=test_order,
        user_name="Lê Quốc Hùng"
    )
    print("Kết quả gửi email đơn hàng:", res_order)
    assert res_order.get("mode") == "live_smtp", f"Expected live_smtp, got {res_order}"

    # 2. Gửi email chiến dịch khuyến mãi mẫu
    print("\n--- 2. Gửi email chiến dịch khuyến mãi tới", target_email, "---")
    res_promo = send_promotional_broadcast(
        recipient_emails=[target_email],
        campaign_title="SIÊU HỘI TRI ÂN - TẶNG VOUCHER GIẢM 500K TOÀN SHOP",
        headline="BÙNG NỔ ƯU ĐÃI NÂNG CẤP DÀN PC GAMING",
        content="TechShop xin gửi tặng bạn mã giảm giá đặc quyền áp dụng cho toàn bộ linh kiện PC (VGA, CPU, RAM, Màn hình, Bàn phím cơ) chính hãng.\nNhanh tay sử dụng mã trước khi hết số lượng!",
        coupon_code="TECHSHOP500K",
        discount_text="GIẢM 500.000₫ CHO ĐƠN HÀNG TỪ 3.000.000₫",
        cta_url="http://localhost:5173"
    )
    print("Kết quả gửi email khuyến mãi:", res_promo)
    assert res_promo.get("sent_count") == 1, f"Expected 1 email sent, got {res_promo}"

    print("\n🎉 ĐÃ GỬI THÀNH CÔNG CẢ 2 EMAIL THẬT VÀO HÒM THƯ GMAIL!")

if __name__ == "__main__":
    send_live_test_emails()
