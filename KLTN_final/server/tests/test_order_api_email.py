import sys
from pathlib import Path
server_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(server_root))

from fastapi.testclient import TestClient
from app.main import app
from app.services.data_store import store
from app.api.routes.auth import create_token

client = TestClient(app)

def test_create_order_sends_email():
    print("\n--- Testing POST /api/orders sends confirmation email ---")
    users = store.list_users()
    test_user = next((u for u in users if u.role != "admin"), users[0])
    token = create_token(test_user.id, test_user.role)
    headers = {"Authorization": f"Bearer {token}"}

    # Đảm bảo có sản phẩm tồn kho
    products = list(store.products.values())
    assert len(products) > 0, "Must have products in store"
    product = products[0]
    product.stock = max(product.stock, 10)

    payload = {
        "phone": "0987654321",
        "shippingAddress": "456 Đường Lê Lợi, Quận 1, TP.HCM",
        "items": [
            {"productId": product.id, "qty": 1}
        ],
        "paymentMethod": "cod",
        "note": "Xin vui lòng bọc chống sốc kỹ"
    }

    res = client.post("/api/orders", json=payload, headers=headers)
    print("Order create status:", res.status_code)
    assert res.status_code == 200, f"Order creation failed: {res.text}"
    order_data = res.json()
    order_id = order_data["id"]
    print(f"Created order #{order_id}")

    preview_file = Path("d:/KLTN/KLTN_final/scratch") / f"last_sent_order_{order_id}.html"
    assert preview_file.exists(), f"Preview file {preview_file} must exist"
    print(f"✅ Order confirmation email sent and preview saved at: {preview_file}")

if __name__ == "__main__":
    test_create_order_sends_email()
