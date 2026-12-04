"""
Tự động hoá System Test (ST-01 .. ST-05) bằng Selenium - thao tác y hệt
người dùng thật trên giao diện, KHÔNG gọi API, KHÔNG đọc code Python.
"""
import time
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import ElementClickInterceptedException


def safe_click(browser, element):
    """Click an toàn: cuộn vào giữa màn hình, nếu vẫn bị che thì click bằng JS."""
    browser.execute_script("arguments[0].scrollIntoView({block:'center', inline:'center'});", element)
    time.sleep(0.3)
    try:
        element.click()
    except ElementClickInterceptedException:
        browser.execute_script("arguments[0].click();", element)


def open_login_modal(browser):
    browser.find_element(By.CSS_SELECTOR, "button.login-btn").click()
    WebDriverWait(browser, 5).until(
        EC.visibility_of_element_located((By.ID, "login-username"))
    )


def test_ST01_homepage_loads(browser):
    """ST-01: Mở trang chủ -> tiêu đề và tab Cửa hàng phải hiển thị."""
    assert "Thực Phẩm Việt" in browser.title
    shop_tab = browser.find_element(By.CSS_SELECTOR, "button[onclick=\"showTab('shop')\"]")
    assert shop_tab.is_displayed()


def test_ST02_login_valid_admin(browser):
    """ST-02: Đăng nhập admin/123456 -> phải thấy thông báo thành công và các tab quản trị."""
    open_login_modal(browser)
    browser.find_element(By.ID, "login-username").send_keys("admin")
    browser.find_element(By.ID, "login-password").send_keys("123456")
    browser.find_element(By.CSS_SELECTOR, "button[onclick='login()']").click()

    msg = WebDriverWait(browser, 5).until(
        EC.text_to_be_present_in_element((By.ID, "login-message"), "thành công")
    )
    assert msg

    # Chờ modal tự đóng và chuyển tab -> tab "Quản lý nhân viên" (chỉ admin thấy) phải hiện ra
    admin_tab = WebDriverWait(browser, 5).until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, "button[onclick=\"showTab('admin')\"]"))
    )
    assert admin_tab.is_displayed()


def test_ST03_login_wrong_password(browser):
    """ST-03: Sai mật khẩu -> hiện thông báo lỗi, KHÔNG được đăng nhập."""
    open_login_modal(browser)
    browser.find_element(By.ID, "login-username").send_keys("admin")
    browser.find_element(By.ID, "login-password").send_keys("sai_mat_khau")
    browser.find_element(By.CSS_SELECTOR, "button[onclick='login()']").click()

    msg_el = WebDriverWait(browser, 5).until(
        EC.visibility_of_element_located((By.ID, "login-message"))
    )
    time.sleep(0.5)
    assert "Sai tài khoản hoặc mật khẩu" in msg_el.text


def test_ST04_register_new_customer(browser):
    """ST-04: Đăng ký tài khoản khách hàng mới -> hiện thông báo thành công."""
    unique_username = f"ui_test_{int(time.time())}"

    open_login_modal(browser)
    browser.find_element(By.CSS_SELECTOR, "a[onclick=\"showAuthForm('register')\"]").click()
    WebDriverWait(browser, 5).until(EC.visibility_of_element_located((By.ID, "reg-fullname")))

    browser.find_element(By.ID, "reg-fullname").send_keys("Người Dùng UI Test")
    browser.find_element(By.ID, "reg-username").send_keys(unique_username)
    browser.find_element(By.ID, "reg-password").send_keys("123456")
    browser.find_element(By.ID, "reg-confirm").send_keys("123456")
    browser.find_element(By.CSS_SELECTOR, "button[onclick='registerCustomer()']").click()

    msg = WebDriverWait(browser, 5).until(
        EC.text_to_be_present_in_element((By.ID, "register-message"), "thành công")
    )
    assert msg


def test_ST05_search_product(browser):
    """ST-05: Gõ từ khoá tìm kiếm -> danh sách sản phẩm phải lọc đúng theo từ khoá."""
    browser.find_element(By.CSS_SELECTOR, "button[onclick=\"showTab('shop')\"]").click()
    search_box = WebDriverWait(browser, 5).until(
        EC.visibility_of_element_located((By.ID, "search-input"))
    )
    search_box.send_keys("Cải")
    time.sleep(0.5)  # chờ JS lọc client-side (filterProducts())

    grid = browser.find_element(By.ID, "product-grid")
    product_names = [el.text for el in grid.find_elements(By.CSS_SELECTOR, ".product-card")]
    assert len(product_names) >= 1
    assert all("cải" in name.lower() for name in product_names if name.strip())
def test_ST_SEC01_forged_admin_role_grants_customer_data_access(browser):
    """
    ST-SEC-01: Vai trò người dùng chỉ lưu ở localStorage phía trình duyệt,
    KHÔNG được máy chủ xác thực lại bằng session/token thật.
    Kỳ vọng đúng: không đăng nhập thật với quyền admin thì không xem được
    dữ liệu khách hàng.
    Thực tế: chỉ cần tự ghi localStorage.currentUser = {role:'admin'} (không
    cần mật khẩu, không cần đăng nhập) rồi tải lại trang là vượt qua toàn bộ
    kiểm tra quyền phía giao diện, và tab "Tìm khách hàng" gọi thẳng API
    thật (vốn cũng không kiểm tra quyền) để trả về dữ liệu khách hàng thật.
    """
    browser.execute_script("""
        localStorage.setItem('currentUser', JSON.stringify({
            username: 'hacker', fullname: 'Kẻ giả mạo', role: 'admin'
        }));
    """)
    browser.refresh()
    time.sleep(1)

    admin_customers_tab = WebDriverWait(browser, 5).until(
        EC.element_to_be_clickable((By.CSS_SELECTOR, "button[onclick=\"showTab('admin-customers')\"]"))
    )
    safe_click(browser, admin_customers_tab)

    search_box = WebDriverWait(browser, 5).until(
        EC.visibility_of_element_located((By.ID, "customer-search-input"))
    )
    search_box.send_keys("a")
    time.sleep(1)

    list_el = browser.find_element(By.ID, "customers-list")
    assert "customer-card" not in list_el.get_attribute("innerHTML"), (
        "LỖI BẢO MẬT NGHIÊM TRỌNG: chỉ cần tự ghi localStorage.currentUser = "
        "{role:'admin'} (không cần đăng nhập thật, không cần mật khẩu), "
        "giao diện đã cho vào tab 'Tìm khách hàng' và hiển thị dữ liệu "
        "khách hàng thật (SĐT, địa chỉ, tổng chi tiêu)."
    )