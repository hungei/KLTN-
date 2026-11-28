import sys
from pathlib import Path
server_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(server_root))

from fastapi.testclient import TestClient
from app.main import app
from app.services.data_store import store

client = TestClient(app)

def test_admin_broadcast_endpoint():
    print("\n--- Testing POST /api/admin/promotions/broadcast ---")
    # Lấy token admin
    login_res = client.post("/api/auth/login", json={
        "email": "admin@techshop.vn",
        "password": "adminpassword"
    })
    if login_res.status_code != 200:
        # Thử với admin mặc định
        admin_user = next((u for u in store.list_users() if u.role == "admin"), None)
        assert admin_user is not None, "Must have an admin user in store"
        token = "mock-admin-token" # hoặc bypass nếu cần
    else:
        token = login_res.json()["accessToken"]

    # Đảm bảo có subscriber
    store.subscribers.append("khachhang_vip@gmail.com")

    # Gọi endpoint broadcast
    headers = {"Authorization": f"Bearer {token}"} if "token" in locals() and token != "mock-admin-token" else {}
    
    # Login qua api auth/login với tài khoản admin trong store
    admin_user = next((u for u in store.list_users() if u.role == "admin"), None)
    from app.api.routes.auth import create_token
    token = create_token(admin_user.id, admin_user.role)
    headers = {"Authorization": f"Bearer {token}"}

    res = client.post("/api/admin/promotions/broadcast", json={
        "campaignTitle": "TRI ÂN KHÁCH HÀNG THÂN THIẾT TECHSHOP",
        "headline": "GIẢM 20% TOÀN BỘ LINH KIỆN GAMING",
        "content": "Cảm ơn bạn đã luôn đồng hành cùng TechShop. Nhập mã để nhận ngay ưu đãi!",
        "couponCode": "VIPMEMBER20",
        "discountText": "Giảm 20% tối đa 1.000.000đ",
        "target": "subscribers"
    }, headers=headers)

    print("Broadcast response status:", res.status_code)
    print("Broadcast response json:", res.json())
    assert res.status_code == 200
    assert res.json()["status"] == "success"
    print("✅ Broadcast promotional email API endpoint works perfectly!")

if __name__ == "__main__":
    test_admin_broadcast_endpoint()
