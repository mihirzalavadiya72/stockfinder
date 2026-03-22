from fastapi import FastAPI
from fastapi import WebSocket
import asyncio
from datetime import datetime
import os
import pandas as pd
import requests

import market_analyzer

app = FastAPI()

# ---------------- BASE PATH ----------------
BASE_DIR = r"E:\Project\stockfinder\backend"

OI_PATH = os.path.join(BASE_DIR, "data", "OI")
OPTION_PATH = os.path.join(BASE_DIR, "data", "OPTION_CHAIN")


# ---------------- HELPER ----------------
def get_date_folder(base, date):
    return os.path.join(
        base,
        f"{date[4:]}-{date[2:4]}-{date[:2]}"
    )


def get_latest_folder(base_path):
    if not os.path.exists(base_path):
        return None

    folders = [
        f for f in os.listdir(base_path)
        if os.path.isdir(os.path.join(base_path, f))
    ]

    if not folders:
        return None

    folders.sort(reverse=True)
    return os.path.join(base_path, folders[0])


def resolve_date_folder(date: str = None, base_path: str = OI_PATH):
    try:
        if date:
            folder = get_date_folder(base_path, date)
        else:
            folder = get_latest_folder(base_path)

            if folder:
                folder_name = os.path.basename(folder)
                parts = folder_name.split("-")

                if len(parts) == 3:
                    date = f"{parts[2]}{parts[1]}{parts[0]}"
                else:
                    return None, None, f"Invalid folder name: {folder_name}"
            else:
                return None, None, "No data folder found"

        if not folder or not os.path.exists(folder):
            return None, None, f"Folder not found: {folder}"

        return folder, date, None

    except Exception as e:
        return None, None, f"Error resolving folder: {str(e)}"


# ---------------- SECTOR SUMMARY ----------------
def calculate_sector_summary(df):
    sectors = []

    for sec in df["Sector"].dropna().unique():
        sec_df = df[df["Sector"] == sec]

        total = len(sec_df)
        up = len(sec_df[sec_df["Move%"] > 0])
        down = len(sec_df[sec_df["Move%"] < 0])

        up_pct = (up / total * 100) if total else 0
        down_pct = (down / total * 100) if total else 0

        sectors.append({
            "sector": sec,
            "up_pct": round(up_pct, 1),
            "down_pct": round(down_pct, 1),
            "net": round(up_pct - down_pct, 1)
        })

    sectors.sort(key=lambda x: x["net"], reverse=True)

    return sectors


# ======================================================
# ================= MARKET PULSE API ====================
# ======================================================
@app.get("/market-pulse")
def market_pulse(
    date: str = None,
    time: str = None,
    sector: str = "ALL",
    top_n: int = 15
):
    folder, date, error = resolve_date_folder(date, OI_PATH)

    if error:
        return {"error": error}

    meta, history = market_analyzer.analyze_folder(folder, date, top_n=top_n)

    if not meta.get("ok") or not history:
        return {
            "error": "No data found",
            "debug": {"folder": folder, "date": date}
        }

    # ALL TIMES
    time_options = [h["time_str"] for h in history]

    # SELECT TIME
    if not time:
        selected = history[-1]
    else:
        selected = next(
            (h for h in history if h["time_str"] == time),
            history[-1]
        )

    df = selected["full_df"]

    # SECTOR FILTER
    if sector != "ALL":
        df = df[df["Sector"] == sector]

    # SPLIT LOGIC
    if sector == "ALL":
        bull = df[df["Move%"] > 0].sort_values("SortScore", ascending=False).head(top_n)
        bear = df[df["Move%"] < 0].sort_values("SortScore", ascending=False).head(top_n)
    else:
        bull = df[df["Move%"] > 0].sort_values("SortScore", ascending=False)
        bear = df[df["Move%"] < 0].sort_values("SortScore", ascending=False)

    # STRENGTH
    bull_strength = df[df["Move%"] > 0]["SortScore"].sum()
    bear_strength = abs(df[df["Move%"] < 0]["SortScore"].sum())

    signal = "NEUTRAL"

    if bull_strength > bear_strength * 1.3:
        signal = "STRONG BULL"
    elif bear_strength > bull_strength * 1.3:
        signal = "STRONG BEAR"
    elif bull_strength > bear_strength:
        signal = "BULLISH"
    elif bear_strength > bull_strength:
        signal = "BEARISH"

    response = {
        "ok": True,
        "time": selected["time_str"],
        "time_options": time_options,
        "total": len(df),
        "sector_summary": calculate_sector_summary(df),
        "bull_strength": round(bull_strength, 2),
        "bear_strength": round(bear_strength, 2),
        "bull": bull.to_dict("records"),
        "bear": bear.to_dict("records"),
        "signal": signal,
    }

    # asyncio.create_task(broadcast_market(response))

    return response


# ======================================================
# ================= SECTOR SCOPE API ====================
# ======================================================
@app.get("/sector-scope")
def sector_scope(
    date: str = None,
    time: str = None
):
    folder, date, error = resolve_date_folder(date, OI_PATH)

    if error:
        return {"error": error}

    meta, history = market_analyzer.analyze_folder(folder, date, top_n=15)

    if not meta.get("ok") or not history:
        return {"error": "No data found"}

    time_options = [h["time_str"] for h in history]

    if not time:
        selected = history[-1]
    else:
        selected = next(
            (h for h in history if h["time_str"] == time),
            history[-1]
        )

    df = selected["sector_full_df"]

    # TOP SECTOR LOGIC (FIXED)
    sector_scores = []

    for sec in df["Sector"].dropna().unique():
        sec_df = df[df["Sector"] == sec]

        momentum = sec_df["Move%"].mean() if not sec_df.empty else 0

        sector_scores.append({
            "sector": sec,
            "momentum": round(momentum, 2)
        })

    sector_scores.sort(key=lambda x: x["momentum"], reverse=True)

    top_bull = sector_scores[0] if sector_scores else None
    top_bear = sector_scores[-1] if sector_scores else None

    return {
        "ok": True,
        "time": selected["time_str"],
        "time_options": time_options,

        "top_bull": top_bull,
        "top_bear": top_bear,

        "data": df.to_dict("records")
    }


# ======================================================
# ================= NIFTY API ===========================
# ======================================================
@app.get("/nifty")
def nifty(date: str = None):
    folder, date, error = resolve_date_folder(date, OPTION_PATH)

    if error:
        return {"error": error}

    data = market_analyzer.calculate_apex_from_option_chain(folder)

    if not data:
        return {"error": "No data"}

    return {
        "ok": True,
        "data": data,
        "latest": data[-1] if data else None
    }

from fastapi import WebSocket
import asyncio

clients = []

@app.websocket("/ws/market")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    clients.append(websocket)

    try:
        while True:
            await asyncio.sleep(1)
    except:
        clients.remove(websocket)

async def broadcast_market(data):
    for client in clients:
        try:
            await client.send_json(data)
        except:
            pass

import requests

def get_nifty_price():
    try:
        url = "https://www.nseindia.com/api/equity-stockIndices?index=NIFTY%2050"

        headers = {
            "User-Agent": "Mozilla/5.0"
        }

        r = requests.get(url, headers=headers, timeout=5)
        data = r.json()

        nifty = data["data"][0]

        return {
            "price": nifty["lastPrice"],
            "change": nifty["change"],
            "pChange": nifty["pChange"]
        }

    except:
        return None