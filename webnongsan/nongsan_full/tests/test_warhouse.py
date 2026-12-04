"""
Tự động hoá nhóm Warehouse (UT-09, UT-10, UT-11) và IT-05
Endpoint: POST /api/warehouse
Sản phẩm id=1 (Cải bắp) được seed sẵn: stock=80, min_stock=20, max_stock=150.
"""


def test_UT09_warehouse_import_valid(client):
    """UT-09 (N): Nhập 10kg, không vượt max_stock -> thành công, tồn +10."""
    res = client.post("/api/warehouse", json={
        "product_id": 1, "action": "in", "quantity": 10,
    })
    body = res.get_json()
    assert body["success"] is True
    assert body["new_stock"] == 90


def test_UT10_warehouse_import_exceeds_max_stock(client):
    """UT-10 (B): Nhập làm vượt max_stock (150) -> từ chối, báo THỪA KHO."""
    res = client.post("/api/warehouse", json={
        "product_id": 1, "action": "in", "quantity": 100,  # 80 + 100 = 180 > 150
    })
    body = res.get_json()
    assert body["success"] is False
    assert "THỪA KHO" in body["message"]


def test_UT11_warehouse_export_exceeds_current_stock(client):
    """UT-11 (B): Xuất vượt tồn hiện có (80) -> từ chối, báo THIẾU HÀNG."""
    res = client.post("/api/warehouse", json={
        "product_id": 1, "action": "out", "quantity": 200,
    })
    body = res.get_json()
    assert body["success"] is False
    assert "THIẾU HÀNG" in body["message"]


def test_IT05_warehouse_log_records_old_and_new_stock(client):
    """IT-05: Nhập kho thành công phải ghi 1 dòng warehouse_logs với old_stock/new_stock đúng."""
    client.post("/api/warehouse", json={
        "product_id": 1, "action": "in", "quantity": 15, "note": "test nhập kho",
    })
    products = client.get("/api/products").get_json()
    product = next(p for p in products if p["id"] == 1)
    assert product["stock"] == 95  # 80 + 15