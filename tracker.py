import csv
import os
import time
import requests
from datetime import datetime, timezone, timedelta
from urllib.parse import quote

path = "應募-270117-nmixx-6th-ep-strange-muse-專輯發行紀念簽名會-in-taipei.json"
API_URL = f"https://www.kmonstar.com.tw/products/{quote(path)}"
CSV_FILE = "nmixx_sales.csv"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

def get_taiwan_time():
    tz = timezone(timedelta(hours=8))
    return datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S")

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
    # 如果不想塞滿一堆「0 變化」的列，可以把下面 if diff != 0 打開；想每 15 秒都留紀錄就保持原樣
    with open(CSV_FILE, mode="a", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["時間", "累計總銷量", "區間新增銷量"])
        if diff != 0 or not file_exists:
            writer.writerow([now_str, current_sold, diff])

    print(f"[{now_str}] 總銷量: {current_sold} 張 (變化: {diff:+d})")
    return current_sold

def main():
    last_sold = get_last_recorded_sales()
    # 每次排程叫醒時，每 15 秒抓一次，總共跑 16 次（約 4 分鐘），然後一次存檔
    for i in range(16):
        try:
            last_sold = fetch_and_log(last_sold)
        except Exception as e:
            print(f"抓取失敗: {e}")
        if i < 15:
            time.sleep(15)

if __name__ == "__main__":
    main()
