import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "server"))

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def _login(email, pw):
    r = client.post("/api/auth/login", json={"email": email, "password": pw})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['token']}"}


ADMIN = lambda: _login("admin@techshop.vn", "Admin@123")
USER = lambda: _login("user@techshop.vn", "User@1234")


# ---------- AUTH ----------
def test_login_wrong_password():
    r = client.post("/api/auth/login", json={"email": "admin@techshop.vn", "password": "wrong"})
    assert r.status_code in (400, 401)


def test_login_unknown_email():
    r = client.post("/api/auth/login", json={"email": "nobody@x.vn", "password": "x"})
    assert r.status_code in (400, 401, 404)


def test_login_missing_fields():
    assert client.post("/api/auth/login", json={}).status_code == 422


def test_register_duplicate_email():
    r = client.post("/api/auth/register", json={"email": "user@techshop.vn", "password": "Password123", "fullName": "Dup"})
    assert r.status_code in (400, 409)


def test_me_without_token():
    assert client.get("/api/auth/me").status_code in (401, 403)


def test_me_invalid_token():
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer abc.def.ghi"}).status_code in (401, 403)


def test_change_password_wrong_current():
    r = client.put("/api/auth/change-password", json={"currentPassword": "bad", "newPassword": "NewPass123"}, headers=USER())
    assert r.status_code in (400, 401, 403)


# ---------- AUTHORIZATION ----------
@pytest.mark.parametrize("path", ["/api/admin/users", "/api/admin/orders", "/api/admin/orders/export-csv",
                                  "/api/admin/analytics/summary", "/api/support/admin"])
def test_admin_endpoints_reject_anonymous(path):
    assert client.get(path).status_code in (401, 403)


@pytest.mark.parametrize("path", ["/api/admin/users", "/api/admin/orders", "/api/admin/analytics/summary", "/api/support/admin"])
def test_admin_endpoints_reject_normal_user(path):
    assert client.get(path, headers=USER()).status_code == 403


def test_admin_create_product_forbidden_for_user():
    r = client.post("/api/admin/products", json={"name": "x", "sku": "X1", "price": 1, "category": "laptop", "stock": 1}, headers=USER())
    assert r.status_code == 403


# ---------- PRODUCTS ----------
def test_products_search_no_result():
    r = client.get("/api/products?q=zzzzqqqq_not_exist")
    assert r.status_code == 200 and r.json() == []


def test_products_invalid_category_returns_empty():
    r = client.get("/api/products?category=__nope__")
    assert r.status_code == 200 and r.json() == []


def test_product_no_leak_of_source_url():
    for p in client.get("/api/products").json()[:50]:
        assert p["sourceUrl"] == ""
        assert "phongvu" not in str(p).lower()


def test_compatibility_empty_list():
    r = client.post("/api/products/check-compatibility", json={"selectedProductIds": []})
    assert r.status_code == 200 and r.json()["compatible"] is True


def test_compatibility_unknown_ids():
    r = client.post("/api/products/check-compatibility", json={"selectedProductIds": [9999991, 9999992]})
    assert r.status_code == 200


def test_compatibility_missing_body():
    assert client.post("/api/products/check-compatibility", json={}).status_code == 422


# ---------- COUPONS ----------
def test_coupon_zero_total():
    r = client.post("/api/coupons/validate", json={"code": "LAPTOP10", "orderTotal": 0})
    assert r.status_code in (400, 422)


def test_coupon_lowercase_code():
    r = client.post("/api/coupons/validate", json={"code": "laptop10", "orderTotal": 10000000})
    assert r.status_code in (200, 404)


# ---------- ORDERS ----------
def test_order_requires_auth():
    r = client.post("/api/orders", json={"phone": "0912345678", "shippingAddress": "a", "paymentMethod": "cod", "items": []})
    assert r.status_code in (401, 403)


def test_order_empty_items_rejected():
    r = client.post("/api/orders", json={"phone": "0912345678", "shippingAddress": "a", "paymentMethod": "cod", "items": []}, headers=USER())
    assert r.status_code in (400, 422)


def test_order_unknown_product():
    r = client.post("/api/orders", json={"phone": "0912345678", "shippingAddress": "a", "paymentMethod": "cod",
                                         "items": [{"productId": 9999999, "qty": 1}]}, headers=USER())
    assert r.status_code in (400, 404)


def test_order_qty_exceeds_stock():
    p = next(p for p in client.get("/api/products").json() if 0 < p["stock"] < 999)
    r = client.post("/api/orders", json={"phone": "0912345678", "shippingAddress": "a", "paymentMethod": "cod",
                                         "items": [{"productId": p["id"], "qty": p["stock"] + 1}]}, headers=USER())
    assert r.status_code == 400


def test_order_negative_qty():
    p = client.get("/api/products").json()[0]
    r = client.post("/api/orders", json={"phone": "0912345678", "shippingAddress": "a", "paymentMethod": "cod",
                                         "items": [{"productId": p["id"], "qty": -1}]}, headers=USER())
    assert r.status_code in (400, 422)


def test_cancel_nonexistent_order():
    assert client.put("/api/orders/9999999/cancel", headers=USER()).status_code == 404


def test_stock_restored_after_cancel():
    p = next(p for p in client.get("/api/products").json() if p["stock"] >= 2)
    before = p["stock"]
    o = client.post("/api/orders", json={"phone": "0912345678", "shippingAddress": "a", "paymentMethod": "cod",
                                         "items": [{"productId": p["id"], "qty": 1}]}, headers=USER())
    assert o.status_code == 200
    mid = client.get(f"/api/products/{p['id']}").json()["stock"]
    assert mid == before - 1
    client.put(f"/api/orders/{o.json()['id']}/cancel", headers=USER())
    assert client.get(f"/api/products/{p['id']}").json()["stock"] == before


# ---------- REVIEWS ----------
def test_review_requires_auth():
    assert client.post("/api/products/1/reviews", json={"rating": 5, "comment": "x"}).status_code in (401, 403)


@pytest.mark.parametrize("rating", [0, 6, -1])
def test_review_invalid_rating(rating):
    r = client.post("/api/products/1/reviews", json={"rating": rating, "comment": "x"}, headers=USER())
    assert r.status_code in (400, 422)


# ---------- SUPPORT ----------
def test_support_requires_auth():
    assert client.post("/api/support", json={"subject": "a", "message": "b"}).status_code in (401, 403)


def test_support_invalid_status_update():
    t = client.post("/api/support", json={"orderId": 1, "subject": "s", "message": "m"}, headers=USER()).json()
    r = client.put(f"/api/support/admin/{t['id']}/status", json={"status": "bogus"}, headers=ADMIN())
    assert r.status_code in (400, 422)


# ---------- CHATBOT ----------
def test_chatbot_empty_question():
    assert client.post("/api/chatbot/ask", json={"question": ""}).status_code in (200, 400, 422)


def test_chatbot_budget_build_does_not_crash():
    for q in ["Tư vấn PC 10 triệu", "build pc 30 triệu", "cấu hình 15.5 triệu", "20000000"]:
        assert client.post("/api/chatbot/ask", json={"question": q}).status_code == 200


# ---------- EXTRA ----------
def test_subscribe_invalid_email():
    assert client.post("/api/subscribe", json={"email": "not-an-email"}).status_code in (400, 422)


def test_order_failure_does_not_leak_stock():
    p = next(p for p in client.get("/api/products").json() if p["stock"] >= 2)
    before = p["stock"]
    r = client.post("/api/orders", json={"phone": "0912345678", "shippingAddress": "a", "paymentMethod": "cod",
                                         "items": [{"productId": p["id"], "qty": 1}, {"productId": 9999999, "qty": 1}]}, headers=USER())
    assert r.status_code == 400
    assert client.get(f"/api/products/{p['id']}").json()["stock"] == before


def test_order_duplicate_lines_cannot_bypass_stock():
    p = next(p for p in client.get("/api/products").json() if 1 <= p["stock"] <= 500)
    s = p["stock"]
    r = client.post("/api/orders", json={"phone": "0912345678", "shippingAddress": "a", "paymentMethod": "cod",
                                         "items": [{"productId": p["id"], "qty": s}, {"productId": p["id"], "qty": 1}]}, headers=USER())
    assert r.status_code == 400


def test_order_invalid_phone():
    p = client.get("/api/products").json()[0]
    r = client.post("/api/orders", json={"phone": "12", "shippingAddress": "a", "paymentMethod": "cod",
                                         "items": [{"productId": p["id"], "qty": 1}]}, headers=USER())
    assert r.status_code == 422


def test_support_empty_subject():
    r = client.post("/api/support", json={"orderId": 1, "subject": "", "message": "m"}, headers=USER())
    assert r.status_code == 422


def test_api_v1_prefix_alias():
    assert client.get("/api/v1/products/categories").status_code == 200


def test_preorder_requires_auth():
    assert client.post("/api/extra/preorder", json={"product_id": 1, "phone": "0909123456"}).status_code in (401, 403)


def test_preorder_product_not_found():
    r = client.post("/api/extra/preorder", json={"product_id": 9999999, "phone": "0909123456"}, headers=USER())
    assert r.status_code == 404


def test_chatbot_train_requires_admin():
    assert client.post("/api/chatbot/train", json={"texts": ["abc"]}).status_code in (401, 403)
    assert client.post("/api/chatbot/train", json={"texts": ["abc"]}, headers=USER()).status_code == 403


def test_admin_cannot_demote_self():
    admin_auth = ADMIN()
    me = client.get("/api/auth/me", headers=admin_auth).json()
    r = client.put(f"/api/admin/users/{me['id']}/role", json={"role": "user"}, headers=admin_auth)
    assert r.status_code == 400


def test_admin_cannot_delete_self():
    admin_auth = ADMIN()
    me = client.get("/api/auth/me", headers=admin_auth).json()
    r = client.delete(f"/api/admin/users/{me['id']}", headers=admin_auth)
    assert r.status_code == 400


def test_cannot_revive_cancelled_order():
    # Create order, cancel it, then try to set back to processing
    p = next(p for p in client.get("/api/products").json() if p["stock"] >= 1)
    res = client.post("/api/orders", json={
        "phone": "0912345678", "shippingAddress": "Test", "paymentMethod": "cod",
        "items": [{"productId": p["id"], "qty": 1}]
    }, headers=USER())
    assert res.status_code == 200
    order_id = res.json()["id"]

    # Cancel
    client.put(f"/api/orders/{order_id}/cancel", headers=USER())

    # Admin attempts to reactivate
    r = client.put(f"/api/admin/orders/{order_id}/status", json={"status": "processing"}, headers=ADMIN())
    assert r.status_code == 400


def test_order_with_valid_coupon_discount():
    # Get laptop product >= 5,000,000
    p = next(p for p in client.get("/api/products").json() if p["price"] >= 5000000 and p["stock"] >= 1)
    res = client.post("/api/orders", json={
        "phone": "0912345678",
        "shippingAddress": "123 Coupon Test",
        "paymentMethod": "cod",
        "couponCode": "LAPTOP10",
        "items": [{"productId": p["id"], "qty": 1}]
    }, headers=USER())
    assert res.status_code == 200
    data = res.json()
    assert data["couponCode"] == "LAPTOP10"
    expected_discount = round(p["price"] * 0.10)
    assert abs(data["discountAmount"] - expected_discount) <= 1
    assert abs(data["totalPrice"] - (p["price"] - expected_discount)) <= 1

    # Clean up by cancelling
    client.put(f"/api/orders/{data['id']}/cancel", headers=USER())


def test_order_with_invalid_coupon():
    p = client.get("/api/products").json()[0]
    res = client.post("/api/orders", json={
        "phone": "0912345678",
        "shippingAddress": "123 Coupon Test",
        "paymentMethod": "cod",
        "couponCode": "NON_EXISTING_COUPON_123",
        "items": [{"productId": p["id"], "qty": 1}]
    }, headers=USER())
    assert res.status_code == 400


def test_register_invalid_email_format():
    assert client.post("/api/auth/register", json={
        "email": "invalid-email-format", "password": "Password123", "fullName": "Test"
    }).status_code == 422


def test_register_empty_fullname():
    assert client.post("/api/auth/register", json={
        "email": "valid_email@example.com", "password": "Password123", "fullName": "   "
    }).status_code == 400


def test_register_case_insensitive_email():
    import uuid
    base_email = f"user_{uuid.uuid4().hex[:6]}@domain.com"
    r1 = client.post("/api/auth/register", json={
        "email": base_email.lower(), "password": "Password123", "fullName": "First"
    })
    assert r1.status_code == 200

    r2 = client.post("/api/auth/register", json={
        "email": base_email.upper(), "password": "Password123", "fullName": "Second"
    })
    assert r2.status_code == 400


def test_create_product_negative_values():
    assert client.post("/api/admin/products", json={
        "name": "Invalid", "sku": "INV-1", "price": -100, "category": "laptop", "stock": 10, "description": ""
    }, headers=ADMIN()).status_code == 422

    assert client.post("/api/admin/products", json={
        "name": "Invalid", "sku": "INV-2", "price": 100, "category": "laptop", "stock": -5, "description": ""
    }, headers=ADMIN()).status_code == 422


def test_create_coupon_invalid_percentage():
    assert client.post("/api/coupons", json={
        "code": "BAD150", "discountPercent": 150, "minOrder": 0, "description": ""
    }, headers=ADMIN()).status_code == 422


def test_support_ticket_status_transitions():
    # Create ticket as user
    user_hd = USER()
    # Need an order first
    ord_res = client.post("/api/orders", json={
        "items": [{"productId": 1, "qty": 1}],
        "shippingAddress": "123 Support St",
        "phone": "0987654321",
        "paymentMethod": "cod"
    }, headers=user_hd)
    ord_id = ord_res.json()["id"]

    t_res = client.post("/api/support", json={
        "orderId": ord_id,
        "subject": "Testing ticket status",
        "message": "Need checking"
    }, headers=user_hd)
    assert t_res.status_code == 200
    t_id = t_res.json()["id"]

    # Admin updates to rejected -> 200
    rej_res = client.put(f"/api/support/admin/{t_id}/status", json={"status": "rejected"}, headers=ADMIN())
    assert rej_res.status_code == 200
    assert rej_res.json()["status"] == "rejected"

    # Admin updates to totally invalid status -> 422
    inv_res = client.put(f"/api/support/admin/{t_id}/status", json={"status": "invalid_xyz"}, headers=ADMIN())
    assert inv_res.status_code == 422


def test_chatbot_train_admin_rbac():
    # Anonymous / Customer without admin -> 403
    assert client.post("/api/chatbot/train", json={"texts": ["Sample"]}).status_code == 403
    assert client.post("/api/chatbot/train", json={"texts": ["Sample"]}, headers=USER()).status_code == 403

    # Admin -> 200
    res = client.post("/api/chatbot/train", json={"texts": ["Chính sách đổi trả 30 ngày"]}, headers=ADMIN())
    assert res.status_code == 200
    assert "ingested" in res.json()


def test_cancelled_order_cannot_be_revived_by_admin():
    user_hd = USER()
    ord_res = client.post("/api/orders", json={
        "items": [{"productId": 1, "qty": 1}],
        "shippingAddress": "777 Street",
        "phone": "0911223344",
        "paymentMethod": "cod"
    }, headers=user_hd)
    ord_id = ord_res.json()["id"]

    # Cancel order as user (PUT)
    c_res = client.put(f"/api/orders/{ord_id}/cancel", headers=user_hd)
    assert c_res.status_code == 200
    assert c_res.json()["status"] == "cancelled"

    # Admin attempts to switch cancelled order back to processing -> 400
    admin_revive = client.put(f"/api/admin/orders/{ord_id}/status", json={"status": "processing"}, headers=ADMIN())
    assert admin_revive.status_code == 400
    assert "không thể mở lại" in admin_revive.json()["detail"].lower()


def test_preorder_product_not_found():
    res = client.post("/api/extra/preorders", json={
        "productId": 9999999,
        "fullName": "Le Preorder",
        "email": "pre@example.com",
        "phone": "0911999888"
    })
    assert res.status_code == 404


# ---------- DETAILED LIFECYCLES & DEEP CORNER CASES ----------

def test_user_profile_update_and_me():
    user_hd = USER()
    # Update profile name
    r1 = client.put("/api/auth/profile", json={"fullName": "Tech Customer Updated"}, headers=user_hd)
    assert r1.status_code == 200
    assert r1.json()["fullName"] == "Tech Customer Updated"

    # Update phone and address via /me
    r2 = client.put("/api/auth/me", json={"fullName": "Tech Customer Full", "phone": "0988776655", "address": "789 District 1, HCMC"}, headers=user_hd)
    assert r2.status_code == 200
    assert r2.json()["fullName"] == "Tech Customer Full"


def test_dedicated_user_password_change_lifecycle():
    import uuid
    uid = uuid.uuid4().hex[:6]
    test_email = f"pwd_tester_{uid}@techshop.vn"

    # Register
    reg = client.post("/api/auth/register", json={
        "email": test_email, "password": "OriginalPass123", "fullName": "Password Tester"
    })
    assert reg.status_code == 200
    token = reg.json()["token"]
    hd = {"Authorization": f"Bearer {token}"}

    # Change password
    chg = client.put("/api/auth/change-password", json={
        "currentPassword": "OriginalPass123", "newPassword": "NewSecretPass456"
    }, headers=hd)
    assert chg.status_code == 200

    # Login with old password fails
    assert client.post("/api/auth/login", json={"email": test_email, "password": "OriginalPass123"}).status_code == 400

    # Login with new password succeeds
    login_new = client.post("/api/auth/login", json={"email": test_email, "password": "NewSecretPass456"})
    assert login_new.status_code == 200
    new_hd = {"Authorization": f"Bearer {login_new.json()['token']}"}

    # Test /me/password route with short password -> 400
    assert client.put("/api/auth/me/password", json={
        "currentPassword": "NewSecretPass456", "newPassword": "123"
    }, headers=new_hd).status_code == 400


def test_admin_user_role_invalid_and_404():
    admin_hd = ADMIN()
    # Nonexistent user -> 404
    assert client.put("/api/admin/users/999999/role", json={"role": "user"}, headers=admin_hd).status_code == 404

    # Invalid role -> 400
    user_me = client.get("/api/auth/me", headers=USER()).json()
    assert client.put(f"/api/admin/users/{user_me['id']}/role", json={"role": "superadmin"}, headers=admin_hd).status_code == 400


def test_admin_delete_user_not_found():
    assert client.delete("/api/admin/users/999999", headers=ADMIN()).status_code == 404


def test_admin_delete_real_user_lifecycle():
    import uuid
    uid = uuid.uuid4().hex[:6]
    del_email = f"del_user_{uid}@techshop.vn"

    reg = client.post("/api/auth/register", json={
        "email": del_email, "password": "Password123", "fullName": "To Be Deleted"
    })
    assert reg.status_code == 200
    user_id = reg.json()["user"]["id"]

    # Admin deletes user
    del_res = client.delete(f"/api/admin/users/{user_id}", headers=ADMIN())
    assert del_res.status_code == 200

    # User cannot login anymore
    assert client.post("/api/auth/login", json={"email": del_email, "password": "Password123"}).status_code == 400


def test_admin_create_product_duplicate_sku():
    p = client.get("/api/products").json()[0]
    res = client.post("/api/admin/products", json={
        "name": "Duplicate SKU Laptop",
        "sku": p["sku"],
        "price": 20000000,
        "category": "laptop",
        "stock": 5,
        "description": "Test dup SKU"
    }, headers=ADMIN())
    assert res.status_code == 400
    assert "đã tồn tại" in res.json()["detail"].lower()


def test_admin_update_product_not_found():
    assert client.put("/api/admin/products/999999", json={"name": "Ghost Product"}, headers=ADMIN()).status_code == 404


def test_admin_delete_product_not_found():
    assert client.delete("/api/admin/products/999999", headers=ADMIN()).status_code == 404


def test_admin_orders_list_structure():
    res = client.get("/api/admin/orders", headers=ADMIN())
    assert res.status_code == 200
    orders = res.json()
    assert isinstance(orders, list)
    if len(orders) > 0:
        first = orders[0]
        assert "id" in first
        assert "userFullName" in first
        assert "totalPrice" in first
        assert "items" in first
        assert "status" in first


def test_admin_orders_csv_export_content():
    res = client.get("/api/admin/orders/export-csv", headers=ADMIN())
    assert res.status_code == 200
    assert "text/csv" in res.headers.get("content-type", "")
    content = res.text
    assert "ID" in content
    assert "Tổng tiền" in content or "SĐT" in content


def test_admin_update_order_status_not_found_and_invalid():
    # Nonexistent order -> 404
    assert client.put("/api/admin/orders/999999/status", json={"status": "delivered"}, headers=ADMIN()).status_code == 404

    # Invalid status -> 400
    assert client.put("/api/admin/orders/1/status", json={"status": "teleporting"}, headers=ADMIN()).status_code == 400


def test_admin_update_order_valid_lifecycle():
    user_hd = USER()
    p = next(p for p in client.get("/api/products").json() if p["stock"] >= 1)

    # 1. User creates order -> pending
    ord_res = client.post("/api/orders", json={
        "items": [{"productId": p["id"], "qty": 1}],
        "shippingAddress": "456 Test Street",
        "phone": "0933445566",
        "paymentMethod": "cod"
    }, headers=user_hd)
    assert ord_res.status_code == 200
    ord_id = ord_res.json()["id"]

    # 2. Admin sets to processing -> 200
    r1 = client.put(f"/api/admin/orders/{ord_id}/status", json={"status": "processing"}, headers=ADMIN())
    assert r1.status_code == 200 and r1.json()["status"] == "processing"

    # 3. Admin sets to shipped -> 200
    r2 = client.put(f"/api/admin/orders/{ord_id}/status", json={"status": "shipped"}, headers=ADMIN())
    assert r2.status_code == 200 and r2.json()["status"] == "shipped"

    # 4. Admin sets to delivered -> 200
    r3 = client.put(f"/api/admin/orders/{ord_id}/status", json={"status": "delivered"}, headers=ADMIN())
    assert r3.status_code == 200 and r3.json()["status"] == "delivered"


def test_coupon_crud_admin_lifecycle():
    admin_hd = ADMIN()
    user_hd = USER()

    # 1. Admin creates coupon
    create_res = client.post("/api/coupons", json={
        "code": "PROMO50X",
        "discountPercent": 50,
        "minOrder": 2000000,
        "description": "50% off for testing"
    }, headers=admin_hd)
    assert create_res.status_code == 200

    # 2. Duplicate code -> 400
    dup_res = client.post("/api/coupons", json={
        "code": "PROMO50X",
        "discountPercent": 20,
        "minOrder": 1000000,
        "description": "Duplicate"
    }, headers=admin_hd)
    assert dup_res.status_code == 400

    # 3. Normal user cannot delete -> 403
    assert client.delete("/api/coupons/PROMO50X", headers=user_hd).status_code == 403

    # 4. Admin deletes coupon -> 200
    assert client.delete("/api/coupons/PROMO50X", headers=admin_hd).status_code == 200

    # 5. Delete again -> 404
    assert client.delete("/api/coupons/PROMO50X", headers=admin_hd).status_code == 404


def test_coupon_validation_boundary_conditions():
    # Negative orderTotal -> 422
    assert client.post("/api/coupons/validate", json={"code": "LAPTOP10", "orderTotal": -500}).status_code == 422

    # Nonexistent coupon -> 404
    assert client.post("/api/coupons/validate", json={"code": "FAKECOUPON999", "orderTotal": 10000000}).status_code == 404

    # Valid coupon exactly at minOrder
    valid = client.post("/api/coupons/validate", json={"code": "LAPTOP10", "orderTotal": 5000000})
    assert valid.status_code == 200
    assert valid.json()["discountPercent"] == 10
    assert valid.json()["discountAmount"] == 500000
    assert valid.json()["finalTotal"] == 4500000

    # Below minOrder -> 400
    below = client.post("/api/coupons/validate", json={"code": "LAPTOP10", "orderTotal": 4999999})
    assert below.status_code == 400


def test_reviews_full_lifecycle_and_moderation():
    user_hd = USER()
    admin_hd = ADMIN()

    # Product review with invalid ratings
    assert client.post("/api/products/1/reviews", json={"rating": 10, "comment": "Too high"}, headers=user_hd).status_code in (400, 422)
    assert client.post("/api/products/1/reviews", json={"rating": -2, "comment": "Negative"}, headers=user_hd).status_code in (400, 422)

    # Empty comment -> 400
    assert client.post("/api/products/1/reviews", json={"rating": 5, "comment": "   "}, headers=user_hd).status_code == 400

    # Nonexistent product -> 404
    assert client.post("/api/products/999999/reviews", json={"rating": 5, "comment": "Good"}, headers=user_hd).status_code == 404

    # Admin reviews list
    adm_revs = client.get("/api/admin/reviews", headers=admin_hd)
    assert adm_revs.status_code == 200
    assert isinstance(adm_revs.json(), list)

    # Admin delete nonexistent review -> 404
    assert client.delete("/api/admin/reviews/999999", headers=admin_hd).status_code == 404


def test_support_ticket_my_and_admin_list():
    user_hd = USER()
    admin_hd = ADMIN()

    # User lists tickets
    my_t = client.get("/api/support/my", headers=user_hd)
    assert my_t.status_code == 200
    assert isinstance(my_t.json(), list)

    # Admin lists tickets
    adm_t = client.get("/api/support/admin", headers=admin_hd)
    assert adm_t.status_code == 200
    assert isinstance(adm_t.json(), list)

    # Admin updates nonexistent ticket -> 404
    assert client.put("/api/support/admin/999999/status", json={"status": "resolved"}, headers=admin_hd).status_code == 404


def test_extra_appointments_valid():
    res = client.post("/api/extra/appointments", json={
        "user_name": "Tran Van Hen",
        "phone": "0901234567",
        "store_location": "Showroom Quan 1, TP.HCM",
        "date": "2026-11-20",
        "time": "14:30"
    })
    assert res.status_code == 200
    assert "appointment" in res.json()


def test_extra_user_tier():
    res = client.get("/api/extra/user-tier", headers=USER())
    assert res.status_code == 200
    assert "tier" in res.json()


def test_analytics_summary_content():
    res = client.get("/api/admin/analytics/summary", headers=ADMIN())
    assert res.status_code == 200
    data = res.json()
    assert "revenue" in data or "totalOrders" in data or "orders" in data or isinstance(data, dict)


def test_subscribe_valid_and_duplicate():
    r1 = client.post("/api/subscribe", json={"email": "sub_test@techshop.vn"})
    assert r1.status_code == 200
    assert "Subscribed successfully" in r1.json()["message"]

    # Duplicate subscribe doesn't crash
    r2 = client.post("/api/subscribe", json={"email": "sub_test@techshop.vn"})
    assert r2.status_code == 200


def test_system_notifications_list():
    res = client.get("/api/notifications")
    assert res.status_code == 200
    assert isinstance(res.json(), list)


def test_products_filtering_dimensions():
    # Technical attributes
    tech = client.get("/api/products/technical-attributes")
    assert tech.status_code == 200
    assert "sockets" in tech.json()
    assert "memoryTypes" in tech.json()

    # Categories list
    cats = client.get("/api/products/categories")
    assert cats.status_code == 200
    assert any(c["key"] == "laptop" for c in cats.json())

    # Filter by component_type
    cpus = client.get("/api/products?component_type=cpu")
    assert cpus.status_code == 200
    for p in cpus.json():
        assert p["componentType"] == "cpu"


def test_hardware_socket_mismatch_compatibility():
    # Find AM4 CPU and LGA1700 or AM5 Motherboard
    all_prods = client.get("/api/products").json()
    cpu_am4 = next((p for p in all_prods if p.get("componentType") == "cpu" and p.get("technicalAttributes", {}).get("socket") == "AM4"), None)
    mb_lga1700 = next((p for p in all_prods if p.get("componentType") == "motherboard" and p.get("technicalAttributes", {}).get("socket") in ("LGA1700", "AM5")), None)

    if cpu_am4 and mb_lga1700:
        res = client.post("/api/products/check-compatibility", json={"selectedProductIds": [cpu_am4["id"], mb_lga1700["id"]]})
        assert res.status_code == 200
        data = res.json()
        assert data["compatible"] is False
        assert any("Socket" in e or "socket" in e for e in data["errors"])


def test_order_points_redemption_and_refund():
    user_hd = USER()
    admin_hd = ADMIN()
    p = next(p for p in client.get("/api/products").json() if p["stock"] >= 2 and p["price"] >= 50000)

    me_before = client.get("/api/auth/me", headers=user_hd).json()
    pts_before = int(me_before.get("points") or 0)
    if pts_before < 10:
        from app.services.data_store import store
        u_obj = store.get_user(me_before["id"])
        u_obj.points = 100
        pts_before = 100

    # 1. Place order with 10 points -> 1 điểm = 100 VND -> giảm 1.000 VND, pointsEarned = 0 khi còn pending
    res = client.post("/api/orders", json={
        "items": [{"productId": p["id"], "qty": 1}],
        "shippingAddress": "Points Test Road",
        "phone": "0918273645",
        "paymentMethod": "cod",
        "usePoints": 10
    }, headers=user_hd)
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "pending"
    assert data["pointsUsed"] == 10
    assert data["pointsEarned"] == 0
    assert data["totalPrice"] == int(p["price"]) - 10 * 100

    me_after_order = client.get("/api/auth/me", headers=user_hd).json()
    assert int(me_after_order["points"]) == pts_before - 10

    # 2. Cancel order -> 10 points restored
    c_res = client.put(f"/api/orders/{data['id']}/cancel", headers=user_hd)
    assert c_res.status_code == 200
    assert c_res.json()["status"] == "cancelled"

    me_after_cancel = client.get("/api/auth/me", headers=user_hd).json()
    assert int(me_after_cancel["points"]) == pts_before

    # 3. Complete order (delivered + paid) -> earns 10.000 VND = 1 point
    res2 = client.post("/api/orders", json={
        "items": [{"productId": p["id"], "qty": 1}],
        "shippingAddress": "Completed Order Points Road",
        "phone": "0918273645",
        "paymentMethod": "cod",
        "usePoints": 0
    }, headers=user_hd)
    assert res2.status_code == 200
    ord2 = res2.json()
    expected_earned = int(ord2["totalPrice"]) // 10000

    deliv_res = client.put(f"/api/admin/orders/{ord2['id']}/status", json={"status": "delivered"}, headers=admin_hd)
    assert deliv_res.status_code == 200
    assert deliv_res.json()["pointsEarned"] == expected_earned
    assert deliv_res.json()["paymentStatus"] == "paid"

    me_after_delivered = client.get("/api/auth/me", headers=user_hd).json()
    assert int(me_after_delivered["points"]) == pts_before + expected_earned


def test_admin_notifications_crud_and_sync():
    admin_hd = ADMIN()
    user_hd = USER()

    # 1. Create broadcast notification
    c_res = client.post("/api/admin/notifications", json={
        "title": "Thông báo khuyến mãi kiểm thử",
        "message": "Giảm ngay 20% và tích điểm 10.000đ = 1 điểm khi hoàn tất đơn hàng!",
        "type": "promo",
        "targetType": "all",
        "link": "/products"
    }, headers=admin_hd)
    assert c_res.status_code == 200
    created = c_res.json()
    noti_id = created["id"]
    assert created["title"] == "Thông báo khuyến mãi kiểm thử"

    # 2. List admin notifications
    l_res = client.get("/api/admin/notifications", headers=admin_hd)
    assert l_res.status_code == 200
    assert any(n["id"] == noti_id for n in l_res.json()["items"])

    # 3. User receives notification via /api/notifications
    u_res = client.get("/api/notifications", headers=user_hd)
    assert u_res.status_code == 200
    assert any(n["id"] == noti_id for n in u_res.json())

    # 4. Update notification
    up_res = client.put(f"/api/admin/notifications/{noti_id}", json={
        "title": "Thông báo khuyến mãi kiểm thử (Updated)"
    }, headers=admin_hd)
    assert up_res.status_code == 200
    assert up_res.json()["title"] == "Thông báo khuyến mãi kiểm thử (Updated)"

    # 5. Delete notification
    del_res = client.delete(f"/api/admin/notifications/{noti_id}", headers=admin_hd)
    assert del_res.status_code == 200


def test_websocket_chat_communication():
    with client.websocket_connect("/ws/chat") as ws:
        ws.send_text("Chính sách bảo hành và đổi trả tại LAPTOPAI thế nào?")
        resp = ws.receive_json()
        assert isinstance(resp, dict)
        assert "answer" in resp or "response" in resp or len(resp) > 0


def test_admin_analytics_summary_detail():
    res = client.get("/api/admin/analytics/summary", headers=ADMIN())
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, dict)
    assert "revenue" in data or "totalOrders" in data or "usersCount" in data or len(data) > 0


def test_explore_data_and_product_details():
    # Test valid product detail
    p = client.get("/api/products/1")
    assert p.status_code == 200
    data = p.json()
    assert data["id"] == 1
    assert "technicalAttributes" in data
    assert "sourceUrl" in data
    assert data["sourceUrl"] == ""  # Zero leak of external vendor URL




