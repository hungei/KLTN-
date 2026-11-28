import os
import sys
from pathlib import Path

# Add server directory to sys.path
server_dir = Path(__file__).parent / "server"
sys.path.insert(0, str(server_dir))

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}

def test_auth_and_user_flows():
    # 1. Login Admin
    res_admin = client.post("/api/auth/login", json={"email": "admin@techshop.vn", "password": "Admin@123"})
    assert res_admin.status_code == 200
    admin_data = res_admin.json()
    assert "token" in admin_data
    assert admin_data["user"]["role"] == "admin"
    admin_token = admin_data["token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # 2. Login Sample User
    res_user = client.post("/api/auth/login", json={"email": "user@techshop.vn", "password": "User@1234"})
    assert res_user.status_code == 200
    user_data = res_user.json()
    user_token = user_data["token"]
    user_headers = {"Authorization": f"Bearer {user_token}"}

    # 3. Register New User
    import uuid
    unique_email = f"testuser_{uuid.uuid4().hex[:8]}@example.com"
    res_reg = client.post("/api/auth/register", json={
        "email": unique_email,
        "password": "Password123",
        "fullName": "Test Temporary User"
    })
    assert res_reg.status_code == 200
    reg_data = res_reg.json()
    assert reg_data["user"]["email"] == unique_email
    temp_token = reg_data["token"]
    temp_headers = {"Authorization": f"Bearer {temp_token}"}

    # 4. Get Current User (/me)
    res_me = client.get("/api/auth/me", headers=temp_headers)
    assert res_me.status_code == 200
    assert res_me.json()["email"] == unique_email

    # 5. Update Profile
    res_up = client.put("/api/auth/me", json={
        "fullName": "Updated Test User",
        "phone": "0987654321",
        "address": "123 Test Street, Hanoi"
    }, headers=temp_headers)
    assert res_up.status_code == 200
    assert res_up.json()["fullName"] == "Updated Test User"

    # 6. Change Password
    res_cp = client.put("/api/auth/change-password", json={
        "currentPassword": "Password123",
        "newPassword": "NewPassword123"
    }, headers=temp_headers)
    assert res_cp.status_code == 200

    # 7. Verify login with new password
    res_relogin = client.post("/api/auth/login", json={
        "email": unique_email,
        "password": "NewPassword123"
    })
    assert res_relogin.status_code == 200

def test_product_catalog():
    # 1. List all products
    res = client.get("/api/products")
    assert res.status_code == 200
    products = res.json()
    assert len(products) > 0

    # 2. Filter by category
    res_laptop = client.get("/api/products?category=laptop")
    assert res_laptop.status_code == 200
    laptops = res_laptop.json()
    assert all(p["category"] == "laptop" for p in laptops)

    # 3. Search query
    res_search = client.get("/api/products?q=Ryzen")
    assert res_search.status_code == 200
    search_results = res_search.json()
    assert len(search_results) > 0

    # 4. Get categories
    res_cat = client.get("/api/products/categories")
    assert res_cat.status_code == 200
    assert any(c["key"] == "laptop" for c in res_cat.json())

    # 5. Get technical attributes
    res_tech = client.get("/api/products/technical-attributes")
    assert res_tech.status_code == 200
    tech_attrs = res_tech.json()
    assert "sockets" in tech_attrs
    assert "memoryTypes" in tech_attrs

    # 6. Get single product detail
    first_p = products[0]
    res_single = client.get(f"/api/products/{first_p['id']}")
    assert res_single.status_code == 200
    assert res_single.json()["id"] == first_p["id"]

    # 7. Check 404 for invalid product
    res_invalid = client.get("/api/products/9999999")
    assert res_invalid.status_code == 404

def test_compatibility_checker():
    # Find AM4 CPU and AM4 Motherboard
    res_prods = client.get("/api/products")
    prods = res_prods.json()
    
    cpu_am4 = next((p for p in prods if p.get("componentType") == "cpu" and p.get("technicalAttributes", {}).get("socket") == "AM4"), None)
    mb_am4 = next((p for p in prods if p.get("componentType") == "motherboard" and p.get("technicalAttributes", {}).get("socket") == "AM4"), None)
    mb_am5 = next((p for p in prods if p.get("componentType") == "motherboard" and p.get("technicalAttributes", {}).get("socket") == "AM5"), None)

    if cpu_am4 and mb_am4:
        res_compat = client.post("/api/products/check-compatibility", json={"selectedProductIds": [cpu_am4["id"], mb_am4["id"]]})
        assert res_compat.status_code == 200
        compat_data = res_compat.json()
        assert compat_data["compatible"] is True

    if cpu_am4 and mb_am5:
        res_incompat = client.post("/api/products/check-compatibility", json={"selectedProductIds": [cpu_am4["id"], mb_am5["id"]]})
        assert res_incompat.status_code == 200
        incompat_data = res_incompat.json()
        assert incompat_data["compatible"] is False
        assert len(incompat_data["errors"]) > 0

def test_coupons():
    # 1. List active coupons
    res = client.get("/api/coupons")
    assert res.status_code == 200
    coupons = res.json()
    assert len(coupons) > 0

    # 2. Validate coupon LAPTOP10
    res_valid = client.post("/api/coupons/validate", json={"code": "LAPTOP10", "orderTotal": 10000000})
    assert res_valid.status_code == 200
    data = res_valid.json()
    assert data["discountPercent"] == 10
    assert data["discountAmount"] == 1000000
    assert data["finalTotal"] == 9000000

    # 3. Validate coupon with total under minimum
    res_under = client.post("/api/coupons/validate", json={"code": "LAPTOP10", "orderTotal": 1000000})
    assert res_under.status_code == 400

    # 4. Validate non-existing coupon
    res_fake = client.post("/api/coupons/validate", json={"code": "NONEXISTENT", "orderTotal": 1000000})
    assert res_fake.status_code == 404

def test_orders_flow():
    # Login user
    res_user = client.post("/api/auth/login", json={"email": "user@techshop.vn", "password": "User@1234"})
    user_token = res_user.json()["token"]
    user_headers = {"Authorization": f"Bearer {user_token}"}

    # Find a product with stock > 0
    res_prods = client.get("/api/products")
    prods = res_prods.json()
    target_product = next(p for p in prods if p["stock"] >= 2)

    # 1. Create order
    payload = {
        "phone": "0912345678",
        "shippingAddress": "456 Le Duan, Danang",
        "paymentMethod": "cod",
        "note": "Giao hang buoi sang",
        "usePoints": 0,
        "items": [
            {"productId": target_product["id"], "qty": 1}
        ]
    }
    res_order = client.post("/api/orders", json=payload, headers=user_headers)
    assert res_order.status_code == 200
    order_data = res_order.json()
    assert order_data["phone"] == "0912345678"
    assert order_data["status"] == "pending"
    order_id = order_data["id"]

    # 2. Get my orders
    res_my_orders = client.get("/api/orders/my", headers=user_headers)
    assert res_my_orders.status_code == 200
    my_orders = res_my_orders.json()
    assert any(o["id"] == order_id for o in my_orders)

    # 3. Search warranty
    res_w = client.get(f"/api/orders/warranty/search?q=0912345678")
    assert res_w.status_code == 200
    w_results = res_w.json()
    assert len(w_results) > 0

    # 4. Cancel order
    res_cancel = client.put(f"/api/orders/{order_id}/cancel", headers=user_headers)
    assert res_cancel.status_code == 200
    assert res_cancel.json()["status"] == "cancelled"

def test_reviews():
    # Login user
    res_user = client.post("/api/auth/login", json={"email": "user@techshop.vn", "password": "User@1234"})
    user_token = res_user.json()["token"]
    user_headers = {"Authorization": f"Bearer {user_token}"}

    # Find a product
    res_prods = client.get("/api/products")
    product_id = res_prods.json()[0]["id"]

    # Delete existing review if already exists for clean test
    existing_reviews = client.get(f"/api/products/{product_id}/reviews").json()
    user_id = res_user.json()["user"]["id"]
    for r in existing_reviews:
        if r["userId"] == user_id:
            client.delete(f"/api/reviews/{r['id']}", headers=user_headers)

    # 1. Post review
    res_review = client.post(f"/api/products/{product_id}/reviews", json={
        "rating": 5,
        "comment": "Sản phẩm dùng rất tốt, đóng gói kỹ càng!"
    }, headers=user_headers)
    assert res_review.status_code == 200
    review_data = res_review.json()
    assert review_data["rating"] == 5
    review_id = review_data["id"]

    # 2. Get reviews for product
    res_list = client.get(f"/api/products/{product_id}/reviews")
    assert res_list.status_code == 200
    reviews = res_list.json()
    assert any(r["id"] == review_id for r in reviews)

    # 3. Delete review
    res_del = client.delete(f"/api/reviews/{review_id}", headers=user_headers)
    assert res_del.status_code == 200

def test_support_tickets():
    # Login user
    res_user = client.post("/api/auth/login", json={"email": "user@techshop.vn", "password": "User@1234"})
    user_token = res_user.json()["token"]
    user_headers = {"Authorization": f"Bearer {user_token}"}

    # 1. Create support ticket
    res_ticket = client.post("/api/support", json={
        "orderId": 1,
        "subject": "Kiểm tra tình trạng bảo hành",
        "message": "Tôi muốn gia hạn thêm gói bảo hành 12 tháng"
    }, headers=user_headers)
    assert res_ticket.status_code == 200
    ticket = res_ticket.json()
    ticket_id = ticket["id"]

    # 2. Get my tickets
    res_my = client.get("/api/support/my", headers=user_headers)
    assert res_my.status_code == 200
    assert any(t["id"] == ticket_id for t in res_my.json())

    # 3. Admin view and update ticket
    res_admin = client.post("/api/auth/login", json={"email": "admin@techshop.vn", "password": "Admin@123"})
    admin_token = res_admin.json()["token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    res_all = client.get("/api/support/admin", headers=admin_headers)
    assert res_all.status_code == 200
    assert any(t["id"] == ticket_id for t in res_all.json())

    res_update = client.put(f"/api/support/admin/{ticket_id}/status", json={"status": "resolved"}, headers=admin_headers)
    assert res_update.status_code == 200
    assert res_update.json()["status"] == "resolved"

def test_chatbot():
    # 1. Train chatbot (admin required)
    res_admin = client.post("/api/auth/login", json={"email": "admin@techshop.vn", "password": "Admin@123"})
    admin_headers = {"Authorization": f"Bearer {res_admin.json()['token']}"}

    res_train = client.post("/api/chatbot/train", json={
        "texts": [
            "Chính sách bảo hành TechShop hỗ trợ 1 đổi 1 trong vòng 30 ngày.",
            "TechShop miễn phí giao hàng toàn quốc cho mọi đơn hàng trên 2 triệu đồng."
        ]
    }, headers=admin_headers)
    assert res_train.status_code == 200
    assert res_train.json()["ingested"] == 2

    # 2. Ask chatbot
    res_ask = client.post("/api/chatbot/ask", json={
        "question": "Chính sách đổi trả bảo hành thế nào?"
    })
    assert res_ask.status_code == 200
    assert "answer" in res_ask.json()
    assert len(res_ask.json()["answer"]) > 0

    # 3. Ask PC build recommendation
    res_build = client.post("/api/chatbot/ask", json={
        "question": "Tư vấn cấu hình PC khoảng 20 triệu"
    })
    assert res_build.status_code == 200
    assert "answer" in res_build.json()

def test_admin_features():
    # Login Admin
    res_admin = client.post("/api/auth/login", json={"email": "admin@techshop.vn", "password": "Admin@123"})
    admin_token = res_admin.json()["token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # 1. List users
    res_users = client.get("/api/admin/users", headers=admin_headers)
    assert res_users.status_code == 200
    assert len(res_users.json()) > 0

    # 2. List orders
    res_orders = client.get("/api/admin/orders", headers=admin_headers)
    assert res_orders.status_code == 200
    assert isinstance(res_orders.json(), list)

    # 3. Export CSV
    res_csv = client.get("/api/admin/orders/export-csv", headers=admin_headers)
    assert res_csv.status_code == 200
    assert "text/csv" in res_csv.headers["content-type"]

    # 4. Analytics summary
    assert client.get("/api/admin/analytics/summary").status_code in (401, 403)
    res_analytics = client.get("/api/admin/analytics/summary", headers=admin_headers)
    assert res_analytics.status_code == 200
    summary = res_analytics.json()
    assert "revenue_by_category" in summary
    assert "top_customers" in summary

    # 5. Create new product as admin
    res_new_prod = client.post("/api/admin/products", json={
        "name": "Admin Test Laptop 2026",
        "sku": "ADM-TEST-9999",
        "price": 25000000,
        "category": "laptop",
        "stock": 5,
        "description": "Laptop thử nghiệm tạo bởi quản trị viên",
        "productType": "laptop"
    }, headers=admin_headers)
    assert res_new_prod.status_code == 200
    new_prod = res_new_prod.json()
    prod_id = new_prod["id"]

    # 6. Update product
    res_up_prod = client.put(f"/api/admin/products/{prod_id}", json={
        "name": "Admin Test Laptop 2026 (Updated)",
        "price": 24000000
    }, headers=admin_headers)
    assert res_up_prod.status_code == 200
    assert res_up_prod.json()["name"] == "Admin Test Laptop 2026 (Updated)"

    # 7. Delete product
    res_del_prod = client.delete(f"/api/admin/products/{prod_id}", headers=admin_headers)
    assert res_del_prod.status_code == 200

def test_extra_features():
    # Login user
    res_user = client.post("/api/auth/login", json={"email": "user@techshop.vn", "password": "User@1234"})
    user_token = res_user.json()["token"]
    user_headers = {"Authorization": f"Bearer {user_token}"}

    # 1. Pre-order
    res_preorder = client.post("/api/extra/preorder", json={
        "product_id": 1,
        "phone": "0909123456"
    }, headers=user_headers)
    assert res_preorder.status_code == 200
    assert "preorder" in res_preorder.json()

    # 2. Appointment
    res_apt = client.post("/api/extra/appointments", json={
        "user_name": "Nguyen Van A",
        "phone": "0909123456",
        "store_location": "Chi nhánh Hà Nội",
        "date": "2026-09-01",
        "time": "14:30"
    })
    assert res_apt.status_code == 200
    assert "appointment" in res_apt.json()

    # 3. User tier
    res_tier = client.get("/api/extra/user-tier", headers=user_headers)
    assert res_tier.status_code == 200
    assert "tier" in res_tier.json()

    # 4. Subscribe newsletter
    res_sub = client.post("/api/subscribe", json={"email": "subscriber@example.com"})
    assert res_sub.status_code == 200

    # 5. Notifications
    res_notif = client.get("/api/notifications")
    assert res_notif.status_code == 200
    assert isinstance(res_notif.json(), list)


def test_builder_features():
    # 1. Get specs for 3D PC Builder
    res_specs = client.get("/api/builder/specs")
    assert res_specs.status_code == 200
    specs_data = res_specs.json()
    assert isinstance(specs_data, dict)
    assert "cpu" in specs_data
    assert "motherboard" in specs_data
    assert "gpu" in specs_data

    # 2. Builder compatibility check with compatible parts
    cpu = {"id": "cpu_1", "price": 5000000, "specs": {"socket": "AM5", "tdp": "65W", "ramSupport": "DDR5"}}
    mb = {"id": "mb_1", "price": 4000000, "specs": {"socket": "AM5", "ramType": "DDR5", "formFactor": "ATX"}}
    ram = {"id": "ram_1", "price": 2000000, "specs": {"ramType": "DDR5"}}
    psu = {"id": "psu_1", "price": 1500000, "specs": {"wattage": "750W"}}

    res_compat = client.post("/api/builder/check-compatibility", json={
        "selections": {
            "cpu": cpu,
            "motherboard": mb,
            "ram": ram,
            "psu": psu
        }
    })
    assert res_compat.status_code == 200
    compat_data = res_compat.json()
    assert compat_data["compatible"] is True
    assert compat_data["totalPrice"] == 12500000

    # 3. Builder compatibility check with mismatched socket
    mb_intel = {"id": "mb_intel", "price": 4000000, "specs": {"socket": "LGA1700", "ramType": "DDR5"}}
    res_incompat = client.post("/api/builder/check-compatibility", json={
        "selections": {
            "cpu": cpu,
            "motherboard": mb_intel,
        }
    })
    assert res_incompat.status_code == 200
    incompat_data = res_incompat.json()
    assert incompat_data["compatible"] is False
    assert any("Socket" in e for e in incompat_data["errors"])


if __name__ == "__main__":
    tests = [
        test_health,
        test_auth_and_user_flows,
        test_product_catalog,
        test_compatibility_checker,
        test_coupons,
        test_orders_flow,
        test_reviews,
        test_support_tickets,
        test_chatbot,
        test_admin_features,
        test_extra_features,
        test_builder_features
    ]
    passed = 0
    print(f"Starting test suite with {len(tests)} test modules...")
    for t in tests:
        try:
            t()
            passed += 1
            print(f" [PASS] {t.__name__}")
        except Exception as e:
            print(f" [FAIL] {t.__name__}: {e}")
            raise e
    print(f"\nALL {passed}/{len(tests)} test suites PASSED successfully!")

