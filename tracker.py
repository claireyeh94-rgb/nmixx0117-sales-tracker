import csv
import os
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

def main():
    res = requests.get(API_URL, headers=HEADERS, timeout=15)
    res.raise_for_status()
    data = res.json()

    inv_qty = data["variants"][0]["inventory_quantity"]
    current_sold = abs(inv_qty) if inv_qty < 0 else 0
    now_str = get_taiwan_time()

    last_sold = get_last_recorded_sales()
    diff = (current_sold - last_sold) if last_sold is not None else 0

    # 寫入 CSV（如果還沒檔案就先建標題）
    file_exists = os.path.isfile(CSV_FILE)
    with open(CSV_FILE, mode="a", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["時間", "累計總銷量", "區間新增銷量"])
        writer.writerow([now_str, current_sold, diff])

    print(f"[{now_str}] 總銷量: {current_sold} 張 (變化: {diff:+d})")

if __name__ == "__main__":
    main()
