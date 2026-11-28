Python
import os
import sys
import requests
from bs4 import BeautifulSoup

TARGET_URL = os.environ.get("TARGET_URL", "https://www.gopower.tw/goodsview.php?g_id=Z0277").strip()
SOLD_OUT_TEXT = os.environ.get("SOLD_OUT_TEXT", "售完").strip()
IN_STOCK_TEXT = os.environ.get("IN_STOCK_TEXT", "兌換").strip()
BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "zh-TW,zh;q=0.9,en-US;q=0.8,en;q=0.7",
}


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


def main() -> None:
    if not TARGET_URL:
        print("缺少 TARGET_URL 環境變數", file=sys.stderr)
        sys.exit(1)

    resp = requests.get(TARGET_URL, headers=HEADERS, timeout=20)
    resp.encoding = resp.apparent_encoding or "utf-8"
    print(f"HTTP Status: {resp.status_code}")
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")
    page_text = " ".join(soup.get_text().split())

    has_sold_out = SOLD_OUT_TEXT in page_text if SOLD_OUT_TEXT else False
    has_in_stock = IN_STOCK_TEXT in page_text if IN_STOCK_TEXT else False

    print(f"包含缺貨字樣 [{SOLD_OUT_TEXT}]: {has_sold_out}")
    print(f"包含可兌換字樣 [{IN_STOCK_TEXT}]: {has_in_stock}")

    # 判定邏輯：出現「兌換」或「售完」字樣消失時通知
    is_restocked = has_in_stock or (SOLD_OUT_TEXT and not has_sold_out)

    if is_restocked:
        msg = (
            f"🔔 GoPower Z0277 疑似補貨可兌換！\n"
            f"「{IN_STOCK_TEXT}」出現：{has_in_stock}\n"
            f"「{SOLD_OUT_TEXT}」仍存在：{has_sold_out}\n"
            f"網址：{TARGET_URL}"
        )
        send_telegram(msg)
        print("已發送補貨通知。")
    else:
        print("目前仍為售完狀態，不發送通知。")


if __name__ == "__main__":
    main()
