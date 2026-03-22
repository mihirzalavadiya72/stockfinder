# ================= IMPORT =================
import os
import re
from datetime import datetime, timedelta
import pandas as pd
from sector_dictionary import SECTOR_MAP


# ================= SYMBOL =================
def normalize_symbol(sym):
    if pd.isna(sym):
        return ""

    s = str(sym).upper().strip()

    corrections = {
        "RELINCE": "RELIANCE",
        "TATACONSUN": "TATACONSUM"
    }

    return corrections.get(s, s)


# ================= SECTOR =================
def get_sectors(symbol):
    symbol = normalize_symbol(symbol)

    sectors = []
    for sector, stocks in SECTOR_MAP.items():
        if symbol in stocks:
            sectors.append(sector)

    return sectors if sectors else ["OTHER"]


# ================= CLEAN =================
def clean_cols(df):

    df.columns = [str(c).replace('"','').strip() for c in df.columns]
    cols = list(df.columns)

    rename_map = {
        cols[0]: "Symbol",
        "Underlying value": "Price_End"
    }

    if len(cols) >= 3:
        rename_map[cols[1]] = "OI_End"
        rename_map[cols[2]] = "OI_Start"

    df = df.rename(columns=rename_map)

    for c in ["OI_End","OI_Start","Price_End"]:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0)

    return df


# =========================================
def calculate_sector_scope(df_final):

    rows = []

    for sector, stocks in SECTOR_MAP.items():

        for sym in stocks:

            sym = normalize_symbol(sym)

            row = df_final[df_final["Symbol"] == sym]

            if not row.empty:

                r = row.iloc[0]

                if r["Price"] < 40:
                    continue

                rows.append({

                    "Symbol": sym,
                    "Sector": sector,
                    "Price": r["Price"],
                    "Move%": r["Move%"],
                    "Int%": r["Int%"],
                    "Pred%": r["Pred%"],
                    "Trend": r["Trend"],
                    "Alert": r["Alert"],
                    "SortScore": r["SortScore"]

                })

            else:

                rows.append({

                    "Symbol": sym,
                    "Sector": sector,
                    "Price": 0,
                    "Move%": 0,
                    "Int%": 0,
                    "Pred%": 0,
                    "Trend": "",
                    "Alert": "",
                    "SortScore": 0

                })

    sector_df = pd.DataFrame(rows)

    sector_df = sector_df.sort_values("SortScore", ascending=False)

    return sector_df
# ================= FILE LIST =================
def list_csv_files(folder, target_date):

    if not os.path.isdir(folder):
        return []

    files = [
        f for f in os.listdir(folder)
        if f.startswith("Spurts-in-OI-By-Underlying")
        and f.endswith(".csv")
        and target_date in f
    ]

    def file_key(name):
        m = re.search(r'_(\d{8})_(\d{4,6})', name)
        return m.group(1) + m.group(2) if m else name

    files.sort(key=file_key)

    return [os.path.join(folder,f) for f in files]


# ================= CORE =================
def analyze_folder(folder, target_date, top_n=15):

    paths = list_csv_files(folder, target_date)

    if not paths:
        return {"ok":False}, []

    history = []
    master_base = {}
    last_signals = {}
    price_history = {}

    # ---------- BASE (9:15) ----------
    df_915 = clean_cols(pd.read_csv(paths[0]))

    for _, row in df_915.iterrows():

        sym = normalize_symbol(row["Symbol"])
        if not sym or sym == "-":
            continue

        px = row["Price_End"]
        oi = row["OI_Start"]

        if px < 40:
            continue

        master_base[sym] = {
            "Price_Start": float(px),
            "OI_Start": float(oi)
        }

        price_history[sym] = [float(px)]

    # ================= LOOP =================
    for i, path in enumerate(paths):

        if i == 0:
            continue

        df_curr = clean_cols(pd.read_csv(path))

        picks = []

        # ✅ 5 MIN TIME
        current_time = datetime.strptime("09:15","%H:%M") + timedelta(minutes=i*5)
        time_str = current_time.strftime("%I:%M %p")

        for _, row in df_curr.iterrows():

            sym = normalize_symbol(row["Symbol"])
            if not sym or sym == "-":
                continue

            curr_price = float(row["Price_End"])
            oi_end = float(row["OI_End"])

            # FILTER
            if curr_price < 40 or oi_end < 10000:
                continue

            if sym not in master_base:
                master_base[sym] = {
                    "Price_Start": curr_price,
                    "OI_Start": oi_end
                }
                price_history[sym] = [curr_price]
                continue

            base = master_base[sym]

            # ================= CALCULATIONS =================

            base_chg = ((curr_price - base["Price_Start"]) / base["Price_Start"]) * 100

            prev_price = price_history[sym][-1]

            # ✅ SMOOTH MOMENTUM
            if len(price_history[sym]) >= 3:
                prev_prices = price_history[sym][-3:]
                avg_prev = sum(prev_prices) / len(prev_prices)
                int_chg = ((curr_price - avg_prev) / avg_prev) * 100
            else:
                int_chg = ((curr_price - prev_price) / prev_price) * 100

            oi_chg = ((oi_end - base["OI_Start"]) / base["OI_Start"] * 100) if base["OI_Start"] != 0 else 0

            # ================= PREDICTION =================
            dt = 5

            velocity = (curr_price - prev_price) / dt
            accel = 0

            if len(price_history[sym]) >= 2:
                prev2 = price_history[sym][-2]
                accel = (curr_price - 2*prev_price + prev2) / (dt**2)

            pred_price = curr_price + velocity*dt + 0.5*accel*(dt**2)
            pred_pct = ((pred_price - curr_price) / curr_price) * 100 if curr_price != 0 else 0


            # ================= CHANGE 5 & 15 =================

            change_5 = 0
            change_15 = 0

            # 5 MIN CHANGE
            if len(price_history[sym]) >= 1:
                prev_5 = price_history[sym][-1]
                change_5 = ((curr_price - prev_5) / prev_5) * 100 if prev_5 != 0 else 0

            # 15 MIN CHANGE
            if len(price_history[sym]) >= 3:
                prev_15 = price_history[sym][-3]
                change_15 = ((curr_price - prev_15) / prev_15) * 100 if prev_15 != 0 else 0

            # ================= TREND =================
            price_history[sym].append(curr_price)

            trend_alert = ""

            if len(price_history[sym]) >= 4:

                moves = []
                for j in range(-1,-4,-1):
                    p_now = price_history[sym][j]
                    p_prev = price_history[sym][j-1]
                    moves.append(((p_now - p_prev)/p_prev)*100 if p_prev!=0 else 0)

                if all(m >= 0.08 for m in moves):
                    trend_alert = "🚀 CONT. UP"

                elif all(m <= -0.08 for m in moves):
                    trend_alert = "📉 CONT. DN"

            # ================= REVERSAL =================
            curr_signal = "UP" if base_chg >= 0 else "DN"

            bonus = 0
            alert_text = ""

            prev_sig = last_signals.get(sym)

            if prev_sig and prev_sig != curr_signal:
                if abs(base_chg) >= 0.40 and abs(oi_chg) >= 0.30:
                    bonus = 2500
                    alert_text = "⚠️ REVERSAL"

            last_signals[sym] = curr_signal

            # ================= SCORE =================
            score = (
            (0.10 * abs(base_chg)) +
            (0.80 * abs(change_15)) +
            (0.10 * abs(change_5)) +
            bonus
            )
            


            sectors = get_sectors(sym)

            for sec in sectors:
                picks.append({
                    "Symbol": sym,
                    "Sector": sec,
                    "Price": round(curr_price,2),
                    "Move%": round(base_chg,2),
                    "Int%": round(int_chg,2),
                    "Pred%": round(pred_pct,2),
                    "Trend": trend_alert,
                    "Alert": alert_text,
                    "SortScore": score
                })

        if len(picks) == 0:
            continue

        df_picks = pd.DataFrame(picks).sort_values("SortScore", ascending=False)

        df_final = df_picks.drop_duplicates(subset=["Symbol"], keep="first")

        bullish = df_final[df_final["Move%"] > 0].head(top_n)
        bearish = df_final[df_final["Move%"] < 0].head(top_n)

        sector_scope = calculate_sector_scope(df_picks)

        history.append({
            "time_str": time_str,

            "bull_df": bullish.reset_index(drop=True),
            "bear_df": bearish.reset_index(drop=True),

            "full_df": df_final.reset_index(drop=True),

            # ✅ FIX
            "sector_scope": sector_scope.reset_index(drop=True),
            "sector_full_df": sector_scope.reset_index(drop=True)
        })

    meta = {
        "ok": True,
        "latest_time": history[-1]["time_str"] if history else None,
        "files": len(paths)
    }

    return meta, history


    # ======================================================
    # ================= OPTION APEX LOGIC ==================
    # ======================================================

def calculate_apex_from_option_chain(folder):

    if not os.path.isdir(folder):
        return []

    files = [
        f for f in os.listdir(folder)
        if f.startswith("NIFTY_OC_") and f.endswith(".csv")
    ]

    if not files:
        return []

    def file_key(name):
        m = re.search(r'_(\d{8})_(\d{6})\.csv$', name)
        return m.group(1) + m.group(2) if m else name

    files.sort(key=file_key)

    records = []

    prev_call = None
    prev_put = None

    for f in files:

        path = os.path.join(folder, f)

        m = re.search(r'_(\d{8})_(\d{6})\.csv$', f)

        if not m:
            continue

        hhmmss = m.group(2)
        time_str = f"{hhmmss[0:2]}:{hhmmss[2:4]}:{hhmmss[4:6]}"

        try:
            df = pd.read_csv(path, skiprows=2)
        except:
            continue

        df = df.replace(",", "", regex=True)

        call_oi = pd.to_numeric(df.iloc[:,1], errors="coerce").fillna(0)
        strike = pd.to_numeric(df.iloc[:,11], errors="coerce")
        put_oi = pd.to_numeric(df.iloc[:,21], errors="coerce").fillna(0)

        df = df[strike > 0]

        total_call = call_oi.sum()
        total_put  = put_oi.sum()

        if prev_call is None:
            prev_call = total_call
            prev_put = total_put
            continue

        net_call = total_call - prev_call
        net_put  = total_put - prev_put

        apex = net_put - net_call

        color = "green" if apex > 0 else "red"

        records.append({
            "time": time_str,
            "datetime": datetime.strptime(time_str, "%H:%M:%S"),
            "net_call_oi": int(net_call),
            "net_put_oi": int(net_put),
            "apex": int(apex),
            "color": color
        })

        prev_call = total_call
        prev_put = total_put

    df = pd.DataFrame(records)

    if df.empty:
        return []

    df = df.sort_values("datetime")

    return df.to_dict("records")

    if not os.path.isdir(folder):
        return []

    files = [
        f for f in os.listdir(folder)
        if f.startswith("NIFTY_OC_") and f.endswith(".csv")
    ]

    if not files:
        return []

    def file_key(name):

        m = re.search(r'(\d{8})(\d{6})\.csv$', name)

        if m:
            return m.group(1) + m.group(2)

        return name

    files.sort(key=file_key)

    apex_history = []

    prev_call = None
    prev_put = None

    for f in files:

        path = os.path.join(folder, f)

        m = re.search(r'(\d{8})(\d{6})\.csv$', f)

        time_str = "00:00"

        if m:
            hhmmss = m.group(2)
            time_str = f"{hhmmss[0:2]}:{hhmmss[2:4]}:{hhmmss[4:6]}"

        try:

            # IMPORTANT
            df = pd.read_csv(path, skiprows=2)

        except:
            continue

        # remove commas
        df = df.replace(",", "", regex=True)

        # CALL OI (column B)
        call_oi = pd.to_numeric(df.iloc[:,1], errors="coerce").fillna(0)

        # STRIKE (column L)
        strike = pd.to_numeric(df.iloc[:,11], errors="coerce")

        # PUT OI (column V)
        put_oi = pd.to_numeric(df.iloc[:,21], errors="coerce").fillna(0)

        df = df[strike > 0]

        total_call = call_oi.sum()
        total_put  = put_oi.sum()

        if prev_call is None:

            prev_call = total_call
            prev_put = total_put

            apex_history.append({

                "time": time_str,
                "net_call_oi": 0,
                "net_put_oi": 0,
                "apex": 0,
                "color": "green"

            })

            continue

        net_call = total_call - prev_call
        net_put  = total_put - prev_put

        apex = net_put - net_call

        color = "green" if apex > 0 else "red"

        apex_history.append({

            "time": time_str,
            "net_call_oi": int(net_call),
            "net_put_oi": int(net_put),
            "apex": int(apex),
            "color": color

        })

        prev_call = total_call
        prev_put = total_put

    return apex_history