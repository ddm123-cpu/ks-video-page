#!/usr/bin/env python3
"""
双重验证：cv2 解码二维码 + Playwright 真实渲染页面。
用法：python3 verify.py <二维码图片> <页面URL> [期望标题关键词]
"""
import sys, cv2


def check_qr(path, expect):
    d = cv2.QRCodeDetector()
    data, _, _ = d.detectAndDecode(cv2.imread(path))
    ok = (data == expect)
    print(("[PASS] " if ok else "[FAIL] ") + "二维码解码: " + repr(data))
    if not ok:
        print("       期望: " + repr(expect))
    return ok


def check_page(url, keyword):
    from playwright.sync_api import sync_playwright
    ok = False
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox"])
        pg = b.new_page(viewport={"width": 420, "height": 900})
        pg.goto(url, wait_until="domcontentloaded", timeout=60000)
        pg.wait_for_timeout(2500)
        html = pg.content()
        ok = keyword in html
        print(("[PASS] " if ok else "[FAIL] ") + "页面渲染含 '%s'" % keyword)
        if pg.locator("#go").count():
            print("       按钮:", pg.locator("#go").inner_text())
            print("       href:", pg.locator("#go").get_attribute("href"))
        else:
            print("       页面正文:", pg.locator("body").inner_text()[:100])
        b.close()
    return ok


if __name__ == "__main__":
    img, url = sys.argv[1], sys.argv[2]
    kw = sys.argv[3] if len(sys.argv) > 3 else "扫码"
    a = check_qr(img, url)
    b = check_page(url, kw)
    print("\n结果:", "全部通过 ✅" if (a and b) else "存在失败 ❌")
    sys.exit(0 if (a and b) else 1)
