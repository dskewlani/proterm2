"""
Angel One SmartAPI Client
=========================
Handles authentication, session management, order placement,
portfolio fetch, historical OHLCV, and fund/margin data.

Auth flow:
  1. Call angel_login() once — stores the session token in st.session_state.
  2. Every subsequent call reuses that token; auto-refreshes on 401.
  3. TOTP is generated live from the TOTP secret using pyotp.

Credentials are read from st.secrets (Streamlit Cloud) or os.environ.
Add to .streamlit/secrets.toml:
    ANGEL_API_KEY    = "..."
    ANGEL_CLIENT_ID  = "..."
    ANGEL_CLIENT_PIN = "..."
    ANGEL_TOTP_SECRET= "..."
"""

import os, time, logging
from datetime import datetime, timedelta
from typing import Optional
import requests
import pyotp
import pandas as pd
import streamlit as st

logger = logging.getLogger(__name__)

ANGEL_BASE = "https://apiconnect.angelbroking.com"
CACHE_TTL  = 15          # seconds
_cache: dict = {}

# ── Credential helpers ────────────────────────────────────────────────────────

def _secret(key: str) -> str:
    try:
        return st.secrets[key]
    except Exception:
        return os.environ.get(key, "")


def _api_key()     -> str: return _secret("ANGEL_API_KEY")
def _client_id()   -> str: return _secret("ANGEL_CLIENT_ID")
def _client_pin()  -> str: return _secret("ANGEL_CLIENT_PIN")
def _totp_secret() -> str: return _secret("ANGEL_TOTP_SECRET")


def _totp() -> str:
    secret = _totp_secret()
    if not secret:
        raise ValueError("ANGEL_TOTP_SECRET not configured in secrets.")
    return pyotp.TOTP(secret).now()


# ── TTL cache ─────────────────────────────────────────────────────────────────

def _cached(key: str, fn, ttl: int = CACHE_TTL):
    now = time.time()
    if key in _cache:
        ts, val = _cache[key]
        if now - ts < ttl:
            return val
    val = fn()
    _cache[key] = (now, val)
    return val


# ── Session / Auth ────────────────────────────────────────────────────────────

def _get_token() -> Optional[str]:
    return st.session_state.get("angel_token")


def angel_login() -> bool:
    """
    Authenticate with Angel One SmartAPI.
    Stores jwtToken in st.session_state["angel_token"].
    Returns True on success.
    """
    api_key = _api_key()
    if not api_key:
        logger.error("ANGEL_API_KEY not configured.")
        return False
    try:
        totp_val = _totp()
    except ValueError as exc:
        logger.error("TOTP error: %s", exc)
        return False

    url = f"{ANGEL_BASE}/rest/auth/angelbroking/user/v1/loginByPassword"
    headers = {
        "Content-Type":  "application/json",
        "Accept":        "application/json",
        "X-UserType":    "USER",
        "X-SourceID":    "WEB",
        "X-ClientLocalIP": "127.0.0.1",
        "X-ClientPublicIP": "127.0.0.1",
        "X-MACAddress":  "00:00:00:00:00:00",
        "X-PrivateKey":  api_key,
    }
    payload = {
        "clientcode": _client_id(),
        "password":   _client_pin(),
        "totp":       totp_val,
    }
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        if data.get("status") and data.get("data", {}).get("jwtToken"):
            st.session_state["angel_token"]   = data["data"]["jwtToken"]
            st.session_state["angel_refresh"]  = data["data"].get("refreshToken", "")
            st.session_state["angel_feed_tok"] = data["data"].get("feedToken", "")
            logger.info("Angel One login successful.")
            return True
        logger.error("Angel login failed: %s", data.get("message", "unknown"))
        return False
    except Exception as exc:
        logger.error("Angel login exception: %s", exc)
        return False


def _headers() -> dict:
    api_key = _api_key()
    token   = _get_token() or ""
    return {
        "Content-Type":    "application/json",
        "Accept":          "application/json",
        "X-UserType":      "USER",
        "X-SourceID":      "WEB",
        "X-ClientLocalIP": "127.0.0.1",
        "X-ClientPublicIP":"127.0.0.1",
        "X-MACAddress":    "00:00:00:00:00:00",
        "X-PrivateKey":    api_key,
        "Authorization":   f"Bearer {token}",
    }


def _angel_get(path: str, params: dict = None, retries: int = 3) -> Optional[dict]:
    for attempt in range(1, retries + 1):
        try:
            resp = requests.get(
                f"{ANGEL_BASE}{path}", params=params,
                headers=_headers(), timeout=15
            )
            if resp.status_code == 401:
                if angel_login():
                    continue
            resp.raise_for_status()
            return resp.json()
        except Exception as exc:
            logger.warning("Angel GET %s attempt %d: %s", path, attempt, exc)
            time.sleep(1 * attempt)
    return None


def _angel_post(path: str, payload: dict, retries: int = 3) -> Optional[dict]:
    for attempt in range(1, retries + 1):
        try:
            resp = requests.post(
                f"{ANGEL_BASE}{path}", json=payload,
                headers=_headers(), timeout=15
            )
            if resp.status_code == 401:
                if angel_login():
                    continue
            resp.raise_for_status()
            return resp.json()
        except Exception as exc:
            logger.warning("Angel POST %s attempt %d: %s", path, attempt, exc)
            time.sleep(1 * attempt)
    return None


# ── Portfolio & Account ───────────────────────────────────────────────────────

def get_angel_holdings() -> list:
    """Returns list of holding dicts from Angel One."""
    def _fetch():
        data = _angel_get("/rest/secure/angelbroking/portfolio/v1/getAllHolding")
        if not data or not data.get("status"):
            return []
        return data.get("data", {}).get("holdings", [])
    return _cached("holdings", _fetch, ttl=60)


def get_angel_positions() -> list:
    """Returns list of open position dicts."""
    def _fetch():
        data = _angel_get("/rest/secure/angelbroking/order/v1/getPosition")
        if not data or not data.get("status"):
            return []
        return data.get("data", []) or []
    return _cached("positions", _fetch, ttl=10)


def get_angel_funds() -> dict:
    """Returns margin/fund summary dict."""
    def _fetch():
        data = _angel_get("/rest/secure/angelbroking/user/v1/getRMS")
        if not data or not data.get("status"):
            return {}
        return data.get("data", {})
    return _cached("funds", _fetch, ttl=30)


def get_angel_order_book() -> list:
    """Returns list of today's orders."""
    def _fetch():
        data = _angel_get("/rest/secure/angelbroking/order/v1/getOrderBook")
        if not data or not data.get("status"):
            return []
        return data.get("data", []) or []
    return _cached("orders", _fetch, ttl=5)


def get_angel_trade_book() -> list:
    """Returns list of today's executed trades."""
    def _fetch():
        data = _angel_get("/rest/secure/angelbroking/order/v1/getTradeBook")
        if not data or not data.get("status"):
            return []
        return data.get("data", []) or []
    return _cached("trades", _fetch, ttl=5)


def get_angel_profile() -> dict:
    """Returns the logged-in user's profile."""
    def _fetch():
        data = _angel_get("/rest/secure/angelbroking/user/v1/getProfile")
        if not data or not data.get("status"):
            return {}
        return data.get("data", {})
    return _cached("profile", _fetch, ttl=3600)


# ── Historical OHLCV ──────────────────────────────────────────────────────────

# Angel One interval codes
_TF_MAP = {
    "1min":  "ONE_MINUTE",
    "3min":  "THREE_MINUTE",
    "5min":  "FIVE_MINUTE",
    "10min": "TEN_MINUTE",
    "15min": "FIFTEEN_MINUTE",
    "30min": "THIRTY_MINUTE",
    "1hr":   "ONE_HOUR",
    "1day":  "ONE_DAY",
}

# Symbol token map — add more as needed.
# In production query /rest/secure/angelbroking/market/v1/searchscrip
# to resolve any symbol to its token.
SYMBOL_TOKENS = {
    "RELIANCE":   "2885",
    "TCS":        "11536",
    "HDFCBANK":   "1333",
    "INFY":       "1594",
    "ICICIBANK":  "4963",
    "HINDUNILVR": "1394",
    "ITC":        "1660",
    "SBIN":       "3045",
    "BHARTIARTL": "10604",
    "KOTAKBANK":  "1922",
    "LT":         "11483",
    "AXISBANK":   "5900",
    "ASIANPAINT": "236",
    "MARUTI":     "10999",
    "WIPRO":      "3787",
    "HCLTECH":    "7229",
    "SUNPHARMA":  "3351",
    "TITAN":      "3506",
    "BAJFINANCE": "317",
    "ONGC":       "2475",
    "TATAMOTORS": "3432",
    "TATASTEEL":  "3499",
    "HINDALCO":   "1363",
    "JSWSTEEL":   "11723",
    "CIPLA":      "694",
    "DRREDDY":    "881",
    "NESTLEIND":  "17963",
    "NTPC":       "11630",
    "POWERGRID":  "14977",
    "BAJAJ-AUTO": "16669",
    "M&M":        "2031",
    "HEROMOTOCO": "1348",
    "NIFTY 50":   "26000",
    "BANKNIFTY":  "26009",
    "FINNIFTY":   "26037",
}


def get_angel_historical(
    symbol: str,
    timeframe: str = "5min",
    bars: int = 200,
    exchange: str = "NSE",
) -> pd.DataFrame:
    """
    Fetch historical OHLCV from Angel One SmartAPI.
    Returns DataFrame with columns: time, open, high, low, close, volume.
    """
    token = SYMBOL_TOKENS.get(symbol)
    if not token:
        logger.warning("No token for symbol %s — search scrip first.", symbol)
        return pd.DataFrame()

    interval = _TF_MAP.get(timeframe, "FIVE_MINUTE")
    minutes_per_bar = {
        "1min": 1, "3min": 3, "5min": 5, "10min": 10,
        "15min": 15, "30min": 30, "1hr": 60, "1day": 1440,
    }.get(timeframe, 5)

    # Angel One max candles per call varies by interval; use safe window
    total_minutes = bars * minutes_per_bar
    to_dt   = datetime.now()
    from_dt = to_dt - timedelta(minutes=total_minutes + 60)   # small buffer

    fmt = "%Y-%m-%d %H:%M"
    payload = {
        "exchange":    "NSE" if exchange == "NSE" else exchange,
        "symboltoken": token,
        "interval":    interval,
        "fromdate":    from_dt.strftime(fmt),
        "todate":      to_dt.strftime(fmt),
    }

    cache_key = f"hist:{symbol}:{timeframe}:{bars}"

    def _fetch():
        data = _angel_post(
            "/rest/secure/angelbroking/historical/v1/getCandleData",
            payload
        )
        if not data or not data.get("status"):
            return pd.DataFrame()
        raw = data.get("data", [])
        if not raw:
            return pd.DataFrame()
        rows = []
        for candle in raw:
            # candle: [timestamp, open, high, low, close, volume]
            try:
                ts = pd.to_datetime(candle[0])
                rows.append({
                    "time":   ts,
                    "open":   float(candle[1]),
                    "high":   float(candle[2]),
                    "low":    float(candle[3]),
                    "close":  float(candle[4]),
                    "volume": int(candle[5]),
                })
            except Exception:
                continue
        df = pd.DataFrame(rows)
        if not df.empty:
            df = df.sort_values("time").tail(bars).reset_index(drop=True)
        return df

    return _cached(cache_key, _fetch, ttl=30)


# ── Order Placement ───────────────────────────────────────────────────────────

def place_order(
    symbol: str,
    token: str,
    side: str,            # "BUY" or "SELL"
    qty: int,
    order_type: str,      # "MARKET", "LIMIT", "STOPLOSS", "STOPLOSS_MARKET"
    price: float = 0.0,
    trigger_price: float = 0.0,
    exchange: str = "NSE",
    product: str = "INTRADAY",   # "DELIVERY", "INTRADAY", "NORMAL"
    variety: str = "NORMAL",
) -> dict:
    """
    Place an order via Angel One SmartAPI.
    Returns the API response dict (contains orderid on success).
    """
    _type_map = {
        "MARKET": "MARKET", "LIMIT": "LIMIT",
        "SL": "STOPLOSS", "SL-M": "STOPLOSS_MARKET",
    }
    _prod_map = {
        "INTRADAY (MIS)":    "INTRADAY",
        "DELIVERY (CNC)":    "DELIVERY",
        "NORMAL (NRML)":     "NORMAL",
        "INTRADAY": "INTRADAY",
        "DELIVERY": "DELIVERY",
        "NORMAL":   "NORMAL",
    }
    payload = {
        "variety":       variety,
        "tradingsymbol": symbol,
        "symboltoken":   token,
        "transactiontype": side.upper(),
        "exchange":      exchange,
        "ordertype":     _type_map.get(order_type, "MARKET"),
        "producttype":   _prod_map.get(product, "INTRADAY"),
        "duration":      "DAY",
        "price":         str(price),
        "squareoff":     "0",
        "stoploss":      "0",
        "triggerprice":  str(trigger_price),
        "quantity":      str(qty),
    }
    resp = _angel_post("/rest/secure/angelbroking/order/v1/placeOrder", payload)
    # Invalidate order book cache
    _cache.pop("orders", None)
    return resp or {"status": False, "message": "No response from API"}


def cancel_order(order_id: str, variety: str = "NORMAL") -> dict:
    payload = {"variety": variety, "orderid": order_id}
    resp = _angel_post("/rest/secure/angelbroking/order/v1/cancelOrder", payload)
    _cache.pop("orders", None)
    return resp or {}


def modify_order(
    order_id: str,
    order_type: str,
    new_price: float,
    new_qty: int,
    variety: str = "NORMAL",
) -> dict:
    payload = {
        "variety":   variety,
        "orderid":   order_id,
        "ordertype": order_type,
        "price":     str(new_price),
        "quantity":  str(new_qty),
        "duration":  "DAY",
    }
    resp = _angel_post("/rest/secure/angelbroking/order/v1/modifyOrder", payload)
    _cache.pop("orders", None)
    return resp or {}


# ── Symbol Search ─────────────────────────────────────────────────────────────

def search_scrip(query: str, exchange: str = "NSE") -> list:
    """Search for a symbol and return token list."""
    def _fetch():
        payload = {"exchange": exchange, "searchscrip": query}
        data = _angel_post(
            "/rest/secure/angelbroking/order/v1/searchScrip", payload
        )
        if not data or not data.get("status"):
            return []
        return data.get("data", [])
    return _cached(f"scrip:{query}:{exchange}", _fetch, ttl=3600)
