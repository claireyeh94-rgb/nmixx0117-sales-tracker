import os
import time
import threading
import requests
from datetime import datetime, timezone, timedelta
from urllib.parse import quote
from flask import Flask

TITLE = "NMIXX 團簽"
path = "應募-270117-nmixx-6th-ep-strange-muse-專輯發行紀念簽名會-in-taipei.json"
API_URL = f"https://www.kmonstar.com.tw/products/{quote(path)}"
DISCORD_WEBHOOK = os.environ.get("DISCORD_WEBHOOK_URL")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Cache-Control": "no-cache",
    "Pragma": "no-cache",
}

app = Flask(__name__)
current_status = {"total_sold": 0, "last_check": "尚未開始", "last_error": "無"}

def log(msg):
    # 強制 flush=True，確保 Render Logs 立刻顯示不緩衝
    print(msg, flush=True)

def get_taiwan_time():
    tz = timezone(timedelta(hours=8))
    return datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S")

def send_discord_notify(message):
    if not DISCORD_WEBHOOK:
        log("[警告] 未設定 DISCORD_WEBHOOK_URL，略過發送通知。")
        return
    try:
        r = requests.post(DISCORD_WEBHOOK, json={"content": message}, timeout=10)
        log(f"[Discord] 狀態碼: {r.status_code}")
    except Exception as e:
        log(f"[Discord 錯誤] {e}")

def monitor_loop():
    last_sold = None
    log(f"[{get_taiwan_time()}] 背景監控執行緒已啟動，準備抓取: {API_URL}")
    while True:
        now_str = get_taiwan_time()
        try:
            nocache_url = f"{API_URL}?_={int(time.time() * 1000)}"
            res = requests.get(nocache_url, headers=HEADERS, timeout=(15, 30))
            log(f"[{now_str}] HTTP 狀態碼: {res.status_code}")
            res.raise_for_status()
            data = res.json()

            inv_qty = data["variants"][0]["inventory_quantity"]
            sold = abs(inv_qty) if inv_qty < 0 else 0
            current_status["last_check"] = now_str
            current_status["last_error"] = "無"

            if last_sold is None:
                last_sold = sold
                current_status["total_sold"] = sold
                log(f"[{now_str}] 監控啟動成功，初始總銷量: {sold} 張")
                send_discord_notify(
                    f"🟢 **[{TITLE}] Render 雲端監控已啟動**\n"
                    f"時間：`{now_str}`\n"
                    f"目前總銷量：**{sold} 張**"
                )
            elif sold > last_sold:
                diff = sold - last_sold
                last_sold = sold
                current_status["total_sold"] = sold
                msg = f"📈 **{TITLE} 銷量更新**\n時間：`{now_str}`\n新增：**+{diff} 張**\n目前總銷量：**{sold} 張**"
                if diff >= 20:
                    msg = "🚨 **偵測到大單！**\n" + msg
                send_discord_notify(msg)
                log(f"[{now_str}] 新增 +{diff} 張，總銷量: {sold} 張")
            else:
                log(f"[{now_str}] 無新增（回傳 {sold}，目前最高 {last_sold}）")
        except Exception as e:
            err_msg = f"{type(e).__name__}: {e}"
            current_status["last_check"] = now_str
            current_status["last_error"] = err_msg
            log(f"[{now_str}] 抓取錯誤 -> {err_msg}")
        time.sleep(15)

# 確保執行緒只啟動一次
def start_background_thread():
    t = threading.Thread(target=monitor_loop, daemon=True)
    t.start()

start_background_thread()

@app.route("/")
def home():
    return (
        f"{TITLE} 監控運行中！\n"
        f"目前總銷量：{current_status['total_sold']} 張\n"
        f"最後檢查時間：{current_status['last_check']}\n"
        f"最後錯誤訊息：{current_status['last_error']}"
    ), 200, {"Content-Type": "text/plain; charset=utf-8"}

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
