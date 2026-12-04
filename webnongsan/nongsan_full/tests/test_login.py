"""Tự động hoá nhóm Login (UT-06, UT-07) và IT-01 - Endpoint: POST /api/login"""


def test_UT06_login_valid_admin(client):
    """UT-06 (N): Đăng nhập admin/123456 -> thành công."""
    res = client.post("/api/login", json={"username": "admin", "password": "123456"})
    body = res.get_json()
    assert body["success"] is True
    assert body["user"]["role"] == "admin"


def test_UT07_login_wrong_password(client):
    """UT-07 (A): Sai mật khẩu -> từ chối."""
    res = client.post("/api/login", json={"username": "admin", "password": "sai_mat_khau"})
    body = res.get_json()
    assert body["success"] is False
    assert "Sai tài khoản hoặc mật khẩu" in body["message"]


def test_IT01_login_history_recorded_on_success(client):
    """IT-01: Đăng nhập thành công phải ghi login_history status=success."""
    client.post("/api/login", json={"username": "admin", "password": "123456"})
    history = client.get("/api/login-history").get_json()
    assert any(h["username"] == "admin" and h["status"] == "success" for h in history)


def test_IT01_login_history_recorded_on_failure(client):
    """IT-01: Đăng nhập thất bại phải ghi login_history status=failed."""
    client.post("/api/login", json={"username": "admin", "password": "sai"})
    history = client.get("/api/login-history").get_json()
    assert any(h["username"] == "admin" and h["status"] == "failed" for h in history)