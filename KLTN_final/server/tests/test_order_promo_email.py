import os
import sys
from pathlib import Path

# Thêm đường dẫn server vào sys.path
server_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(server_root))

from app.services.data_store import OrderItem, store
from app.services.email_service import (
    generate_order_confirmation_html,
    generate_promotional_html,
    send_order_confirmation,
    send_promotional_broadcast,
)

def test_order_email_generation():
    print("\n--- 1. Testing Order Confirmation Email ---")
    # Tạo order mẫu
    users = store.list_users()
    user = users[0] if users else None
    user_id = user.id if user else 1
    recipient_email = getattr(user, "email", "testuser@gmail.com")
    
    mock_items = [
        OrderItem(product_id=1, qty=1, product_name="VGA ASUS ROG RTX 4090 OC", unit_price=45000000.0),
        OrderItem(product_id=2, qty=2, product_name="RAM Corsair Dominator 32GB (2x16GB) DDR5", unit_price=3500000.0),
    ]
    order = store.create_order(
        user_id=user_id,
        phone="0912345678",
        shipping_address="123 Đường Nguyễn Tri Phương, Quận 10, TP.HCM",
        items=mock_items,
        payment_method="cod",
        note="Giao giờ hành chính, gọi trước 15 phút",
    )
    
    print(f"Created test order #{order.id} with total {order.total_price:,.0f} đ")
    
    # Gửi email xác nhận
    res = send_order_confirmation(
        recipient_email=recipient_email,
        order=order,
        user_name="Nguyễn Văn Test"
    )
    assert res.get("success") is True, f"send_order_confirmation should succeed, got {res}"
    
    preview_file = Path("d:/KLTN/KLTN_final/scratch") / f"last_sent_order_{order.id}.html"
    assert preview_file.exists(), f"Preview file {preview_file} must exist"
    content = preview_file.read_text(encoding="utf-8")
    assert f"#{order.id}" in content
    assert "VGA ASUS ROG RTX 4090 OC" in content
    assert "123 Đường Nguyễn Tri Phương" in content
    print(f"✅ Order confirmation email generated successfully: {preview_file}")


def test_promo_email_generation():
    print("\n--- 2. Testing Promotional Campaign Email ---")
    subscribers = ["khachhang1@gmail.com", "khachhang2@yahoo.com"]
    
    res = send_promotional_broadcast(
        recipient_emails=subscribers,
        campaign_title="SIÊU SALE BLACK FRIDAY 2026 - GIẢM ĐẾN 50% LINH KIỆN PC",
        headline="BÙNG NỔ ƯU ĐÃI NÂNG CẤP DÀN MÁY",
        content="TechShop trân trọng gửi tặng quý khách chương trình siêu khuyến mãi cuối năm với hàng ngàn voucher giảm giá áp dụng cho toàn bộ bo mạch chủ, card đồ họa và màn hình gaming chính hãng.",
        coupon_code="BLACKFRIDAY50",
        discount_text="GIẢM 500.000Đ CHO ĐƠN TỪ 5.000.000Đ",
        cta_url="https://techshop.vn/promotions/black-friday"
    )
    assert res.get("sent_count") == len(subscribers), f"All subscribers should receive promo, got {res}"
    
    preview_file = Path("d:/KLTN/KLTN_final/scratch/last_sent_promo_campaign.html")
    assert preview_file.exists(), f"Preview file {preview_file} must exist"
    content = preview_file.read_text(encoding="utf-8")
    assert "BLACKFRIDAY50" in content
    assert "SIÊU SALE BLACK FRIDAY" in content
    assert "BÙNG NỔ ƯU ĐÃI NÂNG CẤP DÀN MÁY" in content
    print(f"✅ Promotional email campaign generated successfully: {preview_file}")

if __name__ == "__main__":
    try:
        test_order_email_generation()
        test_promo_email_generation()
        print("\n🎉 ALL EMAIL TESTS PASSED SUCCESSFULLY!")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
