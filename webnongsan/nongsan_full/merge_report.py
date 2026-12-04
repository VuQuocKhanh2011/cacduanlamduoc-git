"""
merge_report.py
----------------
Gộp kết quả 2 bộ test (API - tests/, UI - tests_ui/) thành 1 file report.html
duy nhất, chia rõ 2 phần, mỗi dòng test có giải thích PASS/FAIL chi tiết
bằng tiếng Việt (lấy thẳng từ message của assert trong các file test).

CÁCH DÙNG (chạy trong thư mục nongsan_full, nơi có app.py):

    pip install pytest
    python merge_report.py

Script sẽ tự:
  1. Chạy bộ test API (tests/)        -> api_results.xml
  2. Chạy bộ test UI/Selenium (tests_ui/) -> ui_results.xml
     (yêu cầu: server đang chạy ở http://127.0.0.1:5000 - mở 1 terminal
      khác gõ `python app.py` trước khi chạy script này)
  3. Đọc 2 file .xml đó, dựng ra report.html gồm 2 mục:
       Phần 1 - Kiểm thử API (Unit Test + Integration Test)
       Phần 2 - Kiểm thử giao diện (System Test - UI/Selenium)

Nếu bạn chỉ muốn gộp lại từ 2 file .xml đã có sẵn (không muốn chạy lại test),
chạy: python merge_report.py --no-run
"""
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime
from html import escape

API_XML = "api_results.xml"
UI_XML = "ui_results.xml"
OUTPUT_HTML = "report.html"


def run_suite(test_dir, xml_out):
    print(f"\n>>> Đang chạy {test_dir} ...")
    result = subprocess.run(
        [sys.executable, "-m", "pytest", test_dir, f"--junitxml={xml_out}", "-q"],
        capture_output=True, text=True,
    )
    print(result.stdout[-1500:])
    if result.returncode not in (0, 1):
        print(result.stderr[-1500:])


def parse_junit(xml_path):
    """Trả về list[dict] mỗi item: name, classname, time, status, message."""
    if not Path(xml_path).exists():
        return None
    tree = ET.parse(xml_path)
    root = tree.getroot()
    suite = root if root.tag == "testsuite" else root.find("testsuite")
    items = []
    for tc in suite.findall("testcase"):
        name = tc.get("name")
        classname = tc.get("classname", "")
        time_s = float(tc.get("time", 0))
        failure = tc.find("failure")
        error = tc.find("error")
        skipped = tc.find("skipped")
        if failure is not None:
            status, message = "FAIL", (failure.get("message") or failure.text or "").strip()
        elif error is not None:
            status, message = "ERROR", (error.get("message") or error.text or "").strip()
        elif skipped is not None:
            status, message = "SKIP", (skipped.get("message") or "").strip()
        else:
            status, message = "PASS", ""
        items.append(dict(name=name, classname=classname, time=time_s,
                           status=status, message=message))
    return items


def summarize(items):
    total = len(items)
    passed = sum(1 for i in items if i["status"] == "PASS")
    failed = sum(1 for i in items if i["status"] in ("FAIL", "ERROR"))
    skipped = sum(1 for i in items if i["status"] == "SKIP")
    return total, passed, failed, skipped


STATUS_STYLE = {
    "PASS": ("#16a34a", "#dcfce7", "✅ PASS"),
    "FAIL": ("#dc2626", "#fee2e2", "❌ FAIL"),
    "ERROR": ("#dc2626", "#fee2e2", "⚠️ ERROR"),
    "SKIP": ("#92400e", "#fef3c7", "⏭ SKIP"),
}


def render_section(title, subtitle, items):
    if items is None:
        return f"""
        <section class="block">
          <h2>{escape(title)}</h2>
          <p class="muted">{escape(subtitle)}</p>
          <p class="warn">⚠️ Chưa có kết quả (chưa chạy được bộ test này).</p>
        </section>"""

    total, passed, failed, skipped = summarize(items)
    rows = []
    for it in items:
        color, bg, label = STATUS_STYLE[it["status"]]
        short_name = it["name"]
        rows.append(f"""
        <tr>
          <td><code>{escape(it['classname'])}</code><br><b>{escape(short_name)}</b></td>
          <td style="text-align:center">
            <span style="background:{bg};color:{color};padding:3px 10px;border-radius:999px;font-weight:600;white-space:nowrap">{label}</span>
          </td>
          <td style="text-align:right">{it['time']:.2f}s</td>
          <td>{"<div class='explain'>" + escape(it['message']) + "</div>" if it['message'] else "<span class='muted'>—</span>"}</td>
        </tr>""")

    return f"""
    <section class="block">
      <h2>{escape(title)}</h2>
      <p class="muted">{escape(subtitle)}</p>
      <div class="summary">
        <div class="chip total">Tổng: {total}</div>
        <div class="chip pass">Pass: {passed}</div>
        <div class="chip fail">Fail: {failed}</div>
        <div class="chip skip">Skip: {skipped}</div>
      </div>
      <table>
        <thead>
          <tr><th>Test case</th><th>Kết quả</th><th>Thời gian</th><th>Giải thích</th></tr>
        </thead>
        <tbody>
          {''.join(rows)}
        </tbody>
      </table>
    </section>"""


def build_html(api_items, ui_items):
    now = datetime.now().strftime("%H:%M %d/%m/%Y")
    api_section = render_section(
        "📡 Phần 1 — Kiểm thử API (Unit Test + Integration Test)",
        "Tự động hoá bằng pytest, gọi thẳng các endpoint Flask (POST/GET /api/...) "
        "để kiểm tra logic xử lý, ràng buộc dữ liệu và phân quyền ở tầng back-end.",
        api_items,
    )
    ui_section = render_section(
        "🖥️ Phần 2 — Kiểm thử giao diện (System Test - UI/Selenium)",
        "Tự động hoá bằng Selenium, điều khiển trình duyệt Chrome thật, thao tác "
        "y hệt người dùng (gõ chữ, bấm nút) trên giao diện website thật.",
        ui_items,
    )

    html = f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<title>Báo cáo kiểm thử tự động - Thực Phẩm Việt</title>
<style>
  body {{ font-family: Segoe UI, Arial, sans-serif; background:#f4f6f8; color:#1f2937; margin:0; padding:2rem; }}
  h1 {{ margin-bottom:.2rem; }}
  .meta {{ color:#6b7280; margin-bottom:2rem; }}
  .block {{ background:#fff; border-radius:12px; padding:1.5rem 1.75rem; margin-bottom:2rem; box-shadow:0 1px 4px rgba(0,0,0,.08); }}
  h2 {{ margin-top:0; }}
  .muted {{ color:#6b7280; font-size:.92rem; }}
  .warn {{ color:#b45309; font-weight:600; }}
  .summary {{ display:flex; gap:.6rem; margin:1rem 0 1.2rem; flex-wrap:wrap; }}
  .chip {{ padding:.35rem .9rem; border-radius:999px; font-weight:600; font-size:.85rem; }}
  .chip.total {{ background:#e5e7eb; color:#374151; }}
  .chip.pass {{ background:#dcfce7; color:#16a34a; }}
  .chip.fail {{ background:#fee2e2; color:#dc2626; }}
  .chip.skip {{ background:#fef3c7; color:#92400e; }}
  table {{ width:100%; border-collapse:collapse; font-size:.9rem; }}
  th, td {{ text-align:left; padding:.6rem .7rem; border-bottom:1px solid #e5e7eb; vertical-align:top; }}
  th {{ background:#f9fafb; font-weight:600; }}
  code {{ font-size:.78rem; color:#6b7280; }}
  .explain {{ background:#fff7ed; border-left:3px solid #f97316; padding:.5rem .7rem; border-radius:4px; white-space:pre-wrap; font-size:.85rem; }}
</style>
</head>
<body>
  <h1>📋 Báo cáo kiểm thử tự động — Website Thực Phẩm Việt</h1>
  <div class="meta">Thời gian tạo báo cáo: {now}</div>
  {api_section}
  {ui_section}
</body>
</html>"""
    return html


def main():
    no_run = "--no-run" in sys.argv
    if not no_run:
        run_suite("tests", API_XML)
        if Path("tests_ui").exists():
            run_suite("tests_ui", UI_XML)
        else:
            print("\n(!) Không thấy thư mục tests_ui/, bỏ qua phần UI.")

    api_items = parse_junit(API_XML)
    ui_items = parse_junit(UI_XML)

    html = build_html(api_items, ui_items)
    Path(OUTPUT_HTML).write_text(html, encoding="utf-8")
    print(f"\n✅ Đã tạo {OUTPUT_HTML} — mở file này bằng trình duyệt để xem báo cáo đầy đủ.")


if __name__ == "__main__":
    main()