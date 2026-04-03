import yfinance as yf
import pandas as pd
from datetime import datetime, time as dt_time, timedelta
import warnings
import requests
import os
import time
import pytz
from dotenv import load_dotenv

warnings.filterwarnings("ignore")

# Load environment variables from local .env
load_dotenv()

BOT_TOKEN = os.getenv("TG_BOT_TOKEN")
CHAT_ID = os.getenv("TG_CHAT_ID")

def send_telegram_message(message):
    """Sends a message to the configured Telegram bot."""
    if not BOT_TOKEN or not CHAT_ID:
        print("[Error] Telegram credentials not found in .env")
        return

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": message,
        "parse_mode": "HTML"
    }
    try:
        response = requests.post(url, json=payload)
        if response.status_code == 200:
            print("[Success] Telegram message sent.")
        else:
            print(f"[Error] Failed to send Telegram message: {response.text}")
    except Exception as e:
        print(f"[Exception] Failed to send Telegram message: {e}")

# Nifty 50 stock symbols (NSE) - Updated for accuracy
NIFTY50_SYMBOLS = [
    "RELIANCE", "TCS", "HDFCBANK", "BHARTIARTL", "ICICIBANK",
    "INFY", "SBIN", "HINDUNILVR", "ITC", "BAJFINANCE",
    "LT", "HCLTECH", "MARUTI", "SUNPHARMA", "ADANIENT",
    "KOTAKBANK", "TITAN", "WIPRO", "ONGC", "NTPC",
    "POWERGRID", "NESTLEIND", "ULTRACEMCO", "BAJAJFINSV", "TECHM",
    "AXISBANK", "ASIANPAINT", "HDFCLIFE", "TATAMOTORS", "JSWSTEEL",
    "TATASTEEL", "M&M", "COALINDIA", "CIPLA", "DRREDDY",
    "DIVISLAB", "ADANIPORTS", "INDUSINDBK", "BRITANNIA", "EICHERMOT",
    "GRASIM", "HEROMOTOCO", "BPCL", "TATACONSUM", "APOLLOHOSP",
    "BAJAJ-AUTO", "SBILIFE", "SHRIRAMFIN", "BEL", "HINDALCO"
]

TARGET_TIME = "09:25"

def fetch_top_gainers():
    # Use Indian Standard Time (IST) for real-time monitoring
    ist = pytz.timezone('Asia/Kolkata')
    now_dt = datetime.now(ist)
    TARGET_DATE = now_dt.strftime("%Y-%m-%d")
    NEXT_DATE = (now_dt + timedelta(days=1)).strftime("%Y-%m-%d")
    
    print(f"\n[{now_dt.strftime('%H:%M:%S')} IST] Fetching 1-min intraday data for Nifty50 on {TARGET_DATE} at {TARGET_TIME} IST...")

    results = []
    failed = []

    for symbol in NIFTY50_SYMBOLS:
        ticker = f"{symbol}.NS"
        try:
            # Fetch most recent intraday data (better than hardcoded dates)
            df = yf.download(
                ticker,
                period="5d",
                interval="1m",
                progress=False,
                auto_adjust=True
            )

            if df.empty:
                failed.append(symbol)
                continue

            # Flatten MultiIndex columns if present
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)

            # Convert index to IST (UTC+5:30)
            df.index = df.index.tz_convert("Asia/Kolkata")

            # Filter to target date
            df_day = df[df.index.date == pd.Timestamp(TARGET_DATE).date()]

            if df_day.empty:
                failed.append(symbol)
                continue

            # Get the open price (9:15 AM candle — market open)
            open_candle = df_day[df_day.index.strftime("%H:%M") == "09:15"]
            # Get the 9:25 AM candle
            target_candle = df_day[df_day.index.strftime("%H:%M") == TARGET_TIME]

            if open_candle.empty or target_candle.empty:
                # Fallback: use first candle as open
                open_price = float(df_day["Open"].iloc[0])
                # Find nearest candle to 9:25
                target_candles = df_day[df_day.index.strftime("%H:%M") <= TARGET_TIME]
                if target_candles.empty:
                    failed.append(symbol)
                    continue
                target_price = float(target_candles["Close"].iloc[-1])
            else:
                open_price = float(open_candle["Open"].iloc[0])
                target_price = float(target_candle["Close"].iloc[0])

            if open_price == 0:
                failed.append(symbol)
                continue

            pct_change = ((target_price - open_price) / open_price) * 100

            results.append({
                "Symbol": symbol,
                "Open (9:15)": round(open_price, 2),
                f"Price ({TARGET_TIME})": round(target_price, 2),
                "% Change": round(pct_change, 4)
            })

        except Exception as e:
            failed.append(symbol)

    if not results:
        print("No data fetched.")
        return

    # Sort by % Change descending
    results_df = pd.DataFrame(results).sort_values("% Change", ascending=False).reset_index(drop=True)
    results_df.index += 1  # 1-based rank

    print("=" * 60)
    print(f"  TOP 2 GAINERS IN NIFTY50 AT {TARGET_TIME} AM on {TARGET_DATE}")
    print("=" * 60)
    top2 = results_df.head(2)
    
    telegram_msg = f"<b>🚀 Nifty 50 Top 2 Gainers at {TARGET_TIME} AM</b>\n<i>Date: {TARGET_DATE}</i>\n"
    
    for _, row in top2.iterrows():
        print(f"\n  🟢 {row['Symbol']}")
        print(f"     Open (9:15 AM) : ₹{row['Open (9:15)']}")
        print(f"     Price (9:25 AM): ₹{row[f'Price ({TARGET_TIME})']}")
        print(f"     Change         : +{row['% Change']}%")
        
        telegram_msg += f"\n🟢 <b>{row['Symbol']}</b>\n"
        telegram_msg += f"• Open (9:15): ₹{row['Open (9:15)']}\n"
        telegram_msg += f"• Price ({TARGET_TIME}): ₹{row[f'Price ({TARGET_TIME})']}\n"
        telegram_msg += f"• Change: <b>+{row['% Change']}%</b>\n"

    print("\n" + "=" * 60)
    print("\nFull Leaderboard (Top 10):")
    print(results_df.head(10).to_string())

    if failed:
        print(f"\n[Note] Could not fetch data for {len(failed)} symbols: {', '.join(failed[:10])}{'...' if len(failed)>10 else ''}")

    # Send Notification
    send_telegram_message(telegram_msg)

def wait_until_0925():
    ist = pytz.timezone('Asia/Kolkata')
    print(f"Bot started. Waiting for {TARGET_TIME} AM IST to trigger...")
    while True:
        # Get current time in Indian Standard Time (IST)
        now = datetime.now(ist)
        
        # Check if current time is exactly 09:25 AM IST
        if now.strftime("%H:%M") == TARGET_TIME:
            fetch_top_gainers()
            # Wait for 61 seconds to avoid multiple triggers in the same minute
            time.sleep(61)
        
        # Keep alive - check every 30 seconds
        time.sleep(30)

if __name__ == "__main__":
    wait_until_0925()

