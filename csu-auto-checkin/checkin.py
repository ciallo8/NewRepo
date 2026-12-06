import os
import sys
import time
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

CAS_AUTH_URL = (
    "https://ca.csu.edu.cn/authserver/login"
    "?service=https%3A%2F%2Fzhxg.csu.edu.cn%2Ffdcwonsun%2Fcaslogin_h5.jsp"
)

TARGET_URL = (
    "https://zhxg.csu.edu.cn/znzhxgpt_h5/#/ywViews/qxjlfx/dk/index"
    "?dkbc=%25E6%25A0%25A1%25E5%2586%2585%25E4%25BD%258F%25E5%25AE%25BF%25E6%2589%2593%25E5%258D%25A1"
    "&dksjfw=20%253A00-23%253A30&lx=0&sfydk=0&sfmdk=0"
    "&unavailable=%25E6%259C%25AA%25E5%2588%25B0%25E6%2589%2593%25E5%258D%25A1%25E6%2597%25B6%25E9%2597%25B4"
)

MOBILE_CHROME_UA = (
    "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"
)

LATITUDE = float(os.environ.get("CSU_LAT", "28.1452"))
LONGITUDE = float(os.environ.get("CSU_LNG", "113.0001"))


def handle_cas_login(page, username: str, password: str) -> None:
    print("[info] 检测到统一身份认证页面，开始自动登录...")
    user_locator = page.locator("#pwdFromId #username").locator("visible=true").first
    user_locator.wait_for(state="visible", timeout=15000)
    user_locator.fill(username)

    pwd_locator = page.locator("#pwdFromId #password").locator("visible=true").first
    pwd_locator.evaluate("el => el.removeAttribute('readonly')")
    pwd_locator.click()
    pwd_locator.fill(password)

    remember = page.locator("#pwdFromId #rememberMe").locator("visible=true").first
    if remember.count() > 0 and not remember.is_checked():
        remember.check()

    page.locator("#pwdFromId #login_submit").locator("visible=true").first.click()
    page.wait_for_load_state("networkidle", timeout=20000)


def save_debug_screenshot(page) -> None:
    try:
        page.screenshot(path="error_screenshot.png", full_page=True)
    except Exception:
        pass


def main() -> int:
    username = os.environ.get("CSU_USERNAME", "").strip()
    password = os.environ.get("CSU_PASSWORD", "").strip()
    if not username or not password:
        print("[error] 缺少环境变量 CSU_USERNAME 或 CSU_PASSWORD")
        return 1

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent=MOBILE_CHROME_UA,
            viewport={"width": 400, "height": 844},
            geolocation={"latitude": LATITUDE, "longitude": LONGITUDE, "accuracy": 20},
            permissions=["geolocation"],
            locale="zh-CN",
            timezone_id="Asia/Shanghai",
        )
        page = context.new_page()

        try:
            print("[info] 直连统一身份认证进行登录...")
            page.goto(CAS_AUTH_URL, wait_until="networkidle", timeout=30000)
            if "ca.csu.edu.cn" in page.url:
                handle_cas_login(page, username, password)
                time.sleep(2)

            print(f"[info] 打开打卡页面 (坐标: {LATITUDE}, {LONGITUDE})...")
            page.goto(TARGET_URL, wait_until="networkidle", timeout=30000)
            time.sleep(2)

            # 如果中途又跳回登录页，再补登一次
            if "pages/login" in page.url:
                print("[info] 检测到 H5 登录页，重新跳转统一身份认证...")
                page.goto(CAS_AUTH_URL, wait_until="networkidle", timeout=30000)
                if "ca.csu.edu.cn" in page.url:
                    handle_cas_login(page, username, password)
                    time.sleep(2)
                page.goto(TARGET_URL, wait_until="networkidle", timeout=30000)
                time.sleep(2)

            page.wait_for_selector(".punch-btn-text", timeout=20000)
            time.sleep(2)

            btn_text = page.locator(".punch-btn-text").first.inner_text().strip()
            print(f"[info] 当前按钮状态: {btn_text}")

            if btn_text in ("今日已打卡", "无需打卡"):
                print(f"[ok] 无需重复操作: {btn_text}")
                return 0

            if btn_text == "暂不可打卡":
                print("[warn] 当前不在打卡时间窗（20:00-23:30），跳过点击。")
                return 0

            if btn_text == "立即打卡":
                print("[info] 点击打卡按钮...")
                page.locator(".punch-circle-inner").first.click()

                for _ in range(15):
                    time.sleep(1)
                    now_text = page.locator(".punch-btn-text").first.inner_text().strip()
                    if now_text == "今日已打卡":
                        print("[ok] 打卡成功！状态已更新为: 今日已打卡")
                        return 0
                    if now_text == "获取不到定位":
                        print("[error] 打卡失败: 页面提示获取不到定位")
                        save_debug_screenshot(page)
                        return 1

                print(f"[error] 点击后状态未确认，当前按钮: {page.locator('.punch-btn-text').first.inner_text().strip()}")
                save_debug_screenshot(page)
                return 1

            print(f"[error] 未知按钮状态: {btn_text}")
            save_debug_screenshot(page)
            return 1

        except PlaywrightTimeoutError as exc:
            print(f"[error] 页面加载或操作超时: {exc}")
            save_debug_screenshot(page)
            return 1
        except Exception as exc:
            print(f"[error] 运行异常: {exc}")
            save_debug_screenshot(page)
            return 1
        finally:
            browser.close()


if __name__ == "__main__":
    sys.exit(main())
