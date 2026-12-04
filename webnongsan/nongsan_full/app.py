from flask import Flask, request, jsonify, send_from_directory
import sqlite3
import json
from pathlib import Path
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
import base64
from groq import Groq
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "nongsan_viet.db"

app = Flask(__name__, static_folder=str(BASE_DIR), static_url_path="")


load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# ===== UPLOAD IMAGE CONFIG =====
UPLOAD_FOLDER = BASE_DIR / "uploads"
UPLOAD_FOLDER.mkdir(exist_ok=True)
app.config['UPLOAD_FOLDER'] = str(UPLOAD_FOLDER)

# ===== DỮ LIỆU MẪU SẢN PHẨM =====
PRODUCTS_SEED = [
    (1,'Cải bắp','rau','🥬',12000,'kg',25,1.3,5.8,0.1,2.5,json.dumps(['Vitamin C','Rau xanh'],ensure_ascii=False),'Cải bắp Đà Lạt tươi giòn, giàu vitamin C và chất xơ. Thích hợp xào, luộc, salad.',json.dumps(['🥕 Cà rốt','🍅 Cà chua','🧄 Tỏi'],ensure_ascii=False),json.dumps(['🍈 Dưa hấu (gây đầy bụng)'],ensure_ascii=False),80,20,150,'2026-05-05',32),
    (2,'Cà rốt','cu','🥕',18000,'kg',41,0.9,9.6,0.2,2.8,json.dumps(['Beta-carotene','Vitamin A'],ensure_ascii=False),'Cà rốt tươi đất đỏ Lâm Đồng, giàu beta-carotene, ngọt tự nhiên.',json.dumps(['🥬 Cải bắp','🧅 Hành','🍖 Thịt bò'],ensure_ascii=False),json.dumps(['🍋 Chanh (phá hủy vitamin C)'],ensure_ascii=False),60,15,120,'2026-05-08',26),
    (3,'Cà chua','rau','🍅',22000,'kg',18,0.9,3.9,0.2,1.2,json.dumps(['Lycopene','Vitamin C'],ensure_ascii=False),'Cà chua bi đỏ Đà Lạt, ngọt chua tự nhiên, giàu lycopene chống oxy hóa.',json.dumps(['🧅 Hành tây','🥬 Cải','🫑 Ớt chuông'],ensure_ascii=False),json.dumps(['🥒 Dưa leo (mất vitamin C khi kết hợp)'],ensure_ascii=False),45,20,100,'2026-04-29',38),
    (4,'Rau muống','rau','🌿',8000,'bó',19,2.6,3.1,0.2,2.1,json.dumps(['Sắt','Canxi'],ensure_ascii=False),'Rau muống sạch, giàu sắt và canxi. Xào tỏi cực ngon.',json.dumps(['🧄 Tỏi','🌶️ Ớt','🍖 Thịt lợn'],ensure_ascii=False),json.dumps(['🥛 Sữa (cản trở hấp thụ sắt)'],ensure_ascii=False),30,10,60,'2026-04-27',24),
    (5,'Xoài','qua','🥭',35000,'kg',60,0.8,15,0.4,1.6,json.dumps(['Vitamin C','Vitamin A'],ensure_ascii=False),'Xoài cát Hòa Lộc ngọt thơm, giàu vitamin C và enzyme tiêu hóa.',json.dumps(['🍍 Dứa','🫐 Việt quất','🍋 Chanh'],ensure_ascii=False),json.dumps(['🥛 Sữa (gây khó tiêu)'],ensure_ascii=False),40,10,80,'2026-04-28',18),
    (6,'Chuối','qua','🍌',15000,'nải',89,1.1,22.8,0.3,2.6,json.dumps(['Kali','Vitamin B6'],ensure_ascii=False),'Chuối tiêu vàng tự nhiên, giàu kali và vitamin B6, tốt cho tim mạch.',json.dumps(['🍯 Mật ong','🥛 Sữa chua','🌾 Yến mạch'],ensure_ascii=False),json.dumps(['🥤 Nước có ga (đầy hơi)'],ensure_ascii=False),55,20,100,'2026-05-03',30),
    (7,'Khoai lang','cu','🍠',14000,'kg',86,1.6,20,0.1,3.0,json.dumps(['Vitamin A','Chất xơ'],ensure_ascii=False),'Khoai lang mật ngọt, giàu vitamin A và chất xơ, chỉ số GI thấp.',json.dumps(['🥛 Sữa','🍯 Mật ong','🌰 Hạt'],ensure_ascii=False),json.dumps(['🍎 Táo (gây táo bón khi ăn nhiều)'],ensure_ascii=False),70,25,130,'2026-05-15',16),
    (8,'Gạo lứt','hat','🌾',28000,'kg',111,2.6,23,0.9,1.8,json.dumps(['Nguyên cám','Vitamin B'],ensure_ascii=False),'Gạo lứt hữu cơ An Giang, giàu vitamin B, tốt cho người tiểu đường.',json.dumps(['🫘 Đậu xanh','🥦 Bông cải','🐟 Cá'],ensure_ascii=False),json.dumps([],ensure_ascii=False),90,30,180,'2026-08-30',20),
    (9,'Đậu xanh','hat','🫘',32000,'kg',347,23.9,62.6,1.2,16.3,json.dumps(['Protein','Chất xơ'],ensure_ascii=False),'Đậu xanh hữu cơ Đồng Nai, protein cao, tốt cho detox cơ thể.',json.dumps(['🌾 Gạo lứt','🫚 Dừa','🧅 Hành'],ensure_ascii=False),json.dumps(['🍊 Cam (cản trở hấp thụ protein)'],ensure_ascii=False),50,15,90,'2026-09-10',14),
    (10,'Ớt chuông','rau','🫑',25000,'kg',31,1.0,6.0,0.3,2.1,json.dumps(['Vitamin C','Antioxidant'],ensure_ascii=False),'Ớt chuông 3 màu Đà Lạt, giàu vitamin C gấp 3 lần cam, tươi giòn.',json.dumps(['🧄 Tỏi','🍅 Cà chua','🥕 Cà rốt'],ensure_ascii=False),json.dumps([],ensure_ascii=False),35,12,70,'2026-05-01',19),
    (11,'Bưởi','qua','🍊',20000,'quả',42,0.8,10.7,0.1,1.1,json.dumps(['Vitamin C','Kali'],ensure_ascii=False),'Bưởi da xanh Bến Tre ngọt thanh, giàu vitamin C, tốt cho tim mạch.',json.dumps(['🍯 Mật ong','🫐 Việt quất'],ensure_ascii=False),json.dumps(['💊 Thuốc (tương tác thuốc)'],ensure_ascii=False),25,8,60,'2026-05-04',12),
    (12,'Nấm rơm','rau','🍄',45000,'kg',22,3.3,3.3,0.3,1.0,json.dumps(['Protein','Vitamin D'],ensure_ascii=False),'Nấm rơm tươi miền Tây, thịt giòn, thơm ngon, giàu protein và vitamin D.',json.dumps(['🧄 Tỏi','🥦 Bông cải','🐓 Gà'],ensure_ascii=False),json.dumps(['🦐 Tôm (kết hợp không hợp)'],ensure_ascii=False),15,5,35,'2026-04-28',9),
]

# ===== DỮ LIỆU NHÀ CUNG CẤP – bổ sung thịt, cá, trứng, sữa =====
SUPPLIERS_SEED = [
    # Rau
    ('HTX Rau sạch Đà Lạt','rau','Lâm Đồng','Cạnh tranh','🌿',96),
    ('Nông trại Organic Hòa Bình','rau','Hòa Bình','Cao cấp','🥬',89),
    ('Công ty CP Thực phẩm xanh','rau','TP.HCM','Trung bình','🌱',82),
    # Quả
    ('Vựa trái cây Tiền Giang','qua','Tiền Giang','Cạnh tranh','🍎',95),
    ('HTX Trái cây Cần Thơ','qua','Cần Thơ','Trung bình','🥭',88),
    ('Agri Fruits Đồng Tháp','qua','Đồng Tháp','Cạnh tranh','🍊',84),
    # Hạt
    ('Gạo Trung An','hat','Cần Thơ','Cao cấp','🌾',97),
    ('HTX Nông nghiệp An Giang','hat','An Giang','Trung bình','🫘',91),
    ('Công ty Lúa Vàng Việt','hat','Long An','Cạnh tranh','🌻',85),
    # Củ
    ('Nông sản Sơn La','cu','Sơn La','Cạnh tranh','🥕',93),
    ('HTX Củ quả Lâm Đồng','cu','Lâm Đồng','Cao cấp','🍠',87),
    ('Vựa rau củ Hà Nội','cu','Hà Nội','Trung bình','🥔',80),
    # Thịt
    ('Công ty CP Việt Nam Food','thit','TP.HCM','Cao cấp','🥩',95),
    ('HTX Chăn nuôi Đồng Nai','thit','Đồng Nai','Cạnh tranh','🐖',90),
    ('Trang trại Mộc Châu Meat','thit','Sơn La','Trung bình','🐄',83),
    # Cá & hải sản
    ('Cảng cá Vũng Tàu Fresh','ca','Bà Rịa-Vũng Tàu','Cạnh tranh','🐟',94),
    ('Hải sản Kiên Giang','ca','Kiên Giang','Trung bình','🦐',88),
    ('Thuỷ sản Cà Mau xuất khẩu','ca','Cà Mau','Cao cấp','🦞',85),
    # Trứng
    ('Trại gà Ba Huân','trung','TP.HCM','Cao cấp','🥚',97),
    ('HTX Chăn nuôi Bình Dương','trung','Bình Dương','Trung bình','🐣',89),
    ('Trứng sạch Deli Farm','trung','Hà Nội','Cạnh tranh','🍳',82),
    # Sữa
    ('Vinamilk – Nhà máy Đà Lạt','sua','Lâm Đồng','Cao cấp','🥛',98),
    ('TH True Milk Nghệ An','sua','Nghệ An','Cao cấp','🐄',95),
    ('Mộc Châu Milk','sua','Sơn La','Trung bình','🧈',88),
]

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = db(); cur = conn.cursor()
        # ===== AUTO FIX DATABASE =====

    # thêm cột image nếu DB cũ chưa có
    try:
        cur.execute("ALTER TABLE products ADD COLUMN image TEXT DEFAULT ''")
        conn.commit()
        print("✅ Đã thêm cột image vào bảng products")
    except Exception:
        pass

    # thêm cột active nếu DB cũ chưa có
    try:
        cur.execute("ALTER TABLE products ADD COLUMN active INTEGER DEFAULT 1")
        conn.commit()
        print("✅ Đã thêm cột active")
    except Exception:
        pass

    # thêm cột discount vào orders nếu DB cũ chưa có
    try:
        cur.execute("ALTER TABLE orders ADD COLUMN discount INTEGER DEFAULT 0")
        conn.commit()
        print("✅ Đã thêm cột discount vào orders")
    except Exception:
        pass

    # thêm cột payment_method vào orders nếu DB cũ chưa có
    try:
        cur.execute("ALTER TABLE orders ADD COLUMN payment_method TEXT DEFAULT 'cod'")
        conn.commit()
        print("✅ Đã thêm cột payment_method vào orders")
    except Exception:
        pass
    cur.executescript('''
    PRAGMA foreign_keys = ON;
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fullname TEXT NOT NULL,
        username TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('admin','staff','customer')),
        phone TEXT DEFAULT '',
        address TEXT DEFAULT '',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS customer_profile(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        fullname TEXT NOT NULL,
        phone TEXT DEFAULT '',
        address TEXT DEFAULT '',
        email TEXT DEFAULT '',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(username) REFERENCES users(username)
    );
    CREATE TABLE IF NOT EXISTS login_history(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        role TEXT NOT NULL,
        status TEXT NOT NULL,
        ip_address TEXT DEFAULT '',
        login_time TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS products(
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        cat TEXT NOT NULL,
        emoji TEXT,
        image TEXT DEFAULT '',
        price INTEGER NOT NULL,
        unit TEXT NOT NULL,
        calories REAL DEFAULT 0,
        protein REAL DEFAULT 0,
        carbs REAL DEFAULT 0,
        fat REAL DEFAULT 0,
        fiber REAL DEFAULT 0,
        tags TEXT DEFAULT '[]',
        desc TEXT DEFAULT '',
        pairs TEXT DEFAULT '[]',
        avoid TEXT DEFAULT '[]',
        stock REAL DEFAULT 0,
        min_stock REAL DEFAULT 0,
        max_stock REAL DEFAULT 0,
        expireDate TEXT DEFAULT '',
        sales7d REAL DEFAULT 0,
        active INTEGER DEFAULT 1
    );
    CREATE TABLE IF NOT EXISTS suppliers(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        category TEXT NOT NULL,
        location TEXT,
        price_level TEXT,
        emoji TEXT,
        match_score INTEGER DEFAULT 80
    );
    CREATE TABLE IF NOT EXISTS orders(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        customer_name TEXT,
        total INTEGER NOT NULL,
        discount INTEGER DEFAULT 0,
        payment_method TEXT DEFAULT 'cod',
        status TEXT DEFAULT 'Đã đặt hàng',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS order_items(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        product_name TEXT NOT NULL,
        price INTEGER NOT NULL,
        quantity REAL NOT NULL,
        subtotal INTEGER NOT NULL,
        FOREIGN KEY(order_id) REFERENCES orders(id),
        FOREIGN KEY(product_id) REFERENCES products(id)
    );
    CREATE TABLE IF NOT EXISTS warehouse_logs(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER NOT NULL,
        action TEXT NOT NULL,
        quantity REAL NOT NULL,
        old_stock REAL NOT NULL,
        new_stock REAL NOT NULL,
        note TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(product_id) REFERENCES products(id)
    );
    CREATE TABLE IF NOT EXISTS product_images(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER NOT NULL,
        filename TEXT NOT NULL,
        url TEXT NOT NULL,
        is_primary INTEGER DEFAULT 0,
        uploaded_by TEXT DEFAULT '',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(product_id) REFERENCES products(id)
    );
    CREATE TABLE IF NOT EXISTS chat_history(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('user','assistant')),
        content TEXT NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    ''')

    if cur.execute('SELECT COUNT(*) FROM products').fetchone()[0] == 0:
        cur.executemany(
            'INSERT INTO products VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
            [(x + (1,)) for x in PRODUCTS_SEED]
        )
    if cur.execute('SELECT COUNT(*) FROM suppliers').fetchone()[0] == 0:
        cur.executemany(
            'INSERT INTO suppliers(name,category,location,price_level,emoji,match_score) VALUES (?,?,?,?,?,?)',
            SUPPLIERS_SEED
        )
    if cur.execute('SELECT COUNT(*) FROM users').fetchone()[0] == 0:
        users = [('Quản trị viên','admin','123456','admin')]
        cur.executemany(
            'INSERT INTO users(fullname,username,password_hash,role) VALUES (?,?,?,?)',
            [(n, u, generate_password_hash(p), r) for n, u, p, r in users]
        )
    conn.commit(); conn.close()

def product_to_dict(row):
    d = dict(row)
    d['tags']  = json.loads(d.get('tags')  or '[]')
    d['image'] = d.get('image') or ''
    d['pairs'] = json.loads(d.get('pairs') or '[]')
    d['avoid'] = json.loads(d.get('avoid') or '[]')
    d['stock'] = int(d['stock']) if float(d['stock']).is_integer() else d['stock']
    return d

# ===== STATIC =====
@app.route('/')
def index():
    return send_from_directory(BASE_DIR, 'index.html')

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# ===== PRODUCTS =====
@app.get('/api/products')
def get_products():
    conn = db()
    rows = conn.execute('SELECT * FROM products WHERE active=1 ORDER BY id').fetchall()
    conn.close()
    return jsonify([product_to_dict(r) for r in rows])

@app.get('/api/search-products')
def search_products():
    keyword    = request.args.get('keyword','').strip()
    cat        = request.args.get('cat','').strip()
    min_price  = request.args.get('min_price','').strip()
    max_price  = request.args.get('max_price','').strip()
    stock_status = request.args.get('stock_status','').strip()
    sql = 'SELECT * FROM products WHERE active=1'
    params = []
    if keyword:
        sql += ' AND (name LIKE ? OR desc LIKE ? OR tags LIKE ?)'
        kw = f'%{keyword}%'
        params.extend([kw, kw, kw])
    if cat:
        sql += ' AND cat=?'; params.append(cat)
    if min_price:
        sql += ' AND price>=?'; params.append(float(min_price))
    if max_price:
        sql += ' AND price<=?'; params.append(float(max_price))
    if stock_status == 'low':
        sql += ' AND stock<min_stock'
    elif stock_status == 'high':
        sql += ' AND stock>max_stock'
    elif stock_status == 'normal':
        sql += ' AND stock BETWEEN min_stock AND max_stock'
    sql += ' ORDER BY name ASC'
    conn = db(); rows = conn.execute(sql, params).fetchall(); conn.close()
    return jsonify([product_to_dict(r) for r in rows])

# ===== SUPPLIERS =====
@app.get('/api/suppliers')
def get_suppliers():
    conn = db()
    rows = conn.execute('SELECT * FROM suppliers ORDER BY match_score DESC').fetchall()
    conn.close()
    data = {}
    for r in rows:
        item = {
            'name': r['name'], 'loc': r['location'],
            'price': r['price_level'], 'emoji': r['emoji'], 'match': r['match_score']
        }
        data.setdefault(r['category'], []).append(item)
    return jsonify(data)

# ===== AUTH =====
@app.post('/api/register')
def register():
    data     = request.get_json(force=True)
    fullname = (data.get('fullname') or '').strip()
    username = (data.get('username') or '').strip()
    password = (data.get('password') or '').strip()
    phone    = (data.get('phone')    or '').strip()
    address  = (data.get('address')  or '').strip()
    email    = (data.get('email')    or '').strip()
    if not fullname or not username or not password:
        return jsonify(success=False, message='Vui lòng nhập đầy đủ họ tên, tài khoản và mật khẩu.')
    if len(username) < 4:
        return jsonify(success=False, message='Tên đăng nhập phải >= 4 ký tự.')
    if len(password) < 6:
        return jsonify(success=False, message='Mật khẩu phải >= 6 ký tự.')
    conn = db(); cur = conn.cursor()
    if cur.execute('SELECT id FROM users WHERE username=?', (username,)).fetchone():
        conn.close()
        return jsonify(success=False, message='Tên đăng nhập đã tồn tại.')
    try:
        cur.execute(
            "INSERT INTO users(fullname,username,password_hash,role,phone,address) VALUES(?,?,?,'customer',?,?)",
            (fullname, username, generate_password_hash(password), phone, address)
        )
        cur.execute(
            'INSERT INTO customer_profile(username,fullname,phone,address,email) VALUES(?,?,?,?,?)',
            (username, fullname, phone, address, email)
        )
        conn.commit(); conn.close()
        return jsonify(success=True, message='Đăng ký thành công!',
                       user={'username': username, 'fullname': fullname, 'role': 'customer'})
    except Exception as e:
        conn.rollback(); conn.close()
        return jsonify(success=False, message='Lỗi hệ thống: ' + str(e))

@app.post('/api/login')
def login():
    data       = request.get_json(force=True)
    username   = (data.get('username') or '').strip()
    password   = (data.get('password') or '').strip()
    ip_address = request.remote_addr or ''
    conn = db(); cur = conn.cursor()
    user = cur.execute('SELECT * FROM users WHERE username=?', (username,)).fetchone()
    if not user or not check_password_hash(user['password_hash'], password):
        cur.execute('INSERT INTO login_history(username,role,status,ip_address) VALUES(?,?,?,?)',
                    (username, user['role'] if user else 'unknown', 'failed', ip_address))
        conn.commit(); conn.close()
        return jsonify(success=False, message='Sai tài khoản hoặc mật khẩu.')
    cur.execute('INSERT INTO login_history(username,role,status,ip_address) VALUES(?,?,?,?)',
                (username, user['role'], 'success', ip_address))
    conn.commit(); conn.close()
    return jsonify(success=True, message='Đăng nhập thành công!',
                   user={'username': user['username'], 'name': user['fullname'], 'role': user['role']})

@app.get('/api/customers')
def get_customers():
    conn = db()
    rows = conn.execute('SELECT * FROM customer_profile ORDER BY id DESC').fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.get('/api/login-history')
def get_login_history():
    conn = db()
    rows = conn.execute('SELECT * FROM login_history ORDER BY id DESC LIMIT 100').fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

# ===== STAFF =====
@app.post('/api/admin/create-staff')
def create_staff():
    data           = request.get_json(force=True)
    admin_username = (data.get('admin_username') or '').strip()
    fullname       = (data.get('fullname') or '').strip()
    username       = (data.get('username') or '').strip()
    password       = (data.get('password') or '').strip()
    phone          = (data.get('phone')    or '').strip()
    address        = (data.get('address')  or '').strip()
    conn = db(); cur = conn.cursor()
    admin = cur.execute("SELECT * FROM users WHERE username=? AND role='admin'", (admin_username,)).fetchone()
    if not admin:
        conn.close()
        return jsonify(success=False, message='Chỉ Admin mới được tạo tài khoản nhân viên.')
    if not fullname or not username or not password:
        conn.close()
        return jsonify(success=False, message='Vui lòng nhập đầy đủ thông tin.')
    if len(password) < 6:
        conn.close()
        return jsonify(success=False, message='Mật khẩu phải có ít nhất 6 ký tự.')
    try:
        cur.execute(
            "INSERT INTO users(fullname,username,password_hash,role,phone,address) VALUES(?,?,?,'staff',?,?)",
            (fullname, username, generate_password_hash(password), phone, address)
        )
        conn.commit(); conn.close()
        return jsonify(success=True, message='Tạo tài khoản nhân viên thành công!')
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify(success=False, message='Tên đăng nhập nhân viên đã tồn tại.')

@app.get('/api/staff')
def get_staff():
    conn = db()
    rows = conn.execute(
        "SELECT id,fullname,username,phone,address,created_at FROM users WHERE role='staff' ORDER BY id DESC"
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.put('/api/admin/staff/<int:staff_id>')
def update_staff(staff_id):
    data           = request.get_json(force=True)
    admin_username = (data.get('admin_username') or '').strip()
    conn = db(); cur = conn.cursor()
    admin = cur.execute("SELECT * FROM users WHERE username=? AND role='admin'", (admin_username,)).fetchone()
    if not admin:
        conn.close()
        return jsonify(success=False, message='Chỉ Admin mới được sửa thông tin nhân viên.')
    staff = cur.execute("SELECT * FROM users WHERE id=? AND role='staff'", (staff_id,)).fetchone()
    if not staff:
        conn.close()
        return jsonify(success=False, message='Không tìm thấy nhân viên.')
    fullname = (data.get('fullname') or staff['fullname']).strip()
    phone    = (data.get('phone')    or staff['phone'] or '').strip()
    address  = (data.get('address')  or staff['address'] or '').strip()
    password = (data.get('password') or '').strip()
    if password:
        if len(password) < 6:
            conn.close()
            return jsonify(success=False, message='Mật khẩu phải có ít nhất 6 ký tự.')
        cur.execute("UPDATE users SET fullname=?,phone=?,address=?,password_hash=? WHERE id=?",
                    (fullname, phone, address, generate_password_hash(password), staff_id))
    else:
        cur.execute("UPDATE users SET fullname=?,phone=?,address=? WHERE id=?",
                    (fullname, phone, address, staff_id))
    conn.commit(); conn.close()
    return jsonify(success=True, message='Cập nhật thông tin nhân viên thành công!')

@app.delete('/api/admin/staff/<int:staff_id>')
def delete_staff(staff_id):
    data           = request.get_json(force=True)
    admin_username = (data.get('admin_username') or '').strip()
    conn = db(); cur = conn.cursor()
    admin = cur.execute("SELECT * FROM users WHERE username=? AND role='admin'", (admin_username,)).fetchone()
    if not admin:
        conn.close()
        return jsonify(success=False, message='Chỉ Admin mới được xóa tài khoản nhân viên.')
    staff = cur.execute("SELECT * FROM users WHERE id=? AND role='staff'", (staff_id,)).fetchone()
    if not staff:
        conn.close()
        return jsonify(success=False, message='Không tìm thấy nhân viên.')
    cur.execute("DELETE FROM users WHERE id=?", (staff_id,))
    conn.commit(); conn.close()
    return jsonify(success=True, message=f'Đã xóa tài khoản nhân viên "{staff["fullname"]}"!')

@app.delete('/api/admin/customers/<int:customer_id>')
def delete_customer(customer_id):
    data           = request.get_json(force=True)
    admin_username = (data.get('admin_username') or '').strip()
    conn = db(); cur = conn.cursor()
    admin = cur.execute("SELECT * FROM users WHERE username=? AND role='admin'", (admin_username,)).fetchone()
    if not admin:
        conn.close()
        return jsonify(success=False, message='Chỉ Admin mới được xóa tài khoản khách hàng.')
    customer = cur.execute("SELECT * FROM users WHERE id=? AND role='customer'", (customer_id,)).fetchone()
    if not customer:
        conn.close()
        return jsonify(success=False, message='Không tìm thấy khách hàng.')
    cur.execute("DELETE FROM customer_profile WHERE username=?", (customer['username'],))
    cur.execute("DELETE FROM users WHERE id=?", (customer_id,))
    conn.commit(); conn.close()
    return jsonify(success=True, message=f'Đã xóa tài khoản khách hàng "{customer["fullname"]}"!')

# ===== INVOICE EXPORT (Word) =====
@app.get('/api/admin/orders/<int:order_id>/export-invoice')
def export_invoice(order_id):
    """Xuất hóa đơn đơn hàng ra file Word, tự tạo folder và lưu vào máy server."""
    import subprocess, tempfile, sys
    conn = db()
    order = conn.execute('SELECT * FROM orders WHERE id=?', (order_id,)).fetchone()
    if not order:
        conn.close()
        return jsonify(success=False, message='Không tìm thấy đơn hàng')
    items = conn.execute('SELECT * FROM order_items WHERE order_id=?', (order_id,)).fetchall()
    conn.close()

    # Tạo folder hóa đơn nếu chưa có
    invoice_dir = BASE_DIR / 'hoa_don'
    invoice_dir.mkdir(exist_ok=True)

    date_str = order['created_at'][:10] if order['created_at'] else datetime.now().strftime('%Y-%m-%d')
    filename = f"HoaDon_{order_id}_{date_str.replace('-','')}.docx"
    filepath = invoice_dir / filename

    # Tạo file Word bằng python-docx
    try:
        from docx import Document
        from docx.shared import Pt, Cm, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.enum.table import WD_ALIGN_VERTICAL

        doc = Document()

        # Căn lề trang
        section = doc.sections[0]
        section.top_margin    = Cm(2)
        section.bottom_margin = Cm(2)
        section.left_margin   = Cm(2.5)
        section.right_margin  = Cm(2.5)

        # Tiêu đề cửa hàng
        title = doc.add_paragraph()
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = title.add_run('🌾 THỰC PHẨM VIỆT')
        run.bold = True
        run.font.size = Pt(20)
        run.font.color.rgb = RGBColor(0x1a, 0x3c, 0x1f)

        sub = doc.add_paragraph('Tươi sạch mỗi ngày – Chất lượng từ ruộng đến bàn')
        sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
        sub.runs[0].font.size = Pt(11)
        sub.runs[0].font.color.rgb = RGBColor(0x4a, 0x4a, 0x4a)

        # Đường kẻ
        sep = doc.add_paragraph('─' * 60)
        sep.alignment = WD_ALIGN_PARAGRAPH.CENTER
        sep.runs[0].font.size = Pt(9)
        sep.runs[0].font.color.rgb = RGBColor(0x2d, 0x6a, 0x35)

        # Tiêu đề hóa đơn
        inv_title = doc.add_paragraph()
        inv_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r2 = inv_title.add_run(f'HÓA ĐƠN BÁN HÀNG  –  ĐƠN #{order_id}')
        r2.bold = True
        r2.font.size = Pt(15)
        r2.font.color.rgb = RGBColor(0x2d, 0x6a, 0x35)

        doc.add_paragraph()  # khoảng trắng

        # Thông tin đơn hàng
        info_table = doc.add_table(rows=2, cols=2)
        info_table.style = 'Table Grid'
        cells = info_table.rows[0].cells
        cells[0].text = f"Khách hàng: {order['customer_name'] or order['username']}"
        cells[1].text = f"Ngày đặt: {date_str}"
        cells = info_table.rows[1].cells
        cells[0].text = f"Tài khoản: {order['username']}"
        cells[1].text = f"Trạng thái: {order['status'] or 'Đã đặt hàng'}"
        for row in info_table.rows:
            for cell in row.cells:
                cell.paragraphs[0].runs[0].font.size = Pt(11)

        doc.add_paragraph()

        # Bảng sản phẩm
        headers = ['STT', 'Sản phẩm', 'Đơn giá (₫)', 'SL', 'Thành tiền (₫)']
        table = doc.add_table(rows=1, cols=5)
        table.style = 'Table Grid'
        hdr_cells = table.rows[0].cells
        for i, h in enumerate(headers):
            hdr_cells[i].text = h
            run = hdr_cells[i].paragraphs[0].runs[0]
            run.bold = True
            run.font.size = Pt(11)
            run.font.color.rgb = RGBColor(0xff, 0xff, 0xff)
            from docx.oxml.ns import qn
            from docx.oxml import OxmlElement
            shading = OxmlElement('w:shd')
            shading.set(qn('w:fill'), '2d6a35')
            shading.set(qn('w:color'), 'auto')
            shading.set(qn('w:val'), 'clear')
            hdr_cells[i].paragraphs[0]._element.get_or_add_pPr().append(shading)

        for idx, item in enumerate(items, 1):
            row_cells = table.add_row().cells
            row_cells[0].text = str(idx)
            row_cells[1].text = item['product_name']
            row_cells[2].text = f"{item['price']:,}"
            row_cells[3].text = str(item['quantity'])
            row_cells[4].text = f"{item['subtotal']:,}"
            for cell in row_cells:
                cell.paragraphs[0].runs[0].font.size = Pt(11)

        doc.add_paragraph()

        # Tổng tiền
        total_para = doc.add_paragraph()
        total_para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        tr = total_para.add_run(f'TỔNG CỘNG:  {order["total"]:,} ₫')
        tr.bold = True
        tr.font.size = Pt(14)
        tr.font.color.rgb = RGBColor(0x2d, 0x6a, 0x35)

        # Footer
        doc.add_paragraph()
        footer_para = doc.add_paragraph('Cảm ơn quý khách đã mua hàng tại Thực Phẩm Việt!')
        footer_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        footer_para.runs[0].font.size = Pt(11)
        footer_para.runs[0].italic = True

        doc.save(str(filepath))

        from flask import send_file
        return send_file(
            str(filepath),
            as_attachment=True,
            download_name=filename,
            mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
        )

    except ImportError:
        # Nếu chưa cài python-docx, tạo file text đơn giản
        import io
        content = f"""HÓA ĐƠN BÁN HÀNG – ĐƠN #{order_id}
Thực Phẩm Việt – Tươi sạch mỗi ngày
==========================================
Khách hàng: {order['customer_name'] or order['username']}
Tài khoản:  {order['username']}
Ngày đặt:   {date_str}
Trạng thái: {order['status'] or 'Đã đặt hàng'}
==========================================
STT | Sản phẩm         | Đơn giá    | SL | Thành tiền
"""
        for idx, item in enumerate(items, 1):
            content += f"{idx:3} | {item['product_name']:<18} | {item['price']:>10,} | {item['quantity']:>2} | {item['subtotal']:>10,}\n"
        content += f"==========================================\nTỔNG CỘNG: {order['total']:,} ₫\n"

        txt_path = invoice_dir / f"HoaDon_{order_id}_{date_str.replace('-','')}.txt"
        txt_path.write_text(content, encoding='utf-8')

        from flask import send_file
        return send_file(str(txt_path), as_attachment=True,
                         download_name=txt_path.name, mimetype='text/plain')

# ===== PRODUCTS CRUD =====
@app.post('/api/admin/add-product')
def add_product():
    data      = request.get_json(force=True)
    requester = (data.get('username') or '').strip()
    conn = db(); cur = conn.cursor()
    user = cur.execute("SELECT role FROM users WHERE username=?", (requester,)).fetchone()
    if not user or user['role'] not in ('admin','staff'):
        conn.close()
        return jsonify(success=False, message='Chỉ Admin hoặc Nhân viên mới được thêm sản phẩm.')
    name      = (data.get('name')  or '').strip()
    cat       = (data.get('cat')   or '').strip()
    emoji     = (data.get('emoji') or '🛒').strip()
    image     = (data.get('image') or '').strip()
    price     = int(data.get('price') or 0)
    unit      = (data.get('unit')  or 'kg').strip()
    desc      = (data.get('desc')  or '').strip()
    stock     = float(data.get('stock')     or 0)
    min_stock = float(data.get('min_stock') or 0)
    max_stock = float(data.get('max_stock') or 0)
    expire    = (data.get('expireDate') or '').strip()
    calories  = float(data.get('calories') or 0)
    protein   = float(data.get('protein')  or 0)
    carbs     = float(data.get('carbs')    or 0)
    fat       = float(data.get('fat')      or 0)
    fiber     = float(data.get('fiber')    or 0)
    tags      = json.dumps(data.get('tags') or [], ensure_ascii=False)
    if not name or not cat or price <= 0:
        conn.close()
        return jsonify(success=False, message='Vui lòng nhập tên, danh mục và giá sản phẩm.')
    try:
        cur.execute('''
            INSERT INTO products(name,cat,emoji,image,price,unit,calories,protein,carbs,fat,fiber,
                tags,desc,pairs,avoid,stock,min_stock,max_stock,expireDate,sales7d,active)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        ''', (name,cat,emoji,image,price,unit,calories,protein,carbs,fat,fiber,
              tags,desc,'[]','[]',stock,min_stock,max_stock,expire,0,1))
        new_id = cur.lastrowid
        conn.commit(); conn.close()
        return jsonify(success=True, message=f'Đã đăng sản phẩm "{name}" lên sàn thành công!', product_id=new_id)
    except Exception as e:
        conn.rollback(); conn.close()
        return jsonify(success=False, message='Lỗi thêm sản phẩm: ' + str(e))

# ===== SỬA SẢN PHẨM =====
@app.put('/api/admin/products/<int:product_id>')
def update_product(product_id):
    data      = request.get_json(force=True)
    requester = (data.get('username') or '').strip()
    conn = db(); cur = conn.cursor()
    user = cur.execute("SELECT role FROM users WHERE username=?", (requester,)).fetchone()
    if not user or user['role'] not in ('admin','staff'):
        conn.close()
        return jsonify(success=False, message='Chỉ Admin hoặc Nhân viên mới được sửa sản phẩm.')
    product = cur.execute("SELECT * FROM products WHERE id=? AND active=1", (product_id,)).fetchone()
    if not product:
        conn.close()
        return jsonify(success=False, message='Không tìm thấy sản phẩm.')
    name      = (data.get('name')  or product['name']).strip()
    cat       = (data.get('cat')   or product['cat']).strip()
    emoji     = (data.get('emoji') or product['emoji'] or '🛒').strip()
    unit      = (data.get('unit')  or product['unit'] or 'kg').strip()
    price     = int(data.get('price') or product['price'])
    desc      = (data.get('desc')  or product['desc'] or '').strip()
    stock     = float(data.get('stock')     if data.get('stock') is not None else product['stock'])
    min_stock = float(data.get('min_stock') if data.get('min_stock') is not None else product['min_stock'])
    max_stock = float(data.get('max_stock') if data.get('max_stock') is not None else product['max_stock'])
    expire    = (data.get('expireDate') or product['expireDate'] or '').strip()
    calories  = float(data.get('calories') if data.get('calories') is not None else product['calories'])
    protein   = float(data.get('protein')  if data.get('protein')  is not None else product['protein'])
    carbs     = float(data.get('carbs')    if data.get('carbs')    is not None else product['carbs'])
    fat       = float(data.get('fat')      if data.get('fat')      is not None else product['fat'])
    fiber     = float(data.get('fiber')    if data.get('fiber')    is not None else product['fiber'])
    tags      = json.dumps(data.get('tags') or json.loads(product['tags'] or '[]'), ensure_ascii=False)
    if not name or price <= 0:
        conn.close()
        return jsonify(success=False, message='Tên sản phẩm và giá không được để trống.')
    try:
        cur.execute('''
            UPDATE products SET name=?,cat=?,emoji=?,unit=?,price=?,desc=?,
            stock=?,min_stock=?,max_stock=?,expireDate=?,calories=?,protein=?,
            carbs=?,fat=?,fiber=?,tags=? WHERE id=?
        ''', (name,cat,emoji,unit,price,desc,stock,min_stock,max_stock,
              expire,calories,protein,carbs,fat,fiber,tags,product_id))
        conn.commit(); conn.close()
        return jsonify(success=True, message=f'Đã cập nhật sản phẩm "{name}" thành công!')
    except Exception as e:
        conn.rollback(); conn.close()
        return jsonify(success=False, message='Lỗi cập nhật: ' + str(e))


@app.post('/api/warehouse')
def warehouse_action():
    data       = request.get_json(force=True)
    product_id = int(data.get('product_id') or 0)
    action     = (data.get('action') or '').strip()        # 'in' hoặc 'out'
    quantity   = float(data.get('quantity') or 0)
    note       = (data.get('note') or '').strip()
    if not product_id or action not in ('in','out') or quantity <= 0:
        return jsonify(success=False, message='Dữ liệu không hợp lệ.')
    conn = db(); cur = conn.cursor()
    product = cur.execute('SELECT * FROM products WHERE id=? AND active=1', (product_id,)).fetchone()
    if not product:
        conn.close()
        return jsonify(success=False, message='Không tìm thấy sản phẩm.')
    old_stock = float(product['stock'])
    p_name    = product['name']
    p_unit    = product['unit']
    min_s     = float(product['min_stock'])
    max_s     = float(product['max_stock'])
    if action == 'in':
        new_stock = old_stock + quantity
        if new_stock > max_s:
            surplus = new_stock - max_s
            conn.close()
            return jsonify(success=False,
                message=f'🚨 THỪA KHO! Nhập {quantity} {p_unit} → tồn sẽ là {new_stock} {p_unit}, '
                        f'vượt mức tối đa {max_s} {p_unit}. Dư thừa: +{surplus} {p_unit}.')
        msg = f'✅ Nhập thành công! Tồn kho: {new_stock} {p_unit}'
        if new_stock < min_s:
            msg += f' (vẫn dưới tối thiểu {min_s}, cần nhập thêm {min_s-new_stock} {p_unit})'
    else:
        if quantity > old_stock:
            shortage = quantity - old_stock
            conn.close()
            return jsonify(success=False,
                message=f'🚨 THIẾU HÀNG! Yêu cầu xuất {quantity} {p_unit} nhưng chỉ còn {old_stock} {p_unit}. '
                        f'Thiếu: {shortage} {p_unit}.')
        new_stock = old_stock - quantity
        msg = f'✅ Xuất thành công! Tồn kho còn: {new_stock} {p_unit}'
        if new_stock < min_s:
            msg += f' ⚠️ Dưới mức tối thiểu! Cần nhập thêm.'
    cur.execute('UPDATE products SET stock=? WHERE id=?', (new_stock, product_id))
    cur.execute(
        'INSERT INTO warehouse_logs(product_id,action,quantity,old_stock,new_stock,note) VALUES(?,?,?,?,?,?)',
        (product_id, action, quantity, old_stock, new_stock, note or f'{"Nhập" if action=="in" else "Xuất"} kho thủ công')
    )
    conn.commit(); conn.close()
    return jsonify(success=True, message=msg, new_stock=new_stock)

# ===== ORDERS / CHECKOUT =====
@app.post('/api/checkout')
def checkout():
    data          = request.get_json(force=True)
    cart          = data.get('cart') or {}
    user          = data.get('user') or {}
    username      = user.get('username', 'guest')
    customer_name = user.get('name') or user.get('fullname') or username
    if not cart:
        return jsonify(success=False, message='Giỏ hàng đang trống.')
    conn = db(); cur = conn.cursor()
    try:
        total = 0; order_items = []
        for product_id, quantity in cart.items():
            product_id = int(product_id); quantity = float(quantity)
            product = cur.execute('SELECT * FROM products WHERE id=? AND active=1', (product_id,)).fetchone()
            if not product:
                conn.close()
                return jsonify(success=False, message='Sản phẩm không tồn tại.')
            if product['stock'] < quantity:
                conn.close()
                return jsonify(success=False, message=f"Sản phẩm {product['name']} không đủ tồn kho.")
            subtotal = int(product['price'] * quantity)
            total += subtotal
            order_items.append((product, quantity, subtotal))
        cur.execute('INSERT INTO orders(username,customer_name,total,discount,payment_method) VALUES(?,?,?,?,?)',
                    (username, customer_name, total,
                     int(data.get('discount', 0)),
                     data.get('payment_method', 'cod')))
        order_id = cur.lastrowid
        for product, quantity, subtotal in order_items:
            old_stock = float(product['stock'])
            new_stock = old_stock - quantity
            cur.execute(
                'INSERT INTO order_items(order_id,product_id,product_name,price,quantity,subtotal) VALUES(?,?,?,?,?,?)',
                (order_id, product['id'], product['name'], product['price'], quantity, subtotal)
            )
            cur.execute('UPDATE products SET stock=? WHERE id=?', (new_stock, product['id']))
            cur.execute(
                'INSERT INTO warehouse_logs(product_id,action,quantity,old_stock,new_stock,note) VALUES(?,?,?,?,?,?)',
                (product['id'], 'out', quantity, old_stock, new_stock, f'Xuất kho theo đơn hàng #{order_id}')
            )
        conn.commit(); conn.close()
        return jsonify(success=True, message=f'Đặt hàng thành công! Mã đơn hàng #{order_id}.',
                       order_id=order_id, total=total)
    except Exception as e:
        conn.rollback(); conn.close()
        return jsonify(success=False, message='Lỗi đặt hàng: ' + str(e))

# ===== REVENUE REPORT =====
@app.get('/api/revenue-report')
def revenue_report():
    conn = db()
    total = conn.execute('SELECT COALESCE(SUM(total),0) AS total_revenue FROM orders').fetchone()
    by_day = conn.execute('''
        SELECT DATE(created_at) AS order_date, COUNT(*) AS total_orders, SUM(total) AS revenue
        FROM orders GROUP BY DATE(created_at) ORDER BY order_date DESC
    ''').fetchall()
    best_products = conn.execute('''
        SELECT product_name, SUM(quantity) AS total_quantity, SUM(subtotal) AS total_money
        FROM order_items GROUP BY product_id,product_name ORDER BY total_quantity DESC LIMIT 10
    ''').fetchall()
    conn.close()
    return jsonify({
        'total_revenue': total['total_revenue'],
        'revenue_by_day': [dict(r) for r in by_day],
        'best_products':  [dict(r) for r in best_products]
    })

# ===== IMAGE UPLOAD =====
@app.post('/api/upload-image')
def upload_image():
    if 'file' not in request.files:
        return jsonify(success=False, message='Không có file')
    file = request.files['file']
    if file.filename == '':
        return jsonify(success=False, message='Chưa chọn file')
    allowed_ext = {'jpg','jpeg','png','webp','gif'}
    ext = file.filename.rsplit('.',1)[-1].lower() if '.' in file.filename else ''
    if ext not in allowed_ext:
        return jsonify(success=False, message='Chỉ hỗ trợ JPG, PNG, WebP, GIF')
    filename  = secure_filename(file.filename)
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    filename  = f"{timestamp}_{filename}"
    filepath  = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)
    url        = f"/uploads/{filename}"
    product_id = request.form.get('product_id','').strip()
    is_primary = request.form.get('is_primary','0').strip()
    uploaded_by = request.form.get('uploaded_by','').strip()
    if product_id:
        try:
            product_id = int(product_id)
            conn = db(); cur = conn.cursor()
            product = cur.execute('SELECT id FROM products WHERE id=?', (product_id,)).fetchone()
            if product:
                if is_primary == '1':
                    cur.execute('UPDATE product_images SET is_primary=0 WHERE product_id=?', (product_id,))
                    cur.execute('UPDATE products SET image=? WHERE id=?', (url, product_id))
                cur.execute(
                    'INSERT INTO product_images(product_id,filename,url,is_primary,uploaded_by) VALUES(?,?,?,?,?)',
                    (product_id, filename, url, 1 if is_primary=='1' else 0, uploaded_by)
                )
                count = cur.execute('SELECT COUNT(*) FROM product_images WHERE product_id=?', (product_id,)).fetchone()[0]
                if count == 1:
                    cur.execute('UPDATE product_images SET is_primary=1 WHERE product_id=? AND url=?', (product_id, url))
                    cur.execute('UPDATE products SET image=? WHERE id=?', (url, product_id))
                conn.commit()
            conn.close()
        except Exception:
            pass
    return jsonify(success=True, url=url, filename=filename)

# ===== AI IMAGE RECOGNITION =====
@app.post('/api/recognize-image')
def recognize_image():
    """Nhận diện nông sản (bao gồm thịt, cá, trứng, sữa) bằng Groq Vision AI."""
    data = request.get_json()
    if not data or 'image' not in data:
        return jsonify(success=False, message='Thiếu dữ liệu ảnh')

    raw = data['image']
    if ',' in raw:
        media_type_part, b64 = raw.split(',', 1)
        media_type = media_type_part.split(':')[1].split(';')[0] if ':' in media_type_part else 'image/jpeg'
        image_url = raw
    else:
        media_type = 'image/jpeg'
        image_url  = f'data:{media_type};base64,{raw}'

    prompt = """Bạn là chuyên gia nhận diện nông sản và thực phẩm Việt Nam.
Hãy phân tích ảnh và trả về JSON với cấu trúc sau (KHÔNG có markdown, chỉ JSON thuần):
{
  "name": "Tên sản phẩm tiếng Việt",
  "category": "rau|qua|hat|cu|thit|ca|trung|sua",
  "confidence": 85,
  "description": "Mô tả ngắn về chất lượng, độ tươi, gợi ý bảo quản hoặc sử dụng (1-2 câu)",
  "freshness": "Tươi|Khá tươi|Cần bán sớm",
  "storage_tip": "Mẹo bảo quản ngắn gọn"
}

Quy tắc cho trường category:
- rau:  rau lá, rau xanh, cải, xà lách, mồng tơi, rau muống, nấm...
- qua:  trái cây như xoài, chuối, bơ, cam, dứa, ổi, bưởi...
- hat:  ngũ cốc, hạt như gạo, đậu, ngô, hạt sen...
- cu:   củ như cà rốt, khoai, củ cải, gừng, tỏi...
- thit: thịt bò, thịt lợn, thịt gà, thịt vịt, nội tạng...
- ca:   cá, tôm, cua, mực, hải sản các loại...
- trung: trứng gà, trứng vịt, trứng cút...
- sua:  sữa tươi, sữa hộp, phô mai, bơ, sữa chua...

Nếu không phải thực phẩm/nông sản, trả về category là "other" và name là "Không phải nông sản".
CHỈ trả về JSON, không giải thích thêm."""

    try:
        # Sử dụng GROQ_API_KEY đã nhúng sẵn ở đầu file
        api_key = GROQ_API_KEY or os.environ.get('GROQ_API_KEY', '')
        client  = Groq(api_key=api_key)
        response = client.chat.completions.create(
            model='meta-llama/llama-4-scout-17b-16e-instruct',
            messages=[{
                'role': 'user',
                'content': [
                    {'type': 'image_url', 'image_url': {'url': image_url}},
                    {'type': 'text',      'text': prompt}
                ]
            }],
            max_tokens=400,
        )
        raw_text = response.choices[0].message.content.strip()
        if '```' in raw_text:
            raw_text = raw_text.split('```')[1]
            if raw_text.startswith('json'):
                raw_text = raw_text[4:]
        result = json.loads(raw_text.strip())
        return jsonify(success=True, result=result)
    except json.JSONDecodeError:
        return jsonify(success=False, message='AI trả về dữ liệu không hợp lệ')
    except Exception as e:
        return jsonify(success=False, message=f'Lỗi AI: {str(e)}')

# ===== PRODUCT IMAGES =====
@app.get('/api/products/<int:product_id>/images')
def get_product_images(product_id):
    conn = db()
    rows = conn.execute(
        'SELECT * FROM product_images WHERE product_id=? ORDER BY is_primary DESC, id ASC',
        (product_id,)
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.post('/api/products/<int:product_id>/images/set-primary')
def set_primary_image(product_id):
    data     = request.get_json(force=True)
    image_id = data.get('image_id')
    if not image_id:
        return jsonify(success=False, message='Thiếu image_id')
    conn = db(); cur = conn.cursor()
    img = cur.execute('SELECT * FROM product_images WHERE id=? AND product_id=?', (image_id, product_id)).fetchone()
    if not img:
        conn.close()
        return jsonify(success=False, message='Không tìm thấy ảnh')
    cur.execute('UPDATE product_images SET is_primary=0 WHERE product_id=?', (product_id,))
    cur.execute('UPDATE product_images SET is_primary=1 WHERE id=?', (image_id,))
    cur.execute('UPDATE products SET image=? WHERE id=?', (img['url'], product_id))
    conn.commit(); conn.close()
    return jsonify(success=True, message='Đã đặt ảnh chính thành công!')

@app.delete('/api/products/<int:product_id>/images/<int:image_id>')
def delete_product_image(product_id, image_id):
    conn = db(); cur = conn.cursor()
    img = cur.execute('SELECT * FROM product_images WHERE id=? AND product_id=?', (image_id, product_id)).fetchone()
    if not img:
        conn.close()
        return jsonify(success=False, message='Không tìm thấy ảnh')
    try:
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], img['filename'])
        if os.path.exists(filepath):
            os.remove(filepath)
    except Exception:
        pass
    cur.execute('DELETE FROM product_images WHERE id=?', (image_id,))
    if img['is_primary']:
        next_img = cur.execute(
            'SELECT * FROM product_images WHERE product_id=? ORDER BY id ASC LIMIT 1', (product_id,)
        ).fetchone()
        if next_img:
            cur.execute('UPDATE product_images SET is_primary=1 WHERE id=?', (next_img['id'],))
            cur.execute('UPDATE products SET image=? WHERE id=?', (next_img['url'], product_id))
        else:
            cur.execute("UPDATE products SET image='' WHERE id=?", (product_id,))
    conn.commit(); conn.close()
    return jsonify(success=True, message='Đã xóa ảnh!')

# ===== RECIPE AI – TƯ VẤN CHẾ BIẾN & DINH DƯỠNG THEO GIỎ HÀNG =====
@app.post('/api/recipe-ai')
def recipe_ai():
    """Tư vấn chế biến + dinh dưỡng dùng Groq AI."""
    data = request.get_json()
    if not data:
        return jsonify(success=False, message='Thiếu dữ liệu')

    cart_items   = data.get('cart_items', [])   # [{name, emoji, calories, protein, carbs, fat, fiber, pairs, avoid, cat}]
    bmi_info     = data.get('bmi_info', {})      # {bmi, diet, dailyCal}
    empty_cart   = len(cart_items) == 0

    # Lấy danh sách sản phẩm trong kho để AI tham khảo gợi ý thêm
    conn = db()
    products = conn.execute(
        'SELECT name, emoji, cat, price, unit, calories, protein, carbs, fat, fiber, tags, pairs, avoid FROM products WHERE active=1 ORDER BY id'
    ).fetchall()
    conn.close()
    store_list = ', '.join([f"{p['emoji']}{p['name']}" for p in products])

    if empty_cart:
        # Giỏ hàng trống – tư vấn dựa trên BMI
        bmi_val  = bmi_info.get('bmi', 0)
        diet     = bmi_info.get('diet', 'maintain')
        daily    = bmi_info.get('dailyCal', 2000)
        diet_label = {'maintain':'duy trì cân nặng','lose':'giảm cân','gain':'tăng cân'}.get(diet,'duy trì')
        bmi_label  = 'Thiếu cân' if bmi_val < 18.5 else ('Bình thường' if bmi_val < 23 else ('Thừa cân' if bmi_val < 27.5 else 'Béo phì'))

        system_prompt = f"""Bạn là chuyên gia dinh dưỡng AI của cửa hàng Thực Phẩm Việt.
Khách hàng có BMI = {bmi_val:.1f} ({bmi_label}), mục tiêu: {diet_label}, nhu cầu calo: {daily} kcal/ngày.

SẢN PHẨM ĐANG CÓ TRONG CỬA HÀNG: {store_list}

Hãy tư vấn ngắn gọn (tối đa 180 từ, tiếng Việt) theo cấu trúc:
1. **🥗 Nên ăn:** Liệt kê 3-4 sản phẩm từ cửa hàng phù hợp mục tiêu, kèm lý do ngắn gọn
2. **🚫 Nên hạn chế:** 2-3 loại thực phẩm không nên ăn nhiều
3. **💡 Gợi ý bữa ăn:** 1 bữa ăn mẫu đơn giản phù hợp

Chỉ gợi ý sản phẩm có trong danh sách cửa hàng. Không bịa thêm sản phẩm."""

        user_msg = f"Tôi có BMI {bmi_val:.1f}, muốn {diet_label}. Hãy tư vấn chế độ ăn phù hợp với sản phẩm của cửa hàng."

    else:
        # Có giỏ hàng – phân tích giỏ hàng + tư vấn chế biến
        cart_desc = []
        pairs_all = []
        avoid_all = []
        for item in cart_items:
            cart_desc.append(f"{item.get('emoji','')} {item.get('name','')} ({item.get('calories',0)} kcal, protein {item.get('protein',0)}g)")
            pairs_all.extend(item.get('pairs', []))
            avoid_all.extend(item.get('avoid', []))
        cart_text  = '\n'.join(cart_desc)
        pairs_text = ', '.join(list(set(pairs_all))[:4]) if pairs_all else 'không có'
        avoid_text = ', '.join(list(set(avoid_all))[:4]) if avoid_all else 'không có'

        bmi_context = ''
        if bmi_info.get('bmi'):
            bmi_val = bmi_info['bmi']
            diet    = bmi_info.get('diet','maintain')
            diet_label = {'maintain':'duy trì','lose':'giảm cân','gain':'tăng cân'}.get(diet,'duy trì')
            bmi_context = f"\nKhách hàng có BMI {bmi_val:.1f}, mục tiêu {diet_label}."

        system_prompt = f"""Bạn là chuyên gia dinh dưỡng AI của cửa hàng Thực Phẩm Việt.{bmi_context}

GIỎ HÀNG HIỆN TẠI:
{cart_text}

THÔNG TIN KẾT HỢP:
- Nên kết hợp thêm: {pairs_text}
- Tránh kết hợp với: {avoid_text}

SẢN PHẨM ĐANG CÓ TRONG CỬA HÀNG: {store_list}

Hãy tư vấn ngắn gọn (tối đa 200 từ, tiếng Việt) theo cấu trúc:
1. **🍲 Món ngon gợi ý:** 2 món có thể nấu từ giỏ hàng, hướng dẫn cực ngắn
2. **✅ Nên kết hợp thêm:** Sản phẩm từ cửa hàng giúp bữa ăn ngon/bổ hơn
3. **🚫 Không nên kết hợp:** Cảnh báo thực phẩm kiêng kỵ (nếu có)
4. **💪 Nhận xét dinh dưỡng:** 1 câu nhận xét về giỏ hàng

Chỉ gợi ý sản phẩm CÓ trong danh sách cửa hàng."""

        user_msg = f"Phân tích giỏ hàng của tôi và tư vấn cách chế biến, kết hợp dinh dưỡng tốt nhất."

    try:
        api_key = GROQ_API_KEY or os.environ.get('GROQ_API_KEY', '')
        client  = Groq(api_key=api_key)
        response = client.chat.completions.create(
            model='meta-llama/llama-4-scout-17b-16e-instruct',
            messages=[
                {'role': 'system', 'content': system_prompt},
                {'role': 'user',   'content': user_msg}
            ],
            max_tokens=500,
            temperature=0.65,
        )
        reply = response.choices[0].message.content.strip()
        return jsonify(success=True, reply=reply)
    except Exception as e:
        return jsonify(success=False, message=f'Lỗi AI: {str(e)}')


# ===== CHATBOX AI TƯ VẤN DINH DƯỠNG =====
@app.post('/api/chat')
def chat_nutrition():
    """Chatbot tư vấn dinh dưỡng – gợi ý sản phẩm có trong cửa hàng."""
    data = request.get_json()
    if not data or 'message' not in data:
        return jsonify(success=False, message='Thiếu nội dung tin nhắn')

    user_message = data['message'].strip()
    history = data.get('history', [])  # [{role, content}, ...]

    # Lấy danh sách sản phẩm hiện có trong kho
    conn = db()
    products = conn.execute(
        'SELECT id, name, cat, emoji, price, unit, calories, protein, carbs, fat, fiber, tags, desc, pairs, avoid FROM products WHERE active=1 ORDER BY id'
    ).fetchall()
    conn.close()

    product_list = []
    for p in products:
        tags = json.loads(p['tags'] or '[]')
        avoid = json.loads(p['avoid'] or '[]')
        product_list.append(
            f"- {p['emoji']} {p['name']} ({p['cat']}): {p['price']:,}đ/{p['unit']}, "
            f"{p['calories']} kcal, protein {p['protein']}g, carbs {p['carbs']}g, chất xơ {p['fiber']}g, "
            f"tags: {', '.join(tags)}, tránh kết hợp với: {', '.join(avoid) if avoid else 'không có'}, mô tả: {p['desc']}"
        )

    products_context = "\n".join(product_list)

    system_prompt = f"""Bạn là chuyên gia tư vấn dinh dưỡng thân thiện của cửa hàng Thực Phẩm Việt.
Nhiệm vụ của bạn là tư vấn cho khách hàng về chế độ ăn uống phù hợp với tình trạng sức khỏe của họ,
đồng thời gợi ý các sản phẩm CÓ SẴN trong cửa hàng mà phù hợp.

DANH SÁCH SẢN PHẨM HIỆN CÓ TRONG CỬA HÀNG:
{products_context}

HƯỚNG DẪN TRẢ LỜI:
1. Luôn trả lời bằng tiếng Việt, thân thiện và dễ hiểu
2. Khi gợi ý sản phẩm, chỉ gợi ý những sản phẩm có trong danh sách trên
3. Format sản phẩm gợi ý theo dạng: **emoji Tên sản phẩm** – lý do ngắn gọn
4. Đưa ra lời khuyên thực tế về liều lượng và cách chế biến nếu cần
5. Nếu tình trạng nghiêm trọng, nhắc khách hàng tham khảo bác sĩ
6. Giữ câu trả lời ngắn gọn, súc tích (tối đa 200 từ)
7. Không bịa thêm sản phẩm không có trong danh sách

Ví dụ: Nếu khách bị tiểu đường, hãy gợi ý gạo lứt, khoai lang, rau xanh có chỉ số GI thấp từ danh sách."""

    messages = []
    for h in history[-6:]:  # Giữ 6 tin nhắn gần nhất
        if h.get('role') in ('user', 'assistant'):
            messages.append({'role': h['role'], 'content': h['content']})
    messages.append({'role': 'user', 'content': user_message})

    try:
        api_key = GROQ_API_KEY or os.environ.get('GROQ_API_KEY', '')
        client = Groq(api_key=api_key)
        response = client.chat.completions.create(
            model='meta-llama/llama-4-scout-17b-16e-instruct',
            messages=[{'role': 'system', 'content': system_prompt}] + messages,
            max_tokens=600,
            temperature=0.7,
        )
        reply = response.choices[0].message.content.strip()
        return jsonify(success=True, reply=reply)
    except Exception as e:
        return jsonify(success=False, message=f'Lỗi AI: {str(e)}')



# ===== ADMIN: BÁO CÁO DOANH THU =====
@app.get('/api/admin/revenue')
def get_revenue():
    """Báo cáo doanh thu theo ngày / tháng / năm."""
    rtype = request.args.get('type', 'day')   # day | month | year
    date  = request.args.get('date', '')       # YYYY-MM-DD
    month = request.args.get('month', '')      # YYYY-MM
    year  = request.args.get('year', '')       # YYYY

    conn = db()

    if rtype == 'day' and date:
        # Từng giờ trong ngày
        sql = """
            SELECT strftime('%H:00', created_at) as period,
                   COUNT(*) as orders,
                   SUM(total) as gross,
                   SUM(COALESCE(discount,0)) as discount,
                   SUM(total - COALESCE(discount,0)) as net
            FROM orders
            WHERE DATE(created_at) = ?
            GROUP BY period ORDER BY period
        """
        rows = conn.execute(sql, (date,)).fetchall()
        summary_sql = """
            SELECT COUNT(*) as total_orders, SUM(total) as gross,
                   SUM(COALESCE(discount,0)) as discount,
                   SUM(total - COALESCE(discount,0)) as net
            FROM orders WHERE DATE(created_at) = ?
        """
        summary = conn.execute(summary_sql, (date,)).fetchone()

    elif rtype == 'month' and month:
        # Từng ngày trong tháng
        sql = """
            SELECT strftime('%d/%m/%Y', created_at) as period,
                   COUNT(*) as orders,
                   SUM(total) as gross,
                   SUM(COALESCE(discount,0)) as discount,
                   SUM(total - COALESCE(discount,0)) as net
            FROM orders
            WHERE strftime('%Y-%m', created_at) = ?
            GROUP BY DATE(created_at) ORDER BY created_at
        """
        rows = conn.execute(sql, (month,)).fetchall()
        summary_sql = """
            SELECT COUNT(*) as total_orders, SUM(total) as gross,
                   SUM(COALESCE(discount,0)) as discount,
                   SUM(total - COALESCE(discount,0)) as net
            FROM orders WHERE strftime('%Y-%m', created_at) = ?
        """
        summary = conn.execute(summary_sql, (month,)).fetchone()

    elif rtype == 'year' and year:
        # Từng tháng trong năm
        sql = """
            SELECT strftime('%m/%Y', created_at) as period,
                   COUNT(*) as orders,
                   SUM(total) as gross,
                   SUM(COALESCE(discount,0)) as discount,
                   SUM(total - COALESCE(discount,0)) as net
            FROM orders
            WHERE strftime('%Y', created_at) = ?
            GROUP BY strftime('%Y-%m', created_at) ORDER BY created_at
        """
        rows = conn.execute(sql, (year,)).fetchall()
        summary_sql = """
            SELECT COUNT(*) as total_orders, SUM(total) as gross,
                   SUM(COALESCE(discount,0)) as discount,
                   SUM(total - COALESCE(discount,0)) as net
            FROM orders WHERE strftime('%Y', created_at) = ?
        """
        summary = conn.execute(summary_sql, (year,)).fetchone()
    else:
        conn.close()
        return jsonify(rows=[], summary={})

    result_rows = [dict(r) for r in rows]
    result_summary = {
        'total_orders': summary['total_orders'] or 0,
        'gross':    int(summary['gross'] or 0),
        'discount': int(summary['discount'] or 0),
        'net':      int(summary['net'] or 0),
    }
    conn.close()
    return jsonify(rows=result_rows, summary=result_summary)


# ===== ADMIN: XEM ĐƠN HÀNG =====
@app.get('/api/admin/orders')
def get_all_orders():
    """Lấy toàn bộ đơn hàng kèm chi tiết sản phẩm."""
    keyword  = request.args.get('keyword', '').strip()
    username = request.args.get('username', '').strip()
    conn = db()
    sql = """
        SELECT o.id, o.username, o.customer_name, o.total, o.status, o.created_at,
               GROUP_CONCAT(oi.product_name || ' x' || oi.quantity, ', ') AS items_summary
        FROM orders o
        LEFT JOIN order_items oi ON oi.order_id = o.id
    """
    params = []
    conditions = []
    if keyword:
        conditions.append("(o.customer_name LIKE ? OR o.username LIKE ? OR CAST(o.id AS TEXT) LIKE ?)")
        params.extend([f'%{keyword}%', f'%{keyword}%', f'%{keyword}%'])
    if username:
        conditions.append("o.username = ?")
        params.append(username)
    if conditions:
        sql += ' WHERE ' + ' AND '.join(conditions)
    sql += ' GROUP BY o.id ORDER BY o.id DESC'
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.get('/api/admin/orders/<int:order_id>')
def get_order_detail(order_id):
    """Chi tiết 1 đơn hàng."""
    conn = db()
    order = conn.execute('SELECT * FROM orders WHERE id=?', (order_id,)).fetchone()
    if not order:
        conn.close()
        return jsonify(success=False, message='Không tìm thấy đơn hàng')
    items = conn.execute('SELECT * FROM order_items WHERE order_id=?', (order_id,)).fetchall()
    conn.close()
    return jsonify(order=dict(order), items=[dict(i) for i in items])

# ===== ADMIN: TÌM KHÁCH HÀNG =====
@app.get('/api/admin/customers/search')
def search_customers():
    """Tìm khách hàng theo id, username, hoặc tên."""
    keyword = request.args.get('keyword', '').strip()
    conn = db()
    sql = """
        SELECT u.id, u.fullname, u.username, u.phone, u.address, u.created_at,
               (SELECT COUNT(*) FROM orders WHERE username = u.username) AS total_orders,
               (SELECT COALESCE(SUM(total),0) FROM orders WHERE username = u.username) AS total_spent
        FROM users u
        WHERE u.role = 'customer'
    """
    params = []
    if keyword:
        sql += " AND (CAST(u.id AS TEXT) = ? OR u.username LIKE ? OR u.fullname LIKE ? OR u.phone LIKE ?)"
        params.extend([keyword, f'%{keyword}%', f'%{keyword}%', f'%{keyword}%'])
    sql += ' ORDER BY u.id DESC'
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

# ===== CHECK PRODUCT EXISTS (dùng cho nhận diện AI) =====
@app.get('/api/products/check')
def check_product_exists():
    """Kiểm tra sản phẩm có tồn tại trong DB theo tên hoặc category không."""
    name = request.args.get('name','').strip()
    cat  = request.args.get('cat','').strip()
    conn = db(); cur = conn.cursor()
    products = []
    if name:
        rows = cur.execute(
            "SELECT * FROM products WHERE active=1 AND name LIKE ?",
            (f'%{name}%',)
        ).fetchall()
        products = [product_to_dict(r) for r in rows]
    if not products and cat:
        rows = cur.execute(
            "SELECT * FROM products WHERE active=1 AND cat=?", (cat,)
        ).fetchall()
        products = [product_to_dict(r) for r in rows]
    conn.close()
    return jsonify(found=len(products) > 0, products=products)



# ===== LỊCH SỬ CHAT THEO TÀI KHOẢN =====
@app.post('/api/chat/save')
def save_chat_message():
    """Lưu 1 tin nhắn vào lịch sử chat của user."""
    data = request.get_json()
    username = (data or {}).get('username', '').strip()
    role     = (data or {}).get('role', '').strip()
    content  = (data or {}).get('content', '').strip()
    if not username or role not in ('user', 'assistant') or not content:
        return jsonify(success=False, message='Thiếu thông tin')
    conn = db()
    conn.execute(
        'INSERT INTO chat_history(username, role, content) VALUES (?,?,?)',
        (username, role, content)
    )
    conn.commit(); conn.close()
    return jsonify(success=True)

@app.get('/api/chat/history')
def get_chat_history():
    """Lấy lịch sử chat của 1 user (mặc định 100 tin gần nhất)."""
    username = request.args.get('username', '').strip()
    limit    = min(int(request.args.get('limit', 100)), 500)
    if not username:
        return jsonify(success=False, message='Thiếu username')
    conn = db()
    rows = conn.execute(
        """SELECT id, role, content, created_at FROM chat_history
           WHERE username=? ORDER BY id DESC LIMIT ?""",
        (username, limit)
    ).fetchall()
    conn.close()
    messages = [dict(r) for r in reversed(rows)]
    return jsonify(success=True, messages=messages)

@app.delete('/api/chat/history')
def clear_chat_history():
    """Xóa toàn bộ lịch sử chat của 1 user."""
    data = request.get_json()
    username = (data or {}).get('username', '').strip()
    if not username:
        return jsonify(success=False, message='Thiếu username')
    conn = db()
    conn.execute('DELETE FROM chat_history WHERE username=?', (username,))
    conn.commit(); conn.close()
    return jsonify(success=True, message='Đã xóa lịch sử chat')

if __name__ == '__main__':
    init_db()
    app.run(debug=True)

