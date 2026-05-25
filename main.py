import asyncio
import yfinance as yf
import pandas as pd
import ta
from telegram import Bot
from datetime import datetime, timedelta
import pytz

# ====================================
# TELEGRAM SETTINGS
# ====================================

TOKEN = "8954212814:AAHGIp4mxbKbFHn70uulbXGRNcy1ROJhCm0"
CHAT_ID = "8241640506"

bot = Bot(token=TOKEN)

# ====================================
# INDIA TIME
# ====================================

IST = pytz.timezone("Asia/Kolkata")

# ====================================
# LIVE FOREX PAIRS
# ====================================

LIVE_PAIRS = {

    "EURUSD": "EURUSD=X",
    "GBPUSD": "GBPUSD=X",
    "EURGBP": "EURGBP=X",
    "EURJPY": "EURJPY=X",
    "AUDUSD": "AUDUSD=X",
    "USDJPY": "JPY=X",
    "USDCAD": "CAD=X",
    "GBPJPY": "GBPJPY=X",
    "NZDUSD": "NZDUSD=X"

}

# ====================================
# TELEGRAM MESSAGE
# ====================================

async def send_telegram(message):

    try:

        await bot.send_message(
            chat_id=CHAT_ID,
            text=message
        )

    except Exception as e:

        print("TELEGRAM ERROR:", e)

# ====================================
# GET LIVE DATA
# ====================================

def get_data(symbol, interval, period):

    try:

        df = yf.download(
            tickers=symbol,
            interval=interval,
            period=period,
            progress=False,
            auto_adjust=True
        )

        if df.empty:
            return None

        # Fix multi-index columns

        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        return df

    except Exception as e:

        print("DATA ERROR:", e)
        return None

# ====================================
# ANALYSIS STRATEGY
# ====================================

def analyze_pair(pair_name, symbol):

    try:

        # ==========================
        # DOWNLOAD DATA
        # ==========================

        df1 = get_data(symbol, "1m", "1d")
        df5 = get_data(symbol, "5m", "5d")

        if df1 is None or df5 is None:
            return None

        # ==========================
        # CLOSE PRICE
        # ==========================

        close1 = df1["Close"].astype(float)
        close5 = df5["Close"].astype(float)

        # ==========================
        # RSI
        # ==========================

        rsi1 = ta.momentum.RSIIndicator(close1, window=14).rsi().iloc[-1]
        rsi5 = ta.momentum.RSIIndicator(close5, window=14).rsi().iloc[-1]

        # ==========================
        # EMA
        # ==========================

        ema_fast_1 = ta.trend.EMAIndicator(
            close1,
            window=9
        ).ema_indicator().iloc[-1]

        ema_slow_1 = ta.trend.EMAIndicator(
            close1,
            window=21
        ).ema_indicator().iloc[-1]

        ema_fast_5 = ta.trend.EMAIndicator(
            close5,
            window=9
        ).ema_indicator().iloc[-1]

        ema_slow_5 = ta.trend.EMAIndicator(
            close5,
            window=21
        ).ema_indicator().iloc[-1]

        # ==========================
        # MACD
        # ==========================

        macd = ta.trend.MACD(close1)

        macd_line = macd.macd().iloc[-1]
        signal_line = macd.macd_signal().iloc[-1]

        # ==========================
        # BUY SIGNAL
        # ==========================

        if (
            rsi1 > 55 and
            rsi5 > 55 and
            ema_fast_1 > ema_slow_1 and
            ema_fast_5 > ema_slow_5 and
            macd_line > signal_line
        ):

            return "UP"

        # ==========================
        # SELL SIGNAL
        # ==========================

        if (
            rsi1 < 45 and
            rsi5 < 45 and
            ema_fast_1 < ema_slow_1 and
            ema_fast_5 < ema_slow_5 and
            macd_line < signal_line
        ):

            return "DOWN"

        return None

    except Exception as e:

        print(f"ERROR {pair_name}: {e}")
        return None

# ====================================
# MAIN BOT
# ====================================

async def run_bot():

    print("================================")
    print("LIVE FOREX BOT STARTED")
    print("================================")

    while True:

        try:

            signal_found = False

            for pair_name, symbol in LIVE_PAIRS.items():

                direction = analyze_pair(pair_name, symbol)

                if direction:

                    signal_found = True

                    now = datetime.now(IST)

                    # ======================
                    # ENTRY AFTER 2 MIN
                    # ======================

                    entry_time = now + timedelta(minutes=2)

                    # ======================
                    # EXPIRY AFTER 5 MIN
                    # ======================

                    expiry_time = entry_time + timedelta(minutes=5)

                    entry_str = entry_time.strftime("%I:%M %p")
                    expiry_str = expiry_time.strftime("%I:%M %p")

                    # ======================
                    # SEND SIGNAL
                    # ======================

                    signal_message = f"""
📊 Asset : {pair_name}

🕒 Signal Time : {now.strftime('%I:%M:%S %p')}

⏰ Entry Time : {entry_str}

⌛ Expiry Time : {expiry_str}

📈 Direction : {direction} {'⬆️' if direction == 'UP' else '⬇️'}

🔥 Accuracy : HIGH

⚡ Strategy :
EMA + RSI + MACD + Trend Confirmation
"""

                    await send_telegram(signal_message)

                    print(f"SIGNAL SENT: {pair_name} {direction}")

                    # ======================
                    # WAIT FOR ENTRY
                    # ======================

                    wait_entry = (
                        entry_time - datetime.now(IST)
                    ).total_seconds()

                    if wait_entry > 0:
                        await asyncio.sleep(wait_entry)

                    # ======================
                    # ENTRY PRICE
                    # ======================

                    entry_df = get_data(symbol, "1m", "1d")

                    if entry_df is None:
                        continue

                    entry_price = float(
                        entry_df["Close"].iloc[-1]
                    )

                    print("ENTRY PRICE:", entry_price)

                    # ======================
                    # WAIT FOR EXPIRY
                    # ======================

                    wait_expiry = (
                        expiry_time - datetime.now(IST)
                    ).total_seconds()

                    if wait_expiry > 0:
                        await asyncio.sleep(wait_expiry)

                    # ======================
                    # EXIT PRICE
                    # ======================

                    exit_df = get_data(symbol, "1m", "1d")

                    if exit_df is None:
                        continue

                    exit_price = float(
                        exit_df["Close"].iloc[-1]
                    )

                    print("EXIT PRICE:", exit_price)

                    # ======================
                    # RESULT
                    # ======================

                    result = "LOSS ❌"

                    if direction == "UP":

                        if exit_price > entry_price:
                            result = "WIN ✅"

                    if direction == "DOWN":

                        if exit_price < entry_price:
                            result = "WIN ✅"

                    # ======================
                    # SEND RESULT
                    # ======================

                    result_message = f"""
🏁 Trade Finished

📊 Pair : {pair_name}

📈 Direction : {direction}

💰 Entry Price : {round(entry_price, 5)}

💰 Exit Price : {round(exit_price, 5)}

📊 Result : {result}
"""

                    await send_telegram(result_message)

                    print(result)

                    # ======================
                    # ONLY ONE SIGNAL
                    # ======================

                    break

            if not signal_found:

                print("NO STRONG SIGNAL FOUND")

            await asyncio.sleep(30)

        except Exception as e:

            print("MAIN LOOP ERROR:", e)

            await asyncio.sleep(10)

# ====================================
# START BOT
# ====================================

asyncio.run(run_bot())