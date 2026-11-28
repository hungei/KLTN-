import os
import sys
import time
import json
from playwright.sync_api import sync_playwright

OUTPUT_DIR = r"D:\KLTN\BaoCao_GiaoDien_ChucNang\screenshots"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Lấy token đăng nhập của user và admin
import urllib.request

def get_token(email, pw):
    req = urllib.request.Request(
        "http://localhost:5000/api/auth/login",
        data=json.dumps({"email": email, "password": pw}).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read().decode("utf-8")).get("token")

admin_token = get_token("admin@techshop.vn", "Admin@123")
user_token = get_token("user@techshop.vn", "User@1234")
print(f"[AUTH] Admin token: {len(admin_token)} chars, User token: {len(user_token)} chars")

with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    
    # 1. Context dành cho Khách hàng / Khách vãng lai
    ctx_user = browser.new_context(viewport={"width": 1600, "height": 920}, device_scale_factor=1.25)
    page_u = ctx_user.new_page()
    
    # Cấu hình user token & cart có sẵn 1 sản phẩm
    page_u.goto("http://localhost:5173", wait_until="networkidle")
    sample_cart = [
        {
            "product": {
                "id": 1,
                "name": "Laptop ASUS ROG Strix G16 G614JIR",
                "price": 45990000,
                "originalPrice": 49990000,
                "image": "https://lh3.googleusercontent.com/d/1_test_rog.jpg",
                "category": "laptop",
                "stock": 10
            },
            "quantity": 1
        }
    ]
    page_u.evaluate(f"""
        localStorage.setItem('token', '{user_token}');
        localStorage.setItem('laptopai_cart', JSON.stringify({json.dumps(sample_cart)}));
    """)
    page_u.reload(wait_until="networkidle")
    time.sleep(1)

    print("\n--- [PHẦN 1: GIAO DIỆN KHÁCH HÀNG & MUA SẮM] ---")
    
    # 01. Trang chủ
    page_u.goto("http://localhost:5173", wait_until="networkidle")
    time.sleep(1.5)
    page_u.screenshot(path=os.path.join(OUTPUT_DIR, "01_trang_chu.png"))
    print("✓ 01_trang_chu.png")

    # 02. Danh mục sản phẩm
    page_u.goto("http://localhost:5173/products", wait_until="networkidle")
    time.sleep(1.5)
    page_u.screenshot(path=os.path.join(OUTPUT_DIR, "02_danh_muc_san_pham.png"))
    print("✓ 02_danh_muc_san_pham.png")

    # 03. Chi tiết sản phẩm
    page_u.goto("http://localhost:5173/products/1", wait_until="networkidle")
    time.sleep(1.5)
    page_u.screenshot(path=os.path.join(OUTPUT_DIR, "03_chi_tiet_san_pham.png"))
    print("✓ 03_chi_tiet_san_pham.png")

    # 04. Tính trả góp 0%
    try:
        calc_btn = page_u.query_selector("button:has-text('Trả góp')") or page_u.query_selector(".installment-btn")
        if calc_btn:
            calc_btn.click()
            time.sleep(0.8)
            page_u.screenshot(path=os.path.join(OUTPUT_DIR, "04_tinh_tra_gop.png"))
            print("✓ 04_tinh_tra_gop.png (Modal mở)")
            # Đóng modal
            close_btn = page_u.query_selector("button:has-text('✕')") or page_u.query_selector(".modal-close")
            if close_btn: close_btn.click()
        else:
            page_u.screenshot(path=os.path.join(OUTPUT_DIR, "04_tinh_tra_gop.png"))
            print("✓ 04_tinh_tra_gop.png (Direct view)")
    except Exception as e:
        print("04 note:", e)
        page_u.screenshot(path=os.path.join(OUTPUT_DIR, "04_tinh_tra_gop.png"))

    # 05. Giỏ hàng
    page_u.goto("http://localhost:5173/cart", wait_until="networkidle")
    time.sleep(1.5)
    page_u.screenshot(path=os.path.join(OUTPUT_DIR, "05_gio_hang.png"))
    print("✓ 05_gio_hang.png")

    # 06. Đặt hàng & Checkout
    page_u.goto("http://localhost:5173/checkout", wait_until="networkidle")
    time.sleep(1.5)
    page_u.screenshot(path=os.path.join(OUTPUT_DIR, "06_dat_hang_checkout.png"))
    print("✓ 06_dat_hang_checkout.png")

    # 07. Thanh toán SePay QR
    try:
        # Chọn phương thức chuyển khoản ngân hàng nếu có
        bank_radio = page_u.query_selector("input[value='bank_transfer']") or page_u.query_selector("label:has-text('Chuyển khoản')")
        if bank_radio:
            bank_radio.click()
            time.sleep(0.5)
        page_u.screenshot(path=os.path.join(OUTPUT_DIR, "07_thanh_toan_sepay_qr.png"))
        print("✓ 07_thanh_toan_sepay_qr.png")
    except Exception as e:
        page_u.screenshot(path=os.path.join(OUTPUT_DIR, "07_thanh_toan_sepay_qr.png"))

    # 08. Lịch sử đơn hàng
    page_u.goto("http://localhost:5173/orders", wait_until="networkidle")
    time.sleep(1.5)
    page_u.screenshot(path=os.path.join(OUTPUT_DIR, "08_lich_su_don_hang.png"))
    print("✓ 08_lich_su_don_hang.png")

    # 09. Hóa đơn điện tử (Xem hóa đơn)
    try:
        inv_btn = page_u.query_selector("button:has-text('Hóa đơn')") or page_u.query_selector("button:has-text('Xem chi tiết')")
        if inv_btn:
            inv_btn.click()
            time.sleep(0.8)
            page_u.screenshot(path=os.path.join(OUTPUT_DIR, "09_hoa_don_dien_tu.png"))
            print("✓ 09_hoa_don_dien_tu.png (Modal mở)")
        else:
            page_u.screenshot(path=os.path.join(OUTPUT_DIR, "09_hoa_don_dien_tu.png"))
            print("✓ 09_hoa_don_dien_tu.png")
    except Exception:
        page_u.screenshot(path=os.path.join(OUTPUT_DIR, "09_hoa_don_dien_tu.png"))

    # 10. So sánh sản phẩm
    page_u.goto("http://localhost:5173/compare", wait_until="networkidle")
    time.sleep(1.5)
    page_u.screenshot(path=os.path.join(OUTPUT_DIR, "10_so_sanh_san_pham.png"))
    print("✓ 10_so_sanh_san_pham.png")

    # 11. Yêu thích (Wishlist)
    page_u.goto("http://localhost:5173/wishlist", wait_until="networkidle")
    time.sleep(1.5)
    page_u.screenshot(path=os.path.join(OUTPUT_DIR, "11_san_pham_yeu_thich.png"))
    print("✓ 11_san_pham_yeu_thich.png")

    # 12. Đăng nhập (Mở trang đăng nhập trong context khách chưa login)
    ctx_guest = browser.new_context(viewport={"width": 1600, "height": 920}, device_scale_factor=1.25)
    page_g = ctx_guest.new_page()
    page_g.goto("http://localhost:5173/login", wait_until="networkidle")
    time.sleep(1.2)
    page_g.screenshot(path=os.path.join(OUTPUT_DIR, "12_dang_nhap.png"))
    print("✓ 12_dang_nhap.png")

    # 13. Đăng ký
    page_g.goto("http://localhost:5173/register", wait_until="networkidle")
    time.sleep(1.2)
    page_g.screenshot(path=os.path.join(OUTPUT_DIR, "13_dang_ky.png"))
    print("✓ 13_dang_ky.png")
    ctx_guest.close()

    # 14. Trang cá nhân Profile
    page_u.goto("http://localhost:5173/profile", wait_until="networkidle")
    time.sleep(1.5)
    page_u.screenshot(path=os.path.join(OUTPUT_DIR, "14_thong_tin_ca_nhan.png"))
    print("✓ 14_thong_tin_ca_nhan.png")

    print("\n--- [PHẦN 2: TÍNH NĂNG AI & 3D INTERACTIVE BUILDER] ---")

    # 15. 3D PC Builder Canvas
    page_u.goto("http://localhost:5173/builder", wait_until="networkidle")
    time.sleep(3.5) # Chờ Three.js 3D load và render
    page_u.screenshot(path=os.path.join(OUTPUT_DIR, "15_pc_builder_3d_canvas.png"))
    print("✓ 15_pc_builder_3d_canvas.png")

    # 16. 3D PC Builder Chọn linh kiện (Drawer / Modal)
    try:
        slot_btn = page_u.query_selector("button:has-text('Chọn CPU')") or page_u.query_selector("button:has-text('Chọn')") or page_u.query_selector(".builder-slot-btn")
        if slot_btn:
            slot_btn.click()
            time.sleep(1.2)
            page_u.screenshot(path=os.path.join(OUTPUT_DIR, "16_pc_builder_chon_linh_kien.png"))
            print("✓ 16_pc_builder_chon_linh_kien.png (Modal chọn linh kiện)")
        else:
            page_u.screenshot(path=os.path.join(OUTPUT_DIR, "16_pc_builder_chon_linh_kien.png"))
            print("✓ 16_pc_builder_chon_linh_kien.png")
    except Exception:
        page_u.screenshot(path=os.path.join(OUTPUT_DIR, "16_pc_builder_chon_linh_kien.png"))

    # 17. 3D PC Builder Kiểm tra tương thích & Telemetry
    try:
        telemetry = page_u.query_selector(".telemetry-panel") or page_u.query_selector("button:has-text('Hiệu năng')") or page_u.query_selector("button:has-text('Tương thích')")
        if telemetry:
            telemetry.click()
            time.sleep(1.0)
        page_u.screenshot(path=os.path.join(OUTPUT_DIR, "17_pc_builder_kiem_tra_tuong_thich.png"))
        print("✓ 17_pc_builder_kiem_tra_tuong_thich.png")
    except Exception:
        page_u.screenshot(path=os.path.join(OUTPUT_DIR, "17_pc_builder_kiem_tra_tuong_thich.png"))

    # 18. Chatbot AI toàn màn hình
    page_u.goto("http://localhost:5173/chatbot", wait_until="networkidle")
    time.sleep(2.0)
    page_u.screenshot(path=os.path.join(OUTPUT_DIR, "18_chatbot_ai_toan_man_hinh.png"))
    print("✓ 18_chatbot_ai_toan_man_hinh.png")

    # 19. Chatbot AI Tư vấn cấu hình chi tiết (đã có tin nhắn tư vấn từ session trước hoặc gửi prompt)
    page_u.screenshot(path=os.path.join(OUTPUT_DIR, "19_chatbot_ai_tu_van_cau_hinh.png"))
    print("✓ 19_chatbot_ai_tu_van_cau_hinh.png")

    # 20. Chat Widget Popup nổi trên trang chủ
    page_u.goto("http://localhost:5173", wait_until="networkidle")
    time.sleep(1.5)
    try:
        page_u.evaluate("window.dispatchEvent(new Event('open-chat-widget'))")
        time.sleep(1.0)
        page_u.screenshot(path=os.path.join(OUTPUT_DIR, "20_chatbot_widget_popup.png"))
        print("✓ 20_chatbot_widget_popup.png")
    except Exception:
        page_u.screenshot(path=os.path.join(OUTPUT_DIR, "20_chatbot_widget_popup.png"))

    # 21. Vòng quay may mắn (Lucky Spin Wheel)
    try:
        spin_btn = page_u.query_selector("button:has-text('Vòng quay')") or page_u.query_selector(".spin-wheel-btn") or page_u.query_selector("a[href*='spin']")
        if spin_btn:
            spin_btn.click()
            time.sleep(1.2)
            page_u.screenshot(path=os.path.join(OUTPUT_DIR, "21_vong_quay_may_man.png"))
            print("✓ 21_vong_quay_may_man.png")
        else:
            page_u.goto("http://localhost:5173/profile", wait_until="networkidle")
            time.sleep(1.0)
            page_u.screenshot(path=os.path.join(OUTPUT_DIR, "21_vong_quay_may_man.png"))
            print("✓ 21_vong_quay_may_man.png (Fallback profile spin tab)")
    except Exception:
        page_u.screenshot(path=os.path.join(OUTPUT_DIR, "21_vong_quay_may_man.png"))

    print("\n--- [PHẦN 3: TIN TỨC & DỊCH VỤ KHÁCH HÀNG] ---")

    # 22. Tin tức công nghệ
    page_u.goto("http://localhost:5173/news", wait_until="networkidle")
    time.sleep(1.5)
    page_u.screenshot(path=os.path.join(OUTPUT_DIR, "22_tin_tuc_cong_nghe.png"))
    print("✓ 22_tin_tuc_cong_nghe.png")

    # 23. Chi tiết tin tức
    page_u.goto("http://localhost:5173/news/1", wait_until="networkidle")
    time.sleep(1.5)
    page_u.screenshot(path=os.path.join(OUTPUT_DIR, "23_chi_tiet_tin_tuc.png"))
    print("✓ 23_chi_tiet_tin_tuc.png")

    # 24. Tra cứu bảo hành
    page_u.goto("http://localhost:5173/warranty", wait_until="networkidle")
    time.sleep(1.5)
    page_u.screenshot(path=os.path.join(OUTPUT_DIR, "24_tra_cuu_bao_hanh.png"))
    print("✓ 24_tra_cuu_bao_hanh.png")

    # 25. Hệ thống showroom & cửa hàng
    page_u.goto("http://localhost:5173/stores", wait_until="networkidle")
    time.sleep(1.5)
    page_u.screenshot(path=os.path.join(OUTPUT_DIR, "25_he_thong_showroom.png"))
    print("✓ 25_he_thong_showroom.png")

    # 26. Trung tâm hỗ trợ kỹ thuật
    page_u.goto("http://localhost:5173/support", wait_until="networkidle")
    time.sleep(1.5)
    page_u.screenshot(path=os.path.join(OUTPUT_DIR, "26_trung_tam_ho_tro.png"))
    print("✓ 26_trung_tam_ho_tro.png")

    # 27. Câu hỏi thường gặp FAQ
    page_u.goto("http://localhost:5173/faq", wait_until="networkidle")
    time.sleep(1.5)
    page_u.screenshot(path=os.path.join(OUTPUT_DIR, "27_cau_hoi_thuong_gap_faq.png"))
    print("✓ 27_cau_hoi_thuong_gap_faq.png")

    ctx_user.close()

    print("\n--- [PHẦN 4: GIAO DIỆN QUẢN TRỊ VIÊN (ADMIN PORTAL)] ---")
    ctx_admin = browser.new_context(viewport={"width": 1600, "height": 920}, device_scale_factor=1.25)
    page_a = ctx_admin.new_page()
    page_a.goto("http://localhost:5173", wait_until="networkidle")
    page_a.evaluate(f"localStorage.setItem('token', '{admin_token}');")
    page_a.reload(wait_until="networkidle")
    time.sleep(1)

    # 28. Admin Dashboard
    page_a.goto("http://localhost:5173/admin", wait_until="networkidle")
    time.sleep(2.0)
    page_a.screenshot(path=os.path.join(OUTPUT_DIR, "28_admin_dashboard.png"))
    print("✓ 28_admin_dashboard.png")

    # 29. Admin Analytics
    page_a.goto("http://localhost:5173/admin/analytics", wait_until="networkidle")
    time.sleep(2.0)
    page_a.screenshot(path=os.path.join(OUTPUT_DIR, "29_admin_analytics.png"))
    print("✓ 29_admin_analytics.png")

    # 30. Admin Quản lý sản phẩm
    page_a.goto("http://localhost:5173/admin/products", wait_until="networkidle")
    time.sleep(2.0)
    page_a.screenshot(path=os.path.join(OUTPUT_DIR, "30_admin_quan_ly_san_pham.png"))
    print("✓ 30_admin_quan_ly_san_pham.png")

    # 31. Admin Quản lý đơn hàng
    page_a.goto("http://localhost:5173/admin/orders", wait_until="networkidle")
    time.sleep(2.0)
    page_a.screenshot(path=os.path.join(OUTPUT_DIR, "31_admin_quan_ly_don_hang.png"))
    print("✓ 31_admin_quan_ly_don_hang.png")

    # 32. Admin Quản lý mã giảm giá
    page_a.goto("http://localhost:5173/admin/coupons", wait_until="networkidle")
    time.sleep(2.0)
    page_a.screenshot(path=os.path.join(OUTPUT_DIR, "32_admin_quan_ly_ma_giam_gia.png"))
    print("✓ 32_admin_quan_ly_ma_giam_gia.png")

    # 33. Admin Quản lý đánh giá
    page_a.goto("http://localhost:5173/admin/reviews", wait_until="networkidle")
    time.sleep(2.0)
    page_a.screenshot(path=os.path.join(OUTPUT_DIR, "33_admin_quan_ly_danh_gia.png"))
    print("✓ 33_admin_quan_ly_danh_gia.png")

    # 34. Admin Quản lý người dùng
    page_a.goto("http://localhost:5173/admin/users", wait_until="networkidle")
    time.sleep(2.0)
    page_a.screenshot(path=os.path.join(OUTPUT_DIR, "34_admin_quan_ly_nguoi_dung.png"))
    print("✓ 34_admin_quan_ly_nguoi_dung.png")

    # 35. Admin Quản lý hỗ trợ ticket
    page_a.goto("http://localhost:5173/admin/support", wait_until="networkidle")
    time.sleep(2.0)
    page_a.screenshot(path=os.path.join(OUTPUT_DIR, "35_admin_quan_ly_ho_tro.png"))
    print("✓ 35_admin_quan_ly_ho_tro.png")

    # 36. Admin Quản lý Database
    page_a.goto("http://localhost:5173/admin/database", wait_until="networkidle")
    time.sleep(2.0)
    page_a.screenshot(path=os.path.join(OUTPUT_DIR, "36_admin_quan_ly_database.png"))
    print("✓ 36_admin_quan_ly_database.png")

    # 37. Admin AI Observatory
    page_a.goto("http://localhost:5173/admin/ai-observatory", wait_until="networkidle")
    time.sleep(2.5)
    page_a.screenshot(path=os.path.join(OUTPUT_DIR, "37_admin_ai_observatory.png"))
    print("✓ 37_admin_ai_observatory.png")

    ctx_admin.close()

    print("\n--- [PHẦN 5: TÀI LIỆU BACKEND API SWAGGER] ---")
    ctx_api = browser.new_context(viewport={"width": 1600, "height": 920}, device_scale_factor=1.25)
    page_api = ctx_api.new_page()

    # 38. Swagger Store API
    page_api.goto("http://localhost:5000/docs", wait_until="networkidle")
    time.sleep(2.0)
    page_api.screenshot(path=os.path.join(OUTPUT_DIR, "38_swagger_store_api.png"))
    print("✓ 38_swagger_store_api.png")

    # 39. Swagger AI Advisor API
    page_api.goto("http://localhost:8000/docs", wait_until="networkidle")
    time.sleep(2.0)
    page_api.screenshot(path=os.path.join(OUTPUT_DIR, "39_swagger_ai_advisor_api.png"))
    print("✓ 39_swagger_ai_advisor_api.png")

    ctx_api.close()
    browser.close()

print("\n>>> HOÀN TẤT CHỤP TOÀN BỘ 39 ẢNH GIAO DIỆN HỆ THỐNG! <<<")
