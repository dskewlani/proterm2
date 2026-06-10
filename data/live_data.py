"""
live_data.py — Drop-in replacement for mock_data.py
====================================================
Exposes the EXACT same public API that every page imports:
  NIFTY50, INDICES, GLOBAL_INDICES, MCX_COMMODITIES, SECTOR_MAP
  get_quote(), get_watchlist_data(), get_ohlcv(), get_option_chain(),
  get_portfolio(), get_market_depth(), get_fii_dii(),
  get_screener_data(), get_orders_history()

Data sources:
  • NSE Official API  → indices, quotes, option chain, FII/DII, depth
  • Angel One SmartAPI → holdings, positions, funds, orders, historical OHLCV

Fallback: if either API is unreachable the functions return sensible
empty structures (empty DataFrame / zero-filled dict) and log a warning,
so the UI degrades gracefully instead of crashing.
"""

import logging
import math
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

from data.nse_api import (
    get_nse_indices,
    get_nse_quote,
    get_nse_market_depth,
    get_nse_fii_dii,
    get_nse_nifty50_quotes,
    get_nse_vix,
    parse_option_chain,
)
from data.angel_api import (
    get_angel_holdings,
    get_angel_positions,
    get_angel_funds,
    get_angel_order_book,
    get_angel_historical,
    SYMBOL_TOKENS,
)

logger = logging.getLogger(__name__)

# ── Static reference data (unchanged from original) ───────────────────────────

NIFTY50 = [
    "RELIANCE","TCS","HDFCBANK","INFY","ICICIBANK","HINDUNILVR","ITC",
    "SBIN","BHARTIARTL","KOTAKBANK","LT","AXISBANK","ASIANPAINT","MARUTI",
    "WIPRO","HCLTECH","ULTRACEMCO","SUNPHARMA","TITAN","BAJFINANCE",
    "NESTLEIND","POWERGRID","TECHM","INDUSINDBK","NTPC","ONGC","JSWSTEEL",
    "GRASIM","ADANIPORTS","BPCL","CIPLA","COALINDIA","DRREDDY","EICHERMOT",
    "HEROMOTOCO","HINDALCO","M&M","TATACONSUM","TATAMOTORS","TATASTEEL",
    "DIVISLAB","BAJAJFINSV","BRITANNIA","HDFCLIFE","SBILIFE","APOLLOHOSP",
    "UPL","BAJAJ-AUTO","VEDL","SHREECEM",
]

SECTOR_MAP = {
    "RELIANCE":"Energy","TCS":"IT","HDFCBANK":"Banking","INFY":"IT",
    "ICICIBANK":"Banking","HINDUNILVR":"FMCG","ITC":"FMCG","SBIN":"Banking",
    "BHARTIARTL":"Telecom","KOTAKBANK":"Banking","LT":"Infrastructure",
    "AXISBANK":"Banking","ASIANPAINT":"Paint","MARUTI":"Auto",
    "WIPRO":"IT","HCLTECH":"IT","SUNPHARMA":"Pharma","TITAN":"Consumer",
    "BAJFINANCE":"NBFC","NESTLEIND":"FMCG","ONGC":"Energy","TATASTEEL":"Metal",
    "HINDALCO":"Metal","JSWSTEEL":"Metal","CIPLA":"Pharma","DRREDDY":"Pharma",
    "TATAMOTORS":"Auto","M&M":"Auto","HEROMOTOCO":"Auto","BAJAJ-AUTO":"Auto",
    "NTPC":"Power","POWERGRID":"Power","COALINDIA":"Mining","GRASIM":"Cement",
    "ULTRACEMCO":"Cement","SHREECEM":"Cement","ADANIPORTS":"Ports",
    "BPCL":"Energy","DIVISLAB":"Pharma","BAJAJFINSV":"NBFC","BRITANNIA":"FMCG",
    "HDFCLIFE":"Insurance","SBILIFE":"Insurance","APOLLOHOSP":"Healthcare",
    "INDUSINDBK":"Banking","TECHM":"IT","EICHERMOT":"Auto",
    "TATACONSUM":"FMCG","UPL":"Chemicals","VEDL":"Metal","BHARTIARTL":"Telecom",
}

# MCX symbol to NSE-API-compatible label (used as display label only)
MCX_UNITS = {
    "GOLD":       "₹/10g",
    "SILVER":     "₹/kg",
    "CRUDEOIL":   "₹/bbl",
    "NATURALGAS": "₹/mmBtu",
    "COPPER":     "₹/kg",
    "ZINC":       "₹/kg",
}

# ── Index helpers ─────────────────────────────────────────────────────────────

# Map display name → NSE allIndices key (NSE uses inconsistent casing)
_NSE_INDEX_KEYS = {
    "NIFTY 50":    ["Nifty 50", "NIFTY 50"],
    "BANKNIFTY":   ["Nifty Bank", "NIFTY BANK", "Bank Nifty"],
    "FINNIFTY":    ["Nifty Fin Service", "NIFTY FIN SERVICE", "Nifty Financial Services"],
    "MIDCPNIFTY":  ["NIFTY MIDCAP SELECT", "Nifty Midcap Select"],
    "SENSEX":      ["SENSEX", "S&P BSE SENSEX"],
    "INDIA VIX":   ["India VIX", "INDIA VIX"],
}


def _find_index(raw: dict, candidates: list) -> dict:
    for c in candidates:
        if c in raw:
            return raw[c]
    return {}


def _build_indices(raw: dict) -> dict:
    result = {}
    for display, candidates in _NSE_INDEX_KEYS.items():
        d = _find_index(raw, candidates)
        result[display] = {
            "ltp": d.get("ltp", 0.0),
            "chg": d.get("chg", 0.0),
            "pct": d.get("pct", 0.0),
        }
    return result


def get_live_indices() -> dict:
    """
    Returns INDICES dict — same schema as the old mock constant
    but sourced live from NSE.
    """
    raw = get_nse_indices()
    if not raw:
        return {k: {"ltp": 0.0, "chg": 0.0, "pct": 0.0} for k in _NSE_INDEX_KEYS}
    return _build_indices(raw)


# Expose as module-level dict (populated lazily via property-like call in pages)
# Pages call get_live_indices() rather than reading the constant directly.
INDICES = {}            # populated at first call
GLOBAL_INDICES = {      # static fallback — Yahoo Finance / separate feed needed
    "SGX NIFTY":  {"ltp": 0.0, "chg": 0.0, "pct": 0.0},
    "DOW JONES":  {"ltp": 0.0, "chg": 0.0, "pct": 0.0},
    "NASDAQ":     {"ltp": 0.0, "chg": 0.0, "pct": 0.0},
    "HANG SENG":  {"ltp": 0.0, "chg": 0.0, "pct": 0.0},
    "NIKKEI":     {"ltp": 0.0, "chg": 0.0, "pct": 0.0},
    "FTSE 100":   {"ltp": 0.0, "chg": 0.0, "pct": 0.0},
}
MCX_COMMODITIES = {k: {"ltp": 0.0, "unit": u, "chg": 0.0, "pct": 0.0}
                   for k, u in MCX_UNITS.items()}


# ── Quote ─────────────────────────────────────────────────────────────────────

def _parse_nse_quote(raw: dict, symbol: str) -> dict:
    """Normalise raw NSE quote dict into the app-standard schema."""
    if not raw:
        return _empty_quote(symbol)
    ltp  = float(raw.get("lastPrice",       raw.get("ltp",  0)))
    prev = float(raw.get("previousClose",   raw.get("close", ltp)))
    chg  = float(raw.get("change",          ltp - prev))
    pct  = float(raw.get("pChange",         (chg / prev * 100) if prev else 0))
    return {
        "symbol":      symbol,
        "ltp":         ltp,
        "prev_close":  prev,
        "change":      round(chg, 2),
        "change_pct":  round(pct, 2),
        "open":        float(raw.get("open",       raw.get("openPrice",  ltp))),
        "high":        float(raw.get("intraDayHighLow", {}).get("max",
                             raw.get("dayHigh", raw.get("high", ltp)))),
        "low":         float(raw.get("intraDayHighLow", {}).get("min",
                             raw.get("dayLow",  raw.get("low",  ltp)))),
        "volume":      int(raw.get("totalTradedVolume",
                          raw.get("totalTradedValue", 0))),
        "oi":          int(raw.get("openInterest", 0)),
        "bid":         float(raw.get("bid", ltp - 0.05)),
        "ask":         float(raw.get("ask", ltp + 0.05)),
        "vwap":        float(raw.get("vwap", ltp)),
        "52w_high":    float(raw.get("weekHighLow", {}).get("max",
                             raw.get("high52",  ltp * 1.2))),
        "52w_low":     float(raw.get("weekHighLow", {}).get("min",
                             raw.get("low52",   ltp * 0.8))),
        "market_cap":  float(raw.get("marketCap",  0)),
        "sector":      SECTOR_MAP.get(symbol, "Others"),
    }


def _empty_quote(symbol: str) -> dict:
    return {
        "symbol": symbol, "ltp": 0.0, "prev_close": 0.0,
        "change": 0.0, "change_pct": 0.0, "open": 0.0,
        "high": 0.0, "low": 0.0, "volume": 0, "oi": 0,
        "bid": 0.0, "ask": 0.0, "vwap": 0.0,
        "52w_high": 0.0, "52w_low": 0.0, "market_cap": 0.0,
        "sector": SECTOR_MAP.get(symbol, "Others"),
    }


def get_quote(symbol: str) -> dict:
    """Live NSE quote for a single equity symbol."""
    raw = get_nse_quote(symbol)
    return _parse_nse_quote(raw or {}, symbol)


def get_watchlist_data(symbols: list) -> pd.DataFrame:
    rows = []
    for sym in symbols:
        q = get_quote(sym)
        rows.append({
            "Symbol":  sym,
            "LTP":     f"₹{q['ltp']:,.2f}",
            "Change":  f"{q['change']:+.2f}",
            "Chg%":    f"{q['change_pct']:+.2f}%",
            "Volume":  f"{q['volume']/1e5:.1f}L" if q["volume"] else "0",
            "High":    f"₹{q['high']:,.2f}",
            "Low":     f"₹{q['low']:,.2f}",
            "_chg":    q["change_pct"],
        })
    return pd.DataFrame(rows)


# ── OHLCV ─────────────────────────────────────────────────────────────────────

def get_ohlcv(symbol: str, timeframe: str = "5min", bars: int = 200) -> pd.DataFrame:
    """
    Historical OHLCV from Angel One SmartAPI.
    Falls back to an empty DataFrame with a warning if Angel is not configured.
    """
    df = get_angel_historical(symbol, timeframe, bars)
    if df is not None and not df.empty:
        return df
    # Graceful empty fallback so charts page doesn't crash
    logger.warning("get_ohlcv: no data for %s — Angel API may not be configured.", symbol)
    end = datetime.now()
    tf_min = {"1min":1,"5min":5,"15min":15,"1hr":60,"1day":1440}.get(timeframe, 5)
    times = [end - timedelta(minutes=tf_min * i) for i in range(bars, 0, -1)]
    return pd.DataFrame({
        "time":   times,
        "open":   [0.0] * bars,
        "high":   [0.0] * bars,
        "low":    [0.0] * bars,
        "close":  [0.0] * bars,
        "volume": [0]   * bars,
    })


# ── Option chain ──────────────────────────────────────────────────────────────

def _compute_greeks(spot: float, strike: float, iv: float, dte_days: int,
                    r: float = 0.065, option_type: str = "CE") -> dict:
    """Compute Black-Scholes Delta (others can be added similarly)."""
    try:
        if iv <= 0 or dte_days <= 0 or spot <= 0:
            return {"delta": 0.0}
        sigma = iv / 100
        t = dte_days / 365
        d1 = (math.log(spot / strike) + (r + 0.5 * sigma ** 2) * t) / (sigma * math.sqrt(t))
        from math import erf, sqrt, pi
        nd1 = 0.5 * (1 + erf(d1 / sqrt(2)))
        delta = nd1 if option_type == "CE" else nd1 - 1
        return {"delta": round(delta, 3)}
    except Exception:
        return {"delta": 0.0}


def get_option_chain(underlying: str = "NIFTY", expiry_offset_days: int = 0) -> pd.DataFrame:
    """
    Live NSE option chain parsed into app-standard DataFrame.
    Greeks (delta) are computed from BS formula using NSE's IV values.
    """
    df = parse_option_chain(underlying)
    if df.empty:
        logger.warning("get_option_chain: empty result for %s", underlying)
        return df

    # Determine spot from indices data
    idx = get_live_indices()
    spot_map = {
        "NIFTY":      idx.get("NIFTY 50",   {}).get("ltp", 0),
        "BANKNIFTY":  idx.get("BANKNIFTY",  {}).get("ltp", 0),
        "FINNIFTY":   idx.get("FINNIFTY",   {}).get("ltp", 0),
        "MIDCPNIFTY": idx.get("MIDCPNIFTY", {}).get("ltp", 0),
    }
    spot = spot_map.get(underlying, 0)

    # Estimate DTE from nearest expiry string (format: dd-MMM-yyyy)
    from data.nse_api import get_nse_expiry_dates
    expiries = get_nse_expiry_dates(underlying)
    dte = 7  # default
    if expiries:
        try:
            exp_dt = datetime.strptime(expiries[0], "%d-%b-%Y")
            dte = max(1, (exp_dt - datetime.now()).days)
        except Exception:
            pass

    # Compute deltas
    for idx_row in df.index:
        strike = df.at[idx_row, "Strike"]
        ce_iv  = df.at[idx_row, "CE IV"]
        pe_iv  = df.at[idx_row, "PE IV"]
        df.at[idx_row, "CE Delta"] = _compute_greeks(spot, strike, ce_iv, dte, option_type="CE")["delta"]
        df.at[idx_row, "PE Delta"] = _compute_greeks(spot, strike, pe_iv, dte, option_type="PE")["delta"]

    return df


# ── Portfolio ─────────────────────────────────────────────────────────────────

def _normalise_holding(h: dict) -> dict:
    """Map Angel One holding dict to app-standard schema."""
    ltp  = float(h.get("ltp",            h.get("close", 0)))
    avg  = float(h.get("averageprice",   h.get("averagePrice", 0)))
    qty  = int(h.get("quantity",         h.get("holdingqty", 0)))
    inv  = round(qty * avg, 2)
    cur  = round(qty * ltp, 2)
    pnl  = round(cur - inv, 2)
    return {
        "symbol":   h.get("tradingsymbol", h.get("symbol", "")),
        "qty":      qty,
        "avg":      avg,
        "ltp":      ltp,
        "exchange": h.get("exchange", "NSE"),
        "invested": inv,
        "current":  cur,
        "pnl":      pnl,
        "pnl_pct":  round(pnl / inv * 100, 2) if inv else 0.0,
    }


def _normalise_position(p: dict) -> dict:
    """Map Angel One position dict to app-standard schema."""
    ltp  = float(p.get("ltp",          0))
    avg  = float(p.get("averageprice", 0))
    qty  = int(p.get("netqty",         0))
    pnl  = float(p.get("unrealised",   p.get("pnl", 0)))
    itype = "FUTURES" if "FUT" in p.get("tradingsymbol","").upper() else (
            "OPTIONS" if any(x in p.get("tradingsymbol","").upper() for x in ["CE","PE"]) else "EQUITY")
    return {
        "symbol":  p.get("tradingsymbol", ""),
        "qty":     qty,
        "avg":     avg,
        "ltp":     ltp,
        "type":    itype,
        "expiry":  p.get("expirydate", ""),
        "pnl":     pnl,
    }


def get_portfolio() -> dict:
    """
    Live portfolio from Angel One SmartAPI.
    Returns same schema as old get_portfolio() mock.
    """
    raw_holdings  = get_angel_holdings()  or []
    raw_positions = get_angel_positions() or []
    funds         = get_angel_funds()     or {}

    holdings  = [_normalise_holding(h)  for h in raw_holdings]
    positions = [_normalise_position(p) for p in raw_positions]

    total_invested = sum(h["invested"] for h in holdings)
    total_current  = sum(h["current"]  for h in holdings)
    total_pnl      = total_current - total_invested
    day_pnl        = sum(float(p.get("pnl", 0)) for p in positions)

    net        = float(funds.get("net",          0))
    used       = float(funds.get("utilisedamount",  funds.get("used", 0)))
    available  = float(funds.get("availablecash",   net - used))

    return {
        "holdings":        holdings,
        "positions":       positions,
        "total_invested":  total_invested,
        "total_current":   total_current,
        "total_pnl":       total_pnl,
        "total_pnl_pct":   round(total_pnl / total_invested * 100, 2) if total_invested else 0.0,
        "day_pnl":         day_pnl,
        "available_margin": available,
        "used_margin":      used,
        "total_margin":     net,
    }


# ── Market depth ──────────────────────────────────────────────────────────────

def get_market_depth(symbol: str) -> dict:
    """Live L2 market depth from NSE."""
    depth = get_nse_market_depth(symbol)
    if depth:
        return depth
    q = get_quote(symbol)
    # Graceful empty fallback
    return {
        "bids": [{"price": q["ltp"], "qty": 0, "orders": 0}] * 5,
        "asks": [{"price": q["ltp"], "qty": 0, "orders": 0}] * 5,
        "ltp":  q["ltp"],
    }


# ── FII / DII ─────────────────────────────────────────────────────────────────

def get_fii_dii() -> pd.DataFrame:
    """Live FII/DII data from NSE."""
    df = get_nse_fii_dii()
    if df is not None and not df.empty:
        return df
    logger.warning("get_fii_dii: NSE returned empty data.")
    return pd.DataFrame(columns=["Date","FII Buy","FII Sell","DII Buy","DII Sell","FII Net","DII Net"])


# ── Screener ──────────────────────────────────────────────────────────────────

def _compute_rsi(prices: list, period: int = 14) -> float:
    """Simple RSI from a list of closing prices."""
    if len(prices) < period + 1:
        return 50.0
    deltas = [prices[i] - prices[i-1] for i in range(1, len(prices))]
    gains  = [d if d > 0 else 0 for d in deltas]
    losses = [-d if d < 0 else 0 for d in deltas]
    avg_g  = sum(gains[-period:])  / period
    avg_l  = sum(losses[-period:]) / period
    if avg_l == 0:
        return 100.0
    rs = avg_g / avg_l
    return round(100 - 100 / (1 + rs), 1)


def get_screener_data() -> pd.DataFrame:
    """
    Bulk NSE quotes for Nifty 50 via the stockIndices endpoint,
    enriched with sector and computed RSI (from 1-day OHLCV).
    """
    bulk = get_nse_nifty50_quotes()
    rows = []

    for item in bulk:
        sym  = item.get("symbol", "")
        if not sym or sym == "NIFTY 50":
            continue
        ltp  = float(item.get("lastPrice",      0))
        prev = float(item.get("previousClose",  ltp))
        chg  = float(item.get("change",         ltp - prev))
        pct  = float(item.get("pChange",        (chg / prev * 100) if prev else 0))
        vol  = int(item.get("totalTradedVolume", 0))
        high52 = float(item.get("yearHigh",     ltp))
        low52  = float(item.get("yearLow",      ltp))

        # RSI from daily history (best-effort; skip if Angel not configured)
        hist = get_angel_historical(sym, "1day", 20)
        if hist is not None and not hist.empty and len(hist) >= 15:
            rsi = _compute_rsi(hist["close"].tolist())
            macd_val = round(hist["close"].ewm(span=12).mean().iloc[-1] -
                             hist["close"].ewm(span=26).mean().iloc[-1], 2)
            avg_vol = hist["volume"].mean()
            vol_ratio = round(vol / avg_vol, 2) if avg_vol > 0 else 1.0
        else:
            rsi      = 50.0
            macd_val = 0.0
            vol_ratio = 1.0

        rows.append({
            "Symbol":      sym,
            "Sector":      SECTOR_MAP.get(sym, "Others"),
            "LTP":         ltp,
            "Chg%":        round(pct, 2),
            "Volume":      vol,
            "Mkt Cap (Cr)":float(item.get("marketCap", 0)),
            "RSI":         rsi,
            "MACD":        macd_val,
            "52W H%":      round((high52 - ltp) / high52 * 100, 1) if high52 else 0,
            "52W L%":      round((ltp - low52)  / low52  * 100, 1) if low52  else 0,
            "Vol Ratio":   vol_ratio,
            "PE Ratio":    float(item.get("pe", 0)),
            "OI Chg%":     0.0,   # Not available in equity bulk endpoint
        })

    if not rows:
        logger.warning("get_screener_data: no data returned — NSE API may be unavailable.")
        return pd.DataFrame(columns=[
            "Symbol","Sector","LTP","Chg%","Volume","Mkt Cap (Cr)",
            "RSI","MACD","52W H%","52W L%","Vol Ratio","PE Ratio","OI Chg%"
        ])

    return pd.DataFrame(rows)


# ── Order history ─────────────────────────────────────────────────────────────

def get_orders_history() -> pd.DataFrame:
    """Today's order book from Angel One SmartAPI."""
    raw = get_angel_order_book() or []
    rows = []
    for o in raw:
        rows.append({
            "Time":      o.get("updatetime",    o.get("ordertime", "")),
            "Symbol":    o.get("tradingsymbol", ""),
            "Type":      o.get("ordertype",     ""),
            "Side":      o.get("transactiontype",""),
            "Qty":       int(o.get("quantity",  0)),
            "Price":     float(o.get("price",   0)),
            "Avg Price": float(o.get("averageprice", 0)) or "-",
            "Status":    o.get("status", "").upper(),
        })
    if not rows:
        return pd.DataFrame(columns=["Time","Symbol","Type","Side","Qty","Price","Avg Price","Status"])
    df = pd.DataFrame(rows)
    df = df.sort_values("Time", ascending=False).reset_index(drop=True)
    # Normalise status labels to match UI expectations
    status_map = {
        "COMPLETE": "COMPLETE", "OPEN": "OPEN",
        "REJECTED": "REJECTED", "CANCELLED": "CANCELLED",
        "PENDING":  "OPEN",     "TRIGGER PENDING": "OPEN",
    }
    df["Status"] = df["Status"].map(lambda s: status_map.get(s, s))
    return df
