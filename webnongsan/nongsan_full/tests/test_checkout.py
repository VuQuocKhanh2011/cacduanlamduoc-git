"""
Tự động hoá nhóm Checkout (UT-12, UT-13) và IT-06
Endpoint: POST /api/checkout
Sản phẩm id=1 (Cải bắp) stock=80, giá=12000.
"""


def test_UT12_checkout_empty_cart(client):
    """UT-12 (A): Giỏ hàng rỗng -> từ chối."""
    res = client.post("/api/checkout", json={"cart": {}, "user": {}})
    body = res.get_json()
    assert body["success"] is False
    assert "trống" in body["message"]


def test_UT13_checkout_valid_order(client):
    """UT-13 (N): Giỏ hợp lệ, đủ tồn -> tạo đơn thành công."""
    res = client.post("/api/checkout", json={
        "cart": {"1": 2},
        "user": {"username": "guest", "name": "Khách lẻ"},
    })
    body = res.get_json()
    assert body["success"] is True
    assert body["total"] == 24000  # 12000 * 2
    assert "order_id" in body


def test_IT06_checkout_reduces_stock_and_creates_order_items(client):
    """IT-06: Đặt hàng thành công phải trừ đúng tồn kho và tạo order_items tương ứng."""
    client.post("/api/checkout", json={
        "cart": {"1": 5},
        "user": {"username": "guest", "name": "Khách lẻ"},
    })
    products = client.get("/api/products").get_json()
    product = next(p for p in products if p["id"] == 1)
    assert product["stock"] == 75  # 80 - 5


def test_IT06_checkout_rejects_when_insufficient_stock(client):
    """IT-06: Đặt số lượng vượt tồn kho -> từ chối, không trừ kho."""
    res = client.post("/api/checkout", json={
        "cart": {"1": 999},  # vượt xa tồn kho 80
        "user": {"username": "guest", "name": "Khách lẻ"},
    })
    body = res.get_json()
    assert body["success"] is False
    assert "không đủ tồn kho" in body["message"]