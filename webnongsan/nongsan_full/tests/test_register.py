"""Tự động hoá nhóm Register (UT-01 .. UT-05) - Endpoint: POST /api/register"""


def test_UT01_register_valid(client):
    """UT-01 (N): Đăng ký hợp lệ -> thành công."""
    res = client.post("/api/register", json={
        "fullname": "Nguyễn Văn A", "username": "nguyenvana", "password": "123456",
    })
    body = res.get_json()
    assert res.status_code == 200
    assert body["success"] is True
    assert body["user"]["username"] == "nguyenvana"
    assert body["user"]["role"] == "customer"


def test_UT02_register_missing_fullname(client):
    """UT-02 (A): Bỏ trống họ tên -> từ chối."""
    res = client.post("/api/register", json={
        "fullname": "", "username": "user01", "password": "123456",
    })
    body = res.get_json()
    assert body["success"] is False
    assert "đầy đủ" in body["message"]


def test_UT03_register_username_below_min_length(client):
    """UT-03 (B): username 3 ký tự (< 4) -> từ chối."""
    res = client.post("/api/register", json={
        "fullname": "Nguyễn Văn C", "username": "abc", "password": "123456",
    })
    body = res.get_json()
    assert body["success"] is False
    assert ">= 4" in body["message"]


def test_UT04_register_password_below_min_length(client):
    """UT-04 (B): password 5 ký tự (< 6) -> từ chối."""
    res = client.post("/api/register", json={
        "fullname": "Nguyễn Văn D", "username": "userd04", "password": "12345",
    })
    body = res.get_json()
    assert body["success"] is False
    assert ">= 6" in body["message"]


def test_UT05_register_duplicate_username(client):
    """UT-05 (A): username đã tồn tại -> từ chối."""
    client.post("/api/register", json={
        "fullname": "Nguyễn Văn E", "username": "nguyenvane", "password": "123456",
    })
    res = client.post("/api/register", json={
        "fullname": "Người khác", "username": "nguyenvane", "password": "999999",
    })
    body = res.get_json()
    assert body["success"] is False
    assert "đã tồn tại" in body["message"]