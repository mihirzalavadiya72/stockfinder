import os
import time
import glob
import shutil
import random
from datetime import datetime, time as dtime

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager


# ---------------- SETTINGS ----------------

BASE_DIR = r"E:\Project\stockfinder\backend\data\"

TEMP_DIR = os.path.join(BASE_DIR, "TEMP")
FINAL_DIR = os.path.join(BASE_DIR, "OPTION_CHAIN")

START_TIME = dtime(9,16)
END_TIME   = dtime(15,32)

INTERVAL = 180   # 3 minutes


os.makedirs(TEMP_DIR, exist_ok=True)
os.makedirs(FINAL_DIR, exist_ok=True)


# ---------------- DATE FOLDER ----------------

def today_folder():

    folder = os.path.join(
        FINAL_DIR,
        datetime.now().strftime("%Y-%m-%d")
    )

    os.makedirs(folder, exist_ok=True)

    return folder


# ---------------- BROWSER ----------------

def setup_browser():

    options = webdriver.ChromeOptions()

    prefs = {
        "download.default_directory": TEMP_DIR,
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "safebrowsing.enabled": True
    }

    options.add_experimental_option("prefs", prefs)

    # invisible chrome
    options.add_argument("--window-position=-2000,0")
    options.add_argument("--disable-blink-features=AutomationControlled")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )

    return driver


# ---------------- FIND NEW FILE ----------------

def get_new_file(before):

    files = set(glob.glob(os.path.join(TEMP_DIR, "*.csv")))

    new_files = files - before

    if new_files:
        return new_files.pop()

    return None


# ---------------- DOWNLOAD ----------------

def download_csv(driver):

    driver.get("https://www.nseindia.com")
    time.sleep(3)

    driver.get("https://www.nseindia.com/option-chain")

    wait = WebDriverWait(driver, 60)

    print("Waiting table load...")

    wait.until(
        EC.presence_of_element_located((By.ID,"downloadOCTable"))
    )

    btn = wait.until(
        EC.element_to_be_clickable((By.ID,"downloadOCTable"))
    )

    time.sleep(2)

    before_files = set(glob.glob(os.path.join(TEMP_DIR, "*.csv")))

    print("Click download")

    driver.execute_script("arguments[0].click();", btn)

    for _ in range(60):

        time.sleep(1)

        new_file = get_new_file(before_files)

        if new_file:

            size = os.path.getsize(new_file)

            # ignore empty NSE files
            if size < 5000:
                print("Bad download (empty file) - retrying")
                os.remove(new_file)
                return None

            return new_file

    return None


# ---------------- MARKET TIME ----------------

def market_open():

    now = datetime.now().time()

    return START_TIME <= now <= END_TIME


# ---------------- MAIN LOOP ----------------

def main():

    print("========================================")
    print("   Ultra Stable NSE Option Downloader")
    print("========================================")

    download_count = 0

    while True:


        # MARKET TIME CHECK
        if not market_open():
            print("Market closed. Waiting...")
            time.sleep(60)
            continue


        print("\nDownloading:", datetime.now().strftime("%H:%M:%S"))

        driver = setup_browser()

        try:

            file = download_csv(driver)

            if not file:

                print("Download failed")

            else:

                newname = datetime.now().strftime(
                    "NIFTY_OC_%d%m%Y_%H%M%S.csv"
                )

                final_path = os.path.join(
                    today_folder(),
                    newname
                )

                shutil.move(file, final_path)

                print("Saved:", final_path)

        except Exception as e:

            print("Error:", e)

        finally:

            driver.quit()

        download_count += 1

        # random delay (anti-block)
        delay = INTERVAL + random.randint(10,30)

        print("Waiting", delay, "seconds...")

        time.sleep(delay)


# ---------------- START ----------------

if __name__ == "__main__":
    main()