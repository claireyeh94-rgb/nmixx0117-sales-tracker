import csv
import os
import time
import requests
from datetime import datetime, timezone, timedelta
from urllib.parse import quote

path = "應募-270117-nmixx-6th-ep-strange-muse-專輯發行紀念簽名會-in-taipei.json"
API_URL = f"https://www.kmonstar.com.tw/products/{quote(path)}"
CSV_FILE = "nmixx_sales.csv"
DISCORD_WEBHOOK = os.environ.get("DISCORD_WEBHOOK_URL")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

def get_taiwan_time():
    tz = timezone(timedelta(hours=8))
    return datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S")

def send_discord_notify(message):
    if not DISCORD_WEBHOOK:
        return
    try:
        requests.post(DISCORD_WEBHOOK, json={"content": message}, timeout=10)
    except Exception as e:
        print(f"Discord 通知發送失敗: {e}")

def get_last_recorded_sales():
    if not os.path.isfile(CSV_FILE):
        return None
    with open(CSV_FILE, mode="r", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
        if len(rows) > 1:
            return int(rows[-1][1])
    return None

def fetch_and_log(last_sold):
    res = requests.get(API_URL, headers=HEADERS, timeout=15)
    res.raise_for_status()
    data = res.json()

    inv_qty = data["variants"][0]["inventory_quantity"]
    current_sold = abs(inv_qty) if inv_qty < 0 else 0
    now_str = get_taiwan_time()
    diff = (current_sold - last_sold) if last_sold is not None else 0

    file_exists = os.path.isfile(CSV_FILE)
    if diff != 0 or not file_exists:
        with open(CSV_FILE, mode="a", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            if not file_exists:
                writer.writerow(["時間", "累計總銷量", "區間新增銷量"])
            writer.writerow([now_str, current_sold, diff])

        # 只有銷量有變化時才發送 Discord 通知
        if diff > 0:
            msg = f"📈 **NMIXX 簽售銷量更新**\n時間：`{now_str}`\n新增：**+{diff} 張**\n目前總銷量：**{current_sold} 張**"
            # 如果單次跳動超過 20 張，特別標記一下
            if diff >= 20:
                msg = "🚨 **偵測到大單！**\n" + msg
            send_discord_notify(msg)
        elif diff < 0:
            send_discord_notify(f"📉 **銷量減少（可能退單）**\n時間：`{now_str}`\n變化：**{diff} 張**\n目前總銷量：**{current_sold} 張**")

    print(f"[{now_str}] 總銷量: {current_sold} 張 (變化: {diff:+d})")
    return current_sold

def main():
    last_sold = get_last_recorded_sales()
    latest_sold = last_sold
    for i in range(16):
        try:
            latest_sold = fetch_and_log(last_sold)
            last_sold = latest_sold
        except Exception as e:
            print(f"抓取失敗: {e}")
        if i < 15:
            time.sleep(15)
    
    # 跑完 4 分鐘後，就算沒新單也發一次目前總數報平安
    now_str = get_taiwan_time()
    send_discord_notify(f"ℹ️ **定時回報**\n時間：`{now_str}`\n目前總銷量：**{latest_sold} 張**（這段期間無變化）")

if __name__ == "__main__":
    main()
