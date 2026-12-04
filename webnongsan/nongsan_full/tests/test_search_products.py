"""Tự động hoá UT-08, IT-03, IT-04 - Endpoint: GET /api/products, /api/search-products"""


def test_UT08_search_by_keyword(client):
    """UT-08 (N): Tìm theo từ khoá 'Cải' -> chỉ trả sản phẩm active khớp tên."""
    res = client.get("/api/search-products?keyword=Cải")
    results = res.get_json()
    assert len(results) >= 1
    assert all("cải" in r["name"].lower() or "cải" in r["desc"].lower() for r in results)


def test_IT03_shop_list_shows_only_active_products(client):
    """IT-03: Danh sách /api/products chỉ hiển thị sản phẩm active=1."""
    res = client.get("/api/products")
    results = res.get_json()
    assert len(results) == 12
    assert all(r.get("active", 1) != 0 for r in results)


def test_IT04_search_filter_by_price_range(client):
    """IT-04: Lọc theo khoảng giá trả đúng kết quả, sắp xếp theo tên."""
    res = client.get("/api/search-products?min_price=10000&max_price=20000")
    results = res.get_json()
    assert all(10000 <= r["price"] <= 20000 for r in results)
    names = [r["name"] for r in results]
    assert names == sorted(names)


def test_IT04_search_filter_by_category(client):
    """IT-04: Lọc theo danh mục 'qua' (quả) chỉ trả đúng danh mục đó."""
    res = client.get("/api/search-products?cat=qua")
    results = res.get_json()
    assert len(results) >= 1
    assert all(r["cat"] == "qua" for r in results)