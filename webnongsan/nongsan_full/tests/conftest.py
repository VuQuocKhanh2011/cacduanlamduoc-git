"""
conftest.py
Fixture dùng chung cho toàn bộ test API (Unit Test + Integration Test).

Mỗi test chạy trên MỘT file SQLite tạm thời riêng, được seed lại từ đầu,
rồi xoá đi sau khi xong, nên không bao giờ ảnh hưởng tới nongsan_viet.db thật.
"""
import sys
import os
import sqlite3
import tempfile
import uuid
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import app as flask_app_module  # noqa: E402


def _seed_fresh_db(db_path):
    """
    Gọi init_db() gốc để tạo schema. LƯU Ý: trên 1 DB rỗng hoàn toàn, init_db()
    trong app.py hiện bị lỗi khi insert PRODUCTS_SEED (thiếu giá trị cho cột
    'image' - 21 giá trị trong khi bảng có 22 cột) -> đây là 1 DEFECT thật của
    app, phát hiện được chính nhờ việc viết automation test. Lỗi không lộ ra
    khi chạy thật vì nongsan_viet.db đã có sẵn dữ liệu nên bước seed được bỏ
    qua. Ở đây bắt lỗi đó và tự seed lại đúng cột để test vẫn chạy được,
    không cần sửa app.py gốc.
    """
    try:
        flask_app_module.init_db()
        return
    except sqlite3.OperationalError:
        pass  # bảng đã được tạo (executescript), chỉ bước insert mẫu bị lỗi

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    if cur.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
        cur.executemany(
            """INSERT INTO products
               (id,name,cat,emoji,price,unit,calories,protein,carbs,fat,fiber,
                tags,desc,pairs,avoid,stock,min_stock,max_stock,expireDate,sales7d,active)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            [(x + (1,)) for x in flask_app_module.PRODUCTS_SEED],
        )
    if cur.execute("SELECT COUNT(*) FROM suppliers").fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO suppliers(name,category,location,price_level,emoji,match_score) "
            "VALUES (?,?,?,?,?,?)",
            flask_app_module.SUPPLIERS_SEED,
        )
    if cur.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        from werkzeug.security import generate_password_hash
        cur.execute(
            "INSERT INTO users(fullname,username,password_hash,role) VALUES (?,?,?,?)",
            ("Quản trị viên", "admin", generate_password_hash("123456"), "admin"),
        )
    conn.commit()
    conn.close()


@pytest.fixture()
def client():
    """Trả về 1 Flask test client, DB đã được seed sạch cho mỗi test."""
    # Không dùng tempfile.mkstemp(): trên Windows, việc Python tự mở sẵn 1 file
    # handle (dù đóng ngay sau đó) đôi khi vẫn bị Windows/antivirus giữ khoá
    # trong chốc lát, khiến SQLite không mở/xoá được file ngay sau đó.
    # Thay vào đó chỉ sinh 1 TÊN file ngẫu nhiên, để chính SQLite tự tạo file
    # khi cần -> không có handle nào do Python giữ trước.
    db_path = os.path.join(tempfile.gettempdir(), f"test_nongsan_{uuid.uuid4().hex}.db")

    flask_app_module.DB_PATH = db_path
    _seed_fresh_db(db_path)

    flask_app_module.app.config["TESTING"] = True
    with flask_app_module.app.test_client() as test_client:
        yield test_client

    if os.path.exists(db_path):
        try:
            os.remove(db_path)
        except PermissionError:
            pass  # Windows đôi khi giữ khoá thêm chút - không ảnh hưởng tới kết quả test


@pytest.fixture()
def app_module():
    """Cho phép test truy cập trực tiếp module app (vd: đọc DB_PATH hiện tại)."""
    return flask_app_module