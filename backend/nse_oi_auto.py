import os
import time as t
import random
import requests
from datetime import datetime, time, timedelta

BASE_DIR = r"E:\Project\stockfinder\backend\data\OI"

# NSE API (CSV)
API_URL = (
    "https://www.nseindia.com/api/live-analysis-oi-spurts-underlyings"
    "?type=underlying&csv=true&partialFileName=By-Underlying"
)

# Good headers (NSE blocks simple requests sometimes)
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept": "*/*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.nseindia.com/market-data/oi-spurts",
    "Connection": "keep-alive",
}

# ✅ Your schedule:
# 09:17 one time
# 09:31 -> 15:30 every 15 minutes
SCHEDULE_FIRST = time(9, 17)
SCHEDULE_START = time(9, 25)
SCHEDULE_END   = time(15, 30)
INTERVAL_MIN   = 5


def ts():
    return datetime.now().strftime("%d-%m-%Y %H:%M:%S")


def today_folder():

    folder = os.path.join(
        BASE_DIR,
        datetime.now().strftime("%Y-%m-%d")
    )


    os.makedirs(folder, exist_ok=True)

    return folder


def build_schedule_for_today():
    d = datetime.now().date()

    times = []
    times.append(datetime.combine(d, SCHEDULE_FIRST))

    cur = datetime.combine(d, SCHEDULE_START)
    end = datetime.combine(d, SCHEDULE_END)
    while cur <= end:
        times.append(cur)
        cur += timedelta(minutes=INTERVAL_MIN)

    # remove duplicates if any
    uniq = []
    seen = set()
    for x in times:
        if x not in seen:
            uniq.append(x)
            seen.add(x)
    uniq.sort()
    return uniq


def is_html_or_error(content: bytes) -> bool:
    head = content[:300].lower()
    if b"<!doctype html" in head or b"<html" in head:
        return True
    if b"this site can" in head or b"err_" in head:
        return True
    return False


def download_csv_via_api(save_dir: str) -> str | None:
    s = requests.Session()

    # Step-1: Warm-up homepage (cookies)
    try:
        s.get("https://www.nseindia.com", headers=HEADERS, timeout=15)
    except Exception:
        pass

    # Step-2: Download
    for attempt in range(1, 6):
        try:
            r = s.get(API_URL, headers=HEADERS, timeout=25)
            if r.status_code != 200 or not r.content:
                raise RuntimeError(f"HTTP {r.status_code}")

            if is_html_or_error(r.content):
                raise RuntimeError("Got HTML/error page instead of CSV")

            ddmmyyyy = datetime.now().strftime("%d%m%Y")
            hhmmss = datetime.now().strftime("%H%M%S")
            fname = f"Spurts-in-OI-By-Underlying_{ddmmyyyy}_{hhmmss}.csv"
            path = os.path.join(save_dir, fname)

            with open(path, "wb") as f:
                f.write(r.content)

            return path

        except Exception as e:
            print(f"[{ts()}] ⚠️ Attempt {attempt}/5 failed: {e}")
            t.sleep(2 + random.random() * 2)

    return None


def wait_until(dt_target: datetime):
    while True:
        now = datetime.now()
        if now >= dt_target:
            return
        remaining = (dt_target - now).total_seconds()
        t.sleep(min(1.0, max(0.2, remaining)))


def main():
    print(f"[{ts()}] Starting API downloader (no browser)")
    schedule = build_schedule_for_today()

    # If all scheduled times are already passed, exit
    now = datetime.now()
    future = [x for x in schedule if x >= now]
    if not future:
        print(f"[{ts()}] Schedule already over for today.")
        return

    print(f"[{ts()}] Schedule:")
    for x in future[:8]:
        print("  -", x.strftime("%H:%M:%S"))
    if len(future) > 8:
        print(f"  ... +{len(future)-8} more")

    for run_at in future:
        print(f"[{ts()}] Waiting for {run_at.strftime('%H:%M:%S')}")
        wait_until(run_at)

        folder = today_folder()
        print(f"[{ts()}] Downloading CSV via API...")
        path = download_csv_via_api(folder)

        if path:
            print(f"[{ts()}] ✅ Downloaded: {path}")
        else:
            print(f"[{ts()}] ❌ Failed to download CSV.")

        # small buffer
        t.sleep(1)


if __name__ == "__main__":
    main()