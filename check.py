import os
import sys
import requests
from playwright.sync_api import sync_playwright

TARGET_URL = os.environ.get("TARGET_URL", "https://www.gopower.tw/goodsview.php?g_id=Z0277").strip()
SOLD_OUT_TEXT = os.environ.get("SOLD_OUT_TEXT", "售完").strip()
IN_STOCK_TEXT = os.environ.get("IN_STOCK_TEXT", "兌換").strip()
BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()


def send_telegram(message: str) -> None:
    if not BOT_TOKEN or not CHAT_ID:
        print("未設定 TELEGRAM_BOT_TOKEN 或 TELEGRAM_CHAT_ID，略過推播。")
        return
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    resp = requests.post(
        url,
        json={
            "chat_id": CHAT_ID,
            "text": message,
            "disable_web_page_preview": False,
        },
        timeout=15,
    )
    resp.raise_for_status()


def fetch_page_info(url: str) -> tuple[str, str]:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            locale="zh-TW",
        )
        page = context.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(6000)
        title = page.title()
        text = page.inner_text("body")
        browser.close()
    return title, " ".join(text.split())


def main() -> None:
    if not TARGET_URL:
        print("缺少 TARGET_URL 環境變數", file=sys.stderr)
        sys.exit(1)

    title, page_text = fetch_page_info(TARGET_URL)
    print(f"Page Title: {title}")
    print(f"Page Text Length: {len(page_text)}")
    print(f"Page Text Preview (first 300 chars): {page_text[:300]}")

    has_sold_out = SOLD_OUT_TEXT in page_text if SOLD_OUT_TEXT else False
    has_in_stock = IN_STOCK_TEXT in page_text if IN_STOCK_TEXT else False

    print(f"包含缺貨字樣 [{SOLD_OUT_TEXT}]: {has_sold_out}")
    print(f"包含可兌換字樣 [{IN_STOCK_TEXT}]: {has_in_stock}")

    if len(page_text) < 50:
        print("頁面文字過少，疑似未載入完成或被阻擋，不發送通知。")
        return

    if SOLD_OUT_TEXT and not has_sold_out:
        msg = (
            f"🔔 GoPower Z0277 缺貨字樣「{SOLD_OUT_TEXT}」已消失，疑似補貨！\n"
            f"「{IN_STOCK_TEXT}」出現：{has_in_stock}\n"
            f"網址：{TARGET_URL}"
        )
        send_telegram(msg)
        print("已發送補貨通知。")
    else:
        print("目前仍偵測到缺貨字樣或尚未符合消失條件，不發送通知。")


if __name__ == "__main__":
    main()
