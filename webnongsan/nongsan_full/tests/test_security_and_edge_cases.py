"""
Bộ test này KHÔNG dựa theo code hiện có — mà dựa theo YÊU CẦU NGHIỆP VỤ ĐÚNG
(Chương 1: chỉ admin mới được xem dữ liệu khách hàng/nhân viên; dữ liệu đầu
vào sai kiểu phải được từ chối nhẹ nhàng, không được crash server).
Mục tiêu: phát hiện lỗi thật, nên các test này ĐƯỢC PHÉP FAIL.
"""


# ---------------------------------------------------------------------------
# NHÓM 1: Lộ dữ liệu do thiếu kiểm tra quyền (Broken Access Control)
# ---------------------------------------------------------------------------

def test_SEC01_customer_list_requires_admin(client):
    """
    SEC-01: Theo nghiệp vụ, chỉ Admin được xem danh sách khách hàng.
    Thực tế: GET /api/customers không hề kiểm tra ai đang gọi -> BẤT KỲ AI
    (kể cả chưa đăng nhập) cũng gọi thẳng API này và lấy được toàn bộ
    SĐT/địa chỉ/email của khách hàng.
    """
    client.post("/api/register", json={
        "fullname": "Khách Bí Mật", "username": "khachbimat",
        "password": "123456", "phone": "0909999999", "email": "bimat@example.com",
    })
    res = client.get("/api/customers")
    body = res.get_json()
    leaked = any(c["username"] == "khachbimat" for c in body)
    assert not leaked, (
        "LỖI BẢO MẬT: /api/customers trả về dữ liệu khách hàng (SĐT, email, "
        "địa chỉ) cho người gọi chưa đăng nhập / không có quyền."
    )


def test_SEC02_staff_list_requires_admin(client):
    """SEC-02: GET /api/staff không kiểm tra quyền -> lộ danh sách nhân viên."""
    res = client.get("/api/staff")
    assert res.status_code in (401, 403), (
        f"LỖI BẢO MẬT: /api/staff trả HTTP {res.status_code} và dữ liệu nhân "
        f"viên cho request không có quyền admin (API hiện không chặn)."
    )


def test_SEC03_login_history_requires_admin(client):
    """SEC-03: GET /api/login-history không kiểm tra quyền -> lộ IP, lịch sử đăng nhập mọi tài khoản."""
    res = client.get("/api/login-history")
    assert res.status_code in (401, 403), (
        f"LỖI BẢO MẬT: /api/login-history trả HTTP {res.status_code} và lộ "
        f"IP/lịch sử đăng nhập của toàn hệ thống cho bất kỳ ai gọi tới."
    )


def test_SEC04_admin_username_in_body_is_not_real_authentication(client):
    """
    SEC-04: /api/admin/create-staff 'xác thực' admin chỉ bằng cách đọc
    admin_username do CHÍNH CLIENT gửi lên trong JSON, rồi tra xem username
    đó có role=admin không - không dùng session/token thật. Nghĩa là chỉ cần
    BIẾT username của admin (vd: 'admin' - giá trị mặc định ai cũng đoán
    được) là tạo được tài khoản nhân viên mới mà KHÔNG CẦN BIẾT MẬT KHẨU.
    """
    res = client.post("/api/admin/create-staff", json={
        "admin_username": "admin",
        "fullname": "Nhân viên giả mạo",
        "username": "nhanviengia",
        "password": "123456",
    })
    body = res.get_json()
    assert body["success"] is False, (
        "LỖI BẢO MẬT: tạo được tài khoản nhân viên chỉ bằng cách đoán đúng "
        "username admin, không cần mật khẩu admin (API không xác thực phiên "
        "đăng nhập thật, chỉ tin vào trường admin_username do client gửi lên)."
    )


# ---------------------------------------------------------------------------
# NHÓM 2: Dữ liệu đầu vào sai kiểu / thiếu field -> kỳ vọng từ chối nhẹ nhàng
# ---------------------------------------------------------------------------

def test_EDGE01_warehouse_non_numeric_quantity_should_not_crash(client):
    """
    EDGE-01: quantity gửi lên là chuỗi không phải số (vd: 'abc').
    Kỳ vọng: trả success=False kèm message rõ ràng (HTTP 200).
    Thực tế: float('abc') ném ValueError không được bắt -> Flask trả lỗi
    500 Internal Server Error, không phải JSON thân thiện.
    """
    res = client.post("/api/warehouse", json={
        "product_id": 1, "action": "in", "quantity": "abc",
    })
    assert res.status_code == 200, (
        f"LỖI XỬ LÝ DỮ LIỆU: gửi quantity không phải số khiến server trả "
        f"HTTP {res.status_code} (crash) thay vì từ chối nhẹ nhàng bằng JSON."
    )


def test_EDGE02_checkout_non_numeric_product_id_should_not_crash(client):
    """
    EDGE-02: cart có product_id không phải số (vd: {'abc': 1}).
    Kỳ vọng: trả success=False kèm message rõ ràng (HTTP 200).
    Thực tế: int('abc') ném ValueError không được bắt -> HTTP 500.
    """
    res = client.post("/api/checkout", json={
        "cart": {"abc": 1}, "user": {"username": "guest"},
    })
    assert res.status_code == 200, (
        f"LỖI XỬ LÝ DỮ LIỆU: cart chứa product_id không hợp lệ khiến server "
        f"trả HTTP {res.status_code} (crash) thay vì từ chối nhẹ nhàng."
    )


def test_EDGE03_warehouse_negative_quantity_rejected(client):
    """EDGE-03: quantity âm phải bị từ chối giống như quantity=0."""
    res = client.post("/api/warehouse", json={
        "product_id": 1, "action": "in", "quantity": -5,
    })
    body = res.get_json()
    assert body["success"] is False, "Số lượng âm (-5) phải bị từ chối nhưng lại được chấp nhận."