"""
Fixture cho test UI (Selenium). Cần web server ĐANG CHẠY THẬT ở
http://127.0.0.1:5000 (mở 1 terminal khác, gõ: python app.py)
trước khi chạy bộ test này.
"""
import pytest
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

BASE_URL = "http://127.0.0.1:5000"


@pytest.fixture()
def browser():
    options = webdriver.ChromeOptions()
    # Bỏ dòng dưới nếu muốn XEM trình duyệt chạy trực tiếp thay vì chạy ẩn
    options.add_argument("--window-size=1366,900")

    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    driver.get(BASE_URL)
    yield driver
    driver.quit()