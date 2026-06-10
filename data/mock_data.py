"""
Mock data generator for ProTerminal India.
In production, replace these with NSE API + Angel SmartAPI calls.
"""
import random
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

# ── NSE F&O Stocks ───────────────────────────────────────────────────────────
NIFTY50 = [
    "RELIANCE","TCS","HDFCBANK","INFY","ICICIBANK","HINDUNILVR","ITC",
    "SBIN","BHARTIARTL","KOTAKBANK","LT","AXISBANK","ASIANPAINT","MARUTI",
    "WIPRO","HCLTECH","ULTRACEMCO","SUNPHARMA","TITAN","BAJFINANCE",
    "NESTLEIND","POWERGRID","TECHM","INDUSINDBK","NTPC","ONGC","JSWSTEEL",
    "GRASIM","ADANIPORTS","BPCL","CIPLA","COALINDIA","DRREDDY","EICHERMOT",
    "HEROMOTOCO","HINDALCO","M&M","TATACONSUM","TATAMOTORS","TATASTEEL",
    "DIVISLAB","BAJAJFINSV","BRITANNIA","HDFCLIFE","SBILIFE","APOLLOHOSP",
    "UPL","BAJAJ-AUTO","VEDL","SHREECEM"
]

INDICES = {
    "NIFTY 50": {"ltp": 22847.55, "chg": 123.40, "pct": 0.54},
    "BANKNIFTY": {"ltp": 48234.90, "chg": -234.60, "pct": -0.48},
    "FINNIFTY": {"ltp": 21456.30, "chg": 87.20, "pct": 0.41},
    "MIDCPNIFTY": {"ltp": 10234.75, "chg": 156.30, "pct": 1.55},
    "SENSEX": {"ltp": 75432.10, "chg": 345.80, "pct": 0.46},
    "INDIA VIX": {"ltp": 13.42, "chg": -0.78, "pct": -5.49},
}

GLOBAL_INDICES = {
    "SGX NIFTY": {"ltp": 22910.0, "chg": 62.0, "pct": 0.27},
    "DOW JONES": {"ltp": 38750.0, "chg": -120.5, "pct": -0.31},
    "NASDAQ": {"ltp": 17234.0, "chg": 89.0, "pct": 0.52},
    "HANG SENG": {"ltp": 17890.0, "chg": -230.0, "pct": -1.27},
    "NIKKEI": {"ltp": 38920.0, "chg": 145.0, "pct": 0.37},
    "FTSE 100": {"ltp": 7890.0, "chg": 23.5, "pct": 0.30},
}

MCX_COMMODITIES = {
    "GOLD": {"ltp": 72450, "unit": "₹/10g", "chg": 320, "pct": 0.44},
    "SILVER": {"ltp": 87234, "unit": "₹/kg", "chg": -456, "pct": -0.52},
    "CRUDEOIL": {"ltp": 6845, "unit": "₹/bbl", "chg": 123, "pct": 1.83},
    "NATURALGAS": {"ltp": 178.5, "unit": "₹/mmBtu", "chg": -3.2, "pct": -1.76},
    "COPPER": {"ltp": 784.5, "unit": "₹/kg", "chg": 12.3, "pct": 1.59},
    "ZINC": {"ltp": 234.8, "unit": "₹/kg", "chg": -4.5, "pct": -1.88},
}

SECTOR_MAP = {
    "RELIANCE":"Energy","TCS":"IT","HDFCBANK":"Banking","INFY":"IT",
    "ICICIBANK":"Banking","HINDUNILVR":"FMCG","ITC":"FMCG","SBIN":"Banking",
    "BHARTIARTL":"Telecom","KOTAKBANK":"Banking","LT":"Infrastructure",
    "AXISBANK":"Banking","ASIANPAINT":"Paint","MARUTI":"Auto",
    "WIPRO":"IT","HCLTECH":"IT","SUNPHARMA":"Pharma","TITAN":"Consumer",
    "BAJFINANCE":"NBFC","NESTLEIND":"FMCG","ONGC":"Energy","TATASTEEL":"Metal",
    "HINDALCO":"Metal","JSWSTEEL":"Metal","CIPLA":"Pharma","DRREDDY":"Pharma",
    "TATAMOTORS":"Auto","M&M":"Auto","HEROMOTOCO":"Auto","BAJAJ-AUTO":"Auto",
}

def _rand_price(base, vol=0.015):
    return round(base * (1 + random.gauss(0, vol)), 2)

def get_quote(symbol: str) -> dict:
    """Simulate a live NSE quote."""
    seed = sum(ord(c) for c in symbol)
    random.seed(seed)
    base = random.uniform(200, 4000)
    random.seed(None)  # unseed for variation

    ltp = _rand_price(base)
    prev = round(ltp * (1 + random.uniform(-0.03, 0.03)), 2)
    chg = round(ltp - prev, 2)
    pct = round(chg / prev * 100, 2)
    vol = random.randint(50000, 5000000)
    oi = random.randint(100000, 10000000) if symbol in NIFTY50[:30] else 0

    return {
        "symbol": symbol,
        "ltp": ltp,
        "prev_close": prev,
        "change": chg,
        "change_pct": pct,
        "open": round(prev * (1 + random.uniform(-0.01, 0.01)), 2),
        "high": round(ltp * (1 + random.uniform(0, 0.02)), 2),
        "low": round(ltp * (1 - random.uniform(0, 0.02)), 2),
        "volume": vol,
        "oi": oi,
        "bid": round(ltp - random.uniform(0.05, 0.5), 2),
        "ask": round(ltp + random.uniform(0.05, 0.5), 2),
        "vwap": round(ltp * (1 + random.uniform(-0.005, 0.005)), 2),
        "52w_high": round(ltp * (1 + random.uniform(0.05, 0.4)), 2),
        "52w_low": round(ltp * (1 - random.uniform(0.05, 0.4)), 2),
        "market_cap": round(ltp * random.randint(1000000, 100000000) / 1e7, 2),
        "sector": SECTOR_MAP.get(symbol, "Others"),
    }

def get_watchlist_data(symbols: list) -> pd.DataFrame:
    rows = []
    for sym in symbols:
        q = get_quote(sym)
        rows.append({
            "Symbol": sym,
            "LTP": f"₹{q['ltp']:,.2f}",
            "Change": f"{q['change']:+.2f}",
            "Chg%": f"{q['change_pct']:+.2f}%",
            "Volume": f"{q['volume']/1e5:.1f}L",
            "High": f"₹{q['high']:,.2f}",
            "Low": f"₹{q['low']:,.2f}",
            "_chg": q["change_pct"],
        })
    return pd.DataFrame(rows)

def get_ohlcv(symbol: str, timeframe: str = "5min", bars: int = 200) -> pd.DataFrame:
    """Generate realistic OHLCV data."""
    seed = sum(ord(c) for c in symbol)
    np.random.seed(seed)
    base = random.uniform(300, 3000)
    np.random.seed(None)

    tf_map = {"1min": 1, "5min": 5, "15min": 15, "1hr": 60, "1day": 1440}
    minutes = tf_map.get(timeframe, 5)

    end = datetime.now().replace(second=0, microsecond=0)
    times = [end - timedelta(minutes=minutes * i) for i in range(bars, 0, -1)]

    closes = [base]
    for _ in range(bars - 1):
        ret = np.random.normal(0.0002, 0.008)
        closes.append(max(closes[-1] * (1 + ret), 1))

    data = []
    for i, (t, c) in enumerate(zip(times, closes)):
        o = closes[i - 1] if i > 0 else c
        h = max(o, c) * (1 + abs(np.random.normal(0, 0.003)))
        l = min(o, c) * (1 - abs(np.random.normal(0, 0.003)))
        v = int(np.random.exponential(200000))
        data.append({"time": t, "open": round(o, 2), "high": round(h, 2),
                      "low": round(l, 2), "close": round(c, 2), "volume": v})

    return pd.DataFrame(data)

def get_option_chain(underlying: str = "NIFTY", expiry_offset_days: int = 0) -> pd.DataFrame:
    """Generate NSE-style option chain."""
    index_prices = {"NIFTY": 22847, "BANKNIFTY": 48235, "FINNIFTY": 21456}
    spot = index_prices.get(underlying, 22847)

    step = 50 if underlying == "NIFTY" else 100
    atm = round(spot / step) * step
    strikes = [atm + step * i for i in range(-10, 11)]

    rows = []
    for k in strikes:
        moneyness = (k - spot) / spot
        iv_ce = max(8, 14 + moneyness * -20 + abs(moneyness) * 5 + random.gauss(0, 0.5))
        iv_pe = max(8, 16 + moneyness * 15 + abs(moneyness) * 5 + random.gauss(0, 0.5))
        dte = max(1, random.randint(1, 30) - expiry_offset_days)

        import math
        # Simplified BS-like price estimate
        sigma_ce = iv_ce / 100
        sigma_pe = iv_pe / 100
        t = dte / 365

        d1_ce = (math.log(spot / k) + 0.5 * sigma_ce ** 2 * t) / (sigma_ce * math.sqrt(t) + 1e-9)
        ce_price = max(0.05, spot * 0.5 * (1 + math.erf(d1_ce / math.sqrt(2))) - k * math.exp(-0.065 * t) * 0.5 * (1 + math.erf((d1_ce - sigma_ce * math.sqrt(t)) / math.sqrt(2))))
        pe_price = max(0.05, k * math.exp(-0.065 * t) * 0.5 * (1 + math.erf(-(d1_ce - sigma_ce * math.sqrt(t)) / math.sqrt(2))) - spot * 0.5 * (1 + math.erf(-d1_ce / math.sqrt(2))))

        ce_oi = random.randint(10000, 5000000)
        pe_oi = random.randint(10000, 5000000)

        rows.append({
            "CE OI": ce_oi,
            "CE OI Chg": random.randint(-200000, 200000),
            "CE Volume": random.randint(1000, 500000),
            "CE IV": round(iv_ce, 2),
            "CE LTP": round(ce_price, 2),
            "CE Chg": round(random.uniform(-50, 50), 2),
            "CE Delta": round(min(0.99, max(0.01, 0.5 + moneyness * -3)), 2),
            "Strike": k,
            "PE Delta": round(min(-0.01, max(-0.99, -0.5 + moneyness * 3)), 2),
            "PE Chg": round(random.uniform(-50, 50), 2),
            "PE LTP": round(pe_price, 2),
            "PE IV": round(iv_pe, 2),
            "PE Volume": random.randint(1000, 500000),
            "PE OI Chg": random.randint(-200000, 200000),
            "PE OI": pe_oi,
            "is_atm": k == atm,
        })

    return pd.DataFrame(rows)

def get_portfolio() -> dict:
    """Simulated portfolio holdings."""
    holdings = [
        {"symbol": "RELIANCE", "qty": 50, "avg": 2456.30, "ltp": 2534.50, "exchange": "NSE"},
        {"symbol": "TCS", "qty": 20, "avg": 3678.00, "ltp": 3812.75, "exchange": "NSE"},
        {"symbol": "HDFCBANK", "qty": 100, "avg": 1598.50, "ltp": 1623.40, "exchange": "NSE"},
        {"symbol": "INFY", "qty": 75, "avg": 1423.00, "ltp": 1389.60, "exchange": "NSE"},
        {"symbol": "KOTAKBANK", "qty": 40, "avg": 1756.00, "ltp": 1823.90, "exchange": "NSE"},
        {"symbol": "BAJFINANCE", "qty": 15, "avg": 6890.00, "ltp": 7234.50, "exchange": "NSE"},
        {"symbol": "ASIANPAINT", "qty": 30, "avg": 3234.00, "ltp": 2987.30, "exchange": "NSE"},
        {"symbol": "SUNPHARMA", "qty": 60, "avg": 1123.00, "ltp": 1267.80, "exchange": "NSE"},
    ]
    for h in holdings:
        h["invested"] = round(h["qty"] * h["avg"], 2)
        h["current"] = round(h["qty"] * h["ltp"], 2)
        h["pnl"] = round(h["current"] - h["invested"], 2)
        h["pnl_pct"] = round(h["pnl"] / h["invested"] * 100, 2)

    total_invested = sum(h["invested"] for h in holdings)
    total_current = sum(h["current"] for h in holdings)
    total_pnl = total_current - total_invested

    positions = [
        {"symbol": "NIFTY 22900 CE", "qty": -2, "avg": 145.0, "ltp": 98.5,
         "type": "OPTIONS", "expiry": "27-Jun-2024", "pnl": 930.0},
        {"symbol": "BANKNIFTY FUT", "qty": 1, "avg": 48100.0, "ltp": 48235.0,
         "type": "FUTURES", "expiry": "27-Jun-2024", "pnl": 5400.0},
        {"symbol": "RELIANCE FUT", "qty": -1, "avg": 2550.0, "ltp": 2534.5,
         "type": "FUTURES", "expiry": "27-Jun-2024", "pnl": 3875.0},
    ]

    return {
        "holdings": holdings,
        "positions": positions,
        "total_invested": total_invested,
        "total_current": total_current,
        "total_pnl": total_pnl,
        "total_pnl_pct": round(total_pnl / total_invested * 100, 2),
        "day_pnl": round(random.uniform(-15000, 25000), 2),
        "available_margin": 245678.50,
        "used_margin": 134567.80,
        "total_margin": 380246.30,
    }

def get_market_depth(symbol: str) -> dict:
    """Level 2 market depth."""
    q = get_quote(symbol)
    ltp = q["ltp"]
    bids, asks = [], []
    for i in range(5):
        bid_price = round(ltp - (i + 1) * random.uniform(0.05, 0.5), 2)
        ask_price = round(ltp + (i + 1) * random.uniform(0.05, 0.5), 2)
        bids.append({"price": bid_price, "qty": random.randint(100, 10000),
                      "orders": random.randint(1, 50)})
        asks.append({"price": ask_price, "qty": random.randint(100, 10000),
                      "orders": random.randint(1, 50)})
    return {"bids": bids, "asks": asks, "ltp": ltp}

def get_fii_dii() -> pd.DataFrame:
    """FII/DII cash market flows."""
    dates = [(datetime.today() - timedelta(days=i)).strftime("%d-%b") for i in range(10, 0, -1)]
    return pd.DataFrame({
        "Date": dates,
        "FII Buy": [round(random.uniform(3000, 12000), 2) for _ in dates],
        "FII Sell": [round(random.uniform(3000, 12000), 2) for _ in dates],
        "DII Buy": [round(random.uniform(2000, 8000), 2) for _ in dates],
        "DII Sell": [round(random.uniform(2000, 8000), 2) for _ in dates],
    }).assign(
        **{
            "FII Net": lambda df: (df["FII Buy"] - df["FII Sell"]).round(2),
            "DII Net": lambda df: (df["DII Buy"] - df["DII Sell"]).round(2),
        }
    )

def get_screener_data() -> pd.DataFrame:
    """Full NSE stock screener data."""
    rows = []
    for sym in NIFTY50:
        q = get_quote(sym)
        rows.append({
            "Symbol": sym,
            "Sector": q["sector"],
            "LTP": q["ltp"],
            "Chg%": q["change_pct"],
            "Volume": q["volume"],
            "Mkt Cap (Cr)": q["market_cap"],
            "RSI": round(random.uniform(20, 80), 1),
            "MACD": round(random.uniform(-10, 10), 2),
            "52W H%": round((q["52w_high"] - q["ltp"]) / q["52w_high"] * 100, 1),
            "52W L%": round((q["ltp"] - q["52w_low"]) / q["52w_low"] * 100, 1),
            "Vol Ratio": round(random.uniform(0.5, 5.0), 2),
            "PE Ratio": round(random.uniform(8, 80), 1),
            "OI Chg%": round(random.uniform(-30, 30), 1),
        })
    return pd.DataFrame(rows)

def get_orders_history() -> pd.DataFrame:
    symbols = random.choices(NIFTY50[:20], k=15)
    orders = []
    for sym in symbols:
        side = random.choice(["BUY", "SELL"])
        status = random.choices(["COMPLETE", "OPEN", "REJECTED", "CANCELLED"],
                                 weights=[60, 20, 10, 10])[0]
        q = get_quote(sym)
        orders.append({
            "Time": (datetime.now() - timedelta(minutes=random.randint(1, 360))).strftime("%H:%M:%S"),
            "Symbol": sym,
            "Type": random.choice(["LIMIT", "MARKET", "SL", "SL-M"]),
            "Side": side,
            "Qty": random.choice([25, 50, 100, 250, 500]),
            "Price": round(q["ltp"] * (1 + random.uniform(-0.01, 0.01)), 2),
            "Avg Price": round(q["ltp"] * (1 + random.uniform(-0.005, 0.005)), 2) if status == "COMPLETE" else "-",
            "Status": status,
        })
    df = pd.DataFrame(orders)
    df = df.sort_values("Time", ascending=False)
    return df
