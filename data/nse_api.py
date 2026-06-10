"""
NSE Official API Client
=======================
Wraps https://www.nseindia.com/api endpoints.

NSE requires a browser-like session (cookies + headers) to accept requests.
This client initialises a requests.Session, hits the home page once to
obtain the necessary cookies, then makes all subsequent API calls inside
that session.  The session is cached in Streamlit's session_state so it
does not re-authenticate on every widget interaction.

Rate limiting: a configurable inter-request delay (default 0.35 s) plus
a simple in-process TTL cache prevents hammering the endpoint.
"""

import time
import logging
from datetime import datetime, timedelta
from typing import Optional
import requests
import pandas as pd
import streamlit as st

logger = logging.getLogger(__name__)

NSE_BASE   = "https://www.nseindia.com/api"
NSE_HOME   = "https://www.nseindia.com"
HEADERS    = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/125.0.0.0 Safari/537.36"
    ),
    "Accept":          "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Referer":         "https://www.nseindia.com/",
    "Connection":      "keep-alive",
    "DNT":             "1",
}
REQUEST_DELAY = 0.35
CACHE_TTL     = 15

_cache: dict = {}

def _cached(key: str, fn, ttl: int = CACHE_TTL):
    now = time.time()
    if key in _cache:
        ts, val = _cache[key]
        if now - ts < ttl:
            return val
    val = fn()
    _cache[key] = (now, val)
    return val


def _get_session() -> requests.Session:
    if "nse_session" not in st.session_state or st.session_state.get("nse_session") is None:
        sess = requests.Session()
        sess.headers.update(HEADERS)
        try:
            sess.get(NSE_HOME, timeout=10)
            time.sleep(REQUEST_DELAY)
            sess.get(f"{NSE_HOME}/market-data/live-equity-market", timeout=10)
            time.sleep(REQUEST_DELAY)
        except Exception as exc:
            logger.warning("NSE session priming failed: %s", exc)
        st.session_state["nse_session"] = sess
    return st.session_state["nse_session"]


def _get(path: str, params: dict = None, retries: int = 3) -> Optional[dict]:
    sess = _get_session()
    url  = f"{NSE_BASE}{path}"
    for attempt in range(1, retries + 1):
        try:
            resp = sess.get(url, params=params, timeout=10)
            if resp.status_code == 401:
                st.session_state["nse_session"] = None
                sess = _get_session()
                continue
            resp.raise_for_status()
            time.sleep(REQUEST_DELAY)
            return resp.json()
        except Exception as exc:
            logger.warning("NSE GET %s attempt %d failed: %s", path, attempt, exc)
            time.sleep(REQUEST_DELAY * attempt * 2)
    return None


def get_nse_quote(symbol: str) -> Optional[dict]:
    def _fetch():
        data = _get("/quote-equity", params={"symbol": symbol})
        if not data:
            return None
        price  = data.get("priceInfo",    {})
        sec    = data.get("securityInfo", {})
        meta   = data.get("metadata",     {})
        return {**price, **sec, **meta}
    return _cached(f"quote:{symbol}", _fetch)


def get_nse_indices() -> dict:
    def _fetch():
        data = _get("/allIndices")
        if not data or "data" not in data:
            return {}
        result = {}
        for item in data["data"]:
            name = item.get("index", item.get("indexSymbol", ""))
            result[name] = {
                "ltp":  float(item.get("last",          0)),
                "chg":  float(item.get("change",        0)),
                "pct":  float(item.get("percentChange", 0)),
                "open": float(item.get("open",          0)),
                "high": float(item.get("high",          0)),
                "low":  float(item.get("low",           0)),
                "prev": float(item.get("previousClose", 0)),
            }
        return result
    return _cached("all_indices", _fetch, ttl=10)


def get_nse_option_chain(symbol: str = "NIFTY") -> Optional[dict]:
    def _fetch():
        if symbol in ("NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY", "NIFTYNXT50"):
            return _get("/option-chain-indices",  params={"symbol": symbol})
        return     _get("/option-chain-equities", params={"symbol": symbol})
    return _cached(f"oc:{symbol}", _fetch, ttl=15)


def parse_option_chain(symbol: str = "NIFTY") -> pd.DataFrame:
    raw = get_nse_option_chain(symbol)
    if not raw or "records" not in raw:
        return pd.DataFrame()

    records       = raw["records"]
    spot          = float(records.get("underlyingValue", 0))
    expiry_dates  = records.get("expiryDates", [])
    data_rows     = records.get("data", [])
    nearest_expiry = expiry_dates[0] if expiry_dates else None

    rows = []
    for item in data_rows:
        if nearest_expiry and item.get("expiryDate") != nearest_expiry:
            continue
        strike = item.get("strikePrice", 0)
        ce = item.get("CE", {})
        pe = item.get("PE", {})
        rows.append({
            "CE OI":      ce.get("openInterest",        0),
            "CE OI Chg":  ce.get("changeinOpenInterest",0),
            "CE Volume":  ce.get("totalTradedVolume",   0),
            "CE IV":      round(float(ce.get("impliedVolatility", 0)), 2),
            "CE LTP":     float(ce.get("lastPrice",     0)),
            "CE Chg":     float(ce.get("change",        0)),
            "CE Delta":   0.0,
            "Strike":     strike,
            "PE Delta":   0.0,
            "PE Chg":     float(pe.get("change",        0)),
            "PE LTP":     float(pe.get("lastPrice",     0)),
            "PE IV":      round(float(pe.get("impliedVolatility", 0)), 2),
            "PE Volume":  pe.get("totalTradedVolume",   0),
            "PE OI Chg":  pe.get("changeinOpenInterest",0),
            "PE OI":      pe.get("openInterest",        0),
            "is_atm":     False,
        })

    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame(rows).sort_values("Strike").reset_index(drop=True)
    if spot > 0:
        atm_idx = (df["Strike"] - spot).abs().idxmin()
        df.loc[atm_idx, "is_atm"] = True
    return df


def get_nse_market_depth(symbol: str) -> Optional[dict]:
    def _fetch():
        data = _get("/quote-equity", params={"symbol": symbol, "section": "trade_info"})
        if not data:
            return None
        market_depth = data.get("marketDeptOrderBook", {})
        buy_list  = market_depth.get("buy",  [])
        sell_list = market_depth.get("sell", [])
        ltp = float(data.get("priceInfo", {}).get("lastPrice", 0))
        bids = [{"price": float(b.get("price", 0)),
                  "qty":   int(b.get("quantity", 0)),
                  "orders":int(b.get("noOfOrders", 0))} for b in buy_list[:5]]
        asks = [{"price": float(s.get("price", 0)),
                  "qty":   int(s.get("quantity", 0)),
                  "orders":int(s.get("noOfOrders", 0))} for s in sell_list[:5]]
        return {"bids": bids, "asks": asks, "ltp": ltp}
    return _cached(f"depth:{symbol}", _fetch)


def get_nse_fii_dii() -> pd.DataFrame:
    def _fetch():
        data = _get("/fiidiiTradeReact")
        if not data:
            return pd.DataFrame()
        rows = []
        for item in (data if isinstance(data, list) else []):
            try:
                rows.append({
                    "Date":     item.get("date", ""),
                    "FII Buy":  float(str(item.get("buyValue",      "0")).replace(",", "")),
                    "FII Sell": float(str(item.get("sellValue",     "0")).replace(",", "")),
                    "DII Buy":  float(str(item.get("dii_buyValue",  "0")).replace(",", "")),
                    "DII Sell": float(str(item.get("dii_sellValue", "0")).replace(",", "")),
                })
            except Exception:
                continue
        df = pd.DataFrame(rows)
        if not df.empty:
            df["FII Net"] = (df["FII Buy"] - df["FII Sell"]).round(2)
            df["DII Net"] = (df["DII Buy"] - df["DII Sell"]).round(2)
        return df
    return _cached("fii_dii", _fetch, ttl=300)


def get_nse_nifty50_quotes() -> list:
    def _fetch():
        data = _get("/equity-stockIndices", params={"index": "NIFTY 50"})
        if not data or "data" not in data:
            return []
        return data["data"]
    return _cached("nifty50_bulk", _fetch, ttl=15)


def get_nse_gainers_losers(index: str = "NIFTY") -> dict:
    def _fetch():
        data = _get("/live-analysis-variations", params={"index": index, "limit": 10})
        if not data:
            return {"gainers": [], "losers": []}
        return {
            "gainers": data.get("gainers", {}).get("data", []),
            "losers":  data.get("losers",  {}).get("data", []),
        }
    return _cached(f"movers:{index}", _fetch, ttl=30)


def get_nse_vix() -> dict:
    indices = get_nse_indices()
    for key in ("India VIX", "INDIA VIX", "INDIAVIX"):
        if key in indices:
            return indices[key]
    return {"ltp": 0.0, "chg": 0.0, "pct": 0.0}


def get_nse_expiry_dates(symbol: str = "NIFTY") -> list:
    raw = get_nse_option_chain(symbol)
    if not raw or "records" not in raw:
        return []
    return raw["records"].get("expiryDates", [])
