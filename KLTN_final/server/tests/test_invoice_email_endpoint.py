import sys
from pathlib import Path
server_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(server_root))

from fastapi.testclient import TestClient
from app.main import app
from app.services.data_store import store
from app.api.routes.auth import create_token

client = TestClient(app)

def test_send_invoice_email_endpoint():
    print("\n--- Testing POST /api/orders/{order_id}/send-invoice-email ---")
    users = store.list_users()
    test_user = next((u for u in users if u.role != "admin"), users[0])
    token = create_token(test_user.id, test_user.role)
    headers = {"Authorization": f"Bearer {token}"}

    # Đảm bảo có đơn hàng của user
    orders = store.list_orders_for_user(test_user.id)
    if not orders:
        products = list(store.products.values())
        order = store.create_order(
            user_id=test_user.id,
            phone="0912345678",
            shipping_address="123 Nguyễn Huệ, Quận 1, TP.HCM",
            items=[{"product_id": products[0].id, "qty": 1}],
            payment_method="bank"
        )
    else:
        order = orders[0]

    order_id = order.id
    target_email = "khachhang_test@gmail.com"

    res = client.post(
        f"/api/orders/{order_id}/send-invoice-email",
        json={"email": target_email},
        headers=headers
    )
    print("Send invoice status:", res.status_code)
    print("Response JSON:", res.json())
    assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text}"

    data = res.json()
    assert data["success"] is True
    assert data["recipient"] == target_email
    preview_file = Path(data["previewFile"])
    assert preview_file.exists(), f"Preview file {preview_file} must exist"
    print(f"✅ Success! Invoice email preview verified at: {preview_file}")

if __name__ == "__main__":
    test_send_invoice_email_endpoint()
