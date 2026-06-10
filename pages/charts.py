import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from data.live_data import NIFTY50, get_ohlcv

PLOTLY_DARK = dict(
    paper_bgcolor="#0a0e1a", plot_bgcolor="#0f1629",
    font=dict(color="#7986cb", family="JetBrains Mono, monospace", size=10),
    xaxis=dict(gridcolor="#1e2d47", linecolor="#1e2d47"),
    yaxis=dict(gridcolor="#1e2d47", linecolor="#1e2d47"),
    margin=dict(l=50, r=20, t=30, b=40),
)

def compute_rsi(close, period=14):
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/period, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/period, adjust=False).mean()
    rs = gain / loss
    return 100 - 100 / (1 + rs)

def compute_macd(close, fast=12, slow=26, signal=9):
    ema_fast = close.ewm(span=fast, adjust=False).mean()
    ema_slow = close.ewm(span=slow, adjust=False).mean()
    macd = ema_fast - ema_slow
    sig = macd.ewm(span=signal, adjust=False).mean()
    hist = macd - sig
    return macd, sig, hist

def compute_bb(close, period=20, std=2):
    ma = close.rolling(period).mean()
    s = close.rolling(period).std()
    return ma + std * s, ma, ma - std * s

def compute_vwap(df):
    tp = (df["high"] + df["low"] + df["close"]) / 3
    vwap = (tp * df["volume"]).cumsum() / df["volume"].cumsum()
    return vwap

def compute_supertrend(df, period=10, multiplier=3):
    hl2 = (df["high"] + df["low"]) / 2
    atr = (df["high"] - df["low"]).rolling(period).mean()
    upper = hl2 + multiplier * atr
    lower = hl2 - multiplier * atr
    return upper, lower

def show():
    # Controls row
    ctrl = st.columns([2, 1.2, 1, 1, 1, 1, 1, 1])
    with ctrl[0]:
        symbol = st.selectbox("Symbol", NIFTY50[:20], key="chart_sym")
    with ctrl[1]:
        tf = st.selectbox("Timeframe", ["1min","5min","15min","1hr","1day"], index=1, key="chart_tf")
    with ctrl[2]:
        chart_type = st.selectbox("Type", ["Candle","Heikin-Ashi","Line","OHLC"], key="chart_type")
    with ctrl[3]:
        show_bb = st.checkbox("BB", value=True, key="bb")
    with ctrl[4]:
        show_vwap = st.checkbox("VWAP", value=True, key="vwap")
    with ctrl[5]:
        show_rsi = st.checkbox("RSI", value=True, key="rsi")
    with ctrl[6]:
        show_macd = st.checkbox("MACD", value=False, key="macd_on")
    with ctrl[7]:
        show_vol = st.checkbox("Volume", value=True, key="vol_on")

    bars_map = {"1min": 200, "5min": 150, "15min": 120, "1hr": 100, "1day": 200}
    df = get_ohlcv(symbol, tf, bars_map.get(tf, 150))

    # Heikin-Ashi transform
    if chart_type == "Heikin-Ashi":
        ha_close = (df["open"] + df["high"] + df["low"] + df["close"]) / 4
        ha_open = df["open"].copy()
        for i in range(1, len(df)):
            ha_open.iloc[i] = (ha_open.iloc[i - 1] + ha_close.iloc[i - 1]) / 2
        ha_high = pd.concat([df["high"], ha_open, ha_close], axis=1).max(axis=1)
        ha_low = pd.concat([df["low"], ha_open, ha_close], axis=1).min(axis=1)
        df = df.copy()
        df["open"], df["high"], df["low"], df["close"] = ha_open, ha_high, ha_low, ha_close

    # Indicators
    df["ema20"] = df["close"].ewm(span=20, adjust=False).mean()
    df["ema50"] = df["close"].ewm(span=50, adjust=False).mean()
    df["bb_upper"], df["bb_mid"], df["bb_lower"] = compute_bb(df["close"])
    df["vwap"] = compute_vwap(df)
    df["rsi"] = compute_rsi(df["close"])
    df["macd"], df["macd_sig"], df["macd_hist"] = compute_macd(df["close"])
    df["st_up"], df["st_lo"] = compute_supertrend(df)

    # Subplot config
    rows, row_heights = 1, [1.0]
    if show_vol:
        rows += 1
        row_heights = [0.72, 0.28]
    if show_rsi:
        rows += 1
        row_heights = [0.6, 0.2, 0.2] if show_vol else [0.75, 0.25]
    if show_macd and show_rsi:
        rows = 4 if show_vol else 3
        row_heights = [0.55, 0.15, 0.15, 0.15][:rows]

    specs = [[{"secondary_y": False}]] * rows
    fig = make_subplots(rows=rows, cols=1, shared_xaxes=True,
                         vertical_spacing=0.02, row_heights=row_heights, specs=specs)

    x = df["time"].astype(str)

    # Main chart
    if chart_type == "Line":
        fig.add_trace(go.Scatter(x=x, y=df["close"], line=dict(color="#2979ff", width=1.5),
                                  name="Close"), row=1, col=1)
    else:
        fig.add_trace(go.Candlestick(
            x=x, open=df["open"], high=df["high"], low=df["low"], close=df["close"],
            increasing_line_color="#00e676", decreasing_line_color="#ff5252",
            increasing_fillcolor="rgba(0,230,118,0.25)",
            decreasing_fillcolor="rgba(255,82,82,0.25)",
            name="Price", line=dict(width=1),
        ), row=1, col=1)

    # EMA lines
    fig.add_trace(go.Scatter(x=x, y=df["ema20"], line=dict(color="#ffd740", width=1, dash="solid"),
                              name="EMA20", opacity=0.8), row=1, col=1)
    fig.add_trace(go.Scatter(x=x, y=df["ema50"], line=dict(color="#ff9100", width=1, dash="dot"),
                              name="EMA50", opacity=0.8), row=1, col=1)

    if show_bb:
        fig.add_trace(go.Scatter(x=x, y=df["bb_upper"],
                                  line=dict(color="#7986cb", width=0.8, dash="dot"),
                                  name="BB Upper", opacity=0.6), row=1, col=1)
        fig.add_trace(go.Scatter(x=x, y=df["bb_lower"],
                                  fill="tonexty", fillcolor="rgba(121,134,203,0.05)",
                                  line=dict(color="#7986cb", width=0.8, dash="dot"),
                                  name="BB Lower", opacity=0.6), row=1, col=1)

    if show_vwap:
        fig.add_trace(go.Scatter(x=x, y=df["vwap"],
                                  line=dict(color="#e040fb", width=1.2, dash="dash"),
                                  name="VWAP", opacity=0.9), row=1, col=1)

    # SuperTrend
    fig.add_trace(go.Scatter(x=x, y=df["st_lo"],
                              line=dict(color="rgba(0,230,118,0.4)", width=1),
                              name="SuperTrend ↑", showlegend=False), row=1, col=1)
    fig.add_trace(go.Scatter(x=x, y=df["st_up"],
                              line=dict(color="rgba(255,82,82,0.3)", width=1),
                              name="SuperTrend ↓", showlegend=False), row=1, col=1)

    cur_row = 2
    # Volume subplot
    if show_vol:
        colors = ["#00e676" if c >= o else "#ff5252" for c, o in zip(df["close"], df["open"])]
        fig.add_trace(go.Bar(x=x, y=df["volume"], marker_color=colors,
                              name="Volume", opacity=0.7), row=cur_row, col=1)
        fig.update_yaxes(title_text="Vol", row=cur_row, col=1,
                          title_font=dict(size=8), title_standoff=4)
        cur_row += 1

    # RSI subplot
    if show_rsi:
        fig.add_trace(go.Scatter(x=x, y=df["rsi"],
                                  line=dict(color="#2979ff", width=1.2),
                                  name="RSI"), row=cur_row, col=1)
        fig.add_hline(y=70, line=dict(color="#ff5252", width=0.8, dash="dot"), row=cur_row, col=1)
        fig.add_hline(y=30, line=dict(color="#00e676", width=0.8, dash="dot"), row=cur_row, col=1)
        fig.add_hrect(y0=30, y1=70, fillcolor="rgba(41,121,255,0.03)",
                       line_width=0, row=cur_row, col=1)
        fig.update_yaxes(range=[0, 100], title_text="RSI", row=cur_row, col=1,
                          title_font=dict(size=8), title_standoff=4)
        cur_row += 1

    # MACD subplot
    if show_macd:
        fig.add_trace(go.Scatter(x=x, y=df["macd"],
                                  line=dict(color="#2979ff", width=1.2), name="MACD"), row=cur_row, col=1)
        fig.add_trace(go.Scatter(x=x, y=df["macd_sig"],
                                  line=dict(color="#ff9100", width=1), name="Signal"), row=cur_row, col=1)
        colors_h = ["#00e676" if v >= 0 else "#ff5252" for v in df["macd_hist"]]
        fig.add_trace(go.Bar(x=x, y=df["macd_hist"], marker_color=colors_h,
                              name="Histogram", opacity=0.7), row=cur_row, col=1)
        fig.update_yaxes(title_text="MACD", row=cur_row, col=1,
                          title_font=dict(size=8), title_standoff=4)

    # Layout
    ltp = df["close"].iloc[-1]
    chg = df["close"].iloc[-1] - df["close"].iloc[-2]
    pct = chg / df["close"].iloc[-2] * 100
    chg_color = "#00e676" if chg >= 0 else "#ff5252"

    fig.update_layout(
        **PLOTLY_DARK,
        height=640,
        showlegend=True,
        legend=dict(orientation="h", y=1.02, x=0, font=dict(size=9),
                     bgcolor="rgba(0,0,0,0)"),
        title=dict(
            text=f"{symbol} · {tf} · ₹{ltp:,.2f} <span style='color:{chg_color}'>{chg:+.2f} ({pct:+.2f}%)</span>",
            font=dict(size=13, color="#e8eaf6"),
            x=0.01,
        ),
        xaxis=dict(rangeslider_visible=False, type="category",
                    tickangle=-30, nticks=12, gridcolor="#1e2d47", linecolor="#1e2d47"),
    )
    for i in range(1, rows + 1):
        fig.update_xaxes(gridcolor="#1e2d47", linecolor="#1e2d47", row=i, col=1)
        fig.update_yaxes(gridcolor="#1e2d47", linecolor="#1e2d47", row=i, col=1)

    st.plotly_chart(fig, use_container_width=True, config={
        "displayModeBar": True,
        "modeBarButtonsToRemove": ["select2d", "lasso2d"],
        "scrollZoom": True,
    })

    # Stats row
    c = st.columns(8)
    stats = [
        ("Open", f"₹{df['open'].iloc[-1]:,.2f}"),
        ("High", f"₹{df['high'].max():,.2f}"),
        ("Low", f"₹{df['low'].min():,.2f}"),
        ("EMA 20", f"₹{df['ema20'].iloc[-1]:,.2f}"),
        ("EMA 50", f"₹{df['ema50'].iloc[-1]:,.2f}"),
        ("RSI", f"{df['rsi'].iloc[-1]:.1f}"),
        ("VWAP", f"₹{df['vwap'].iloc[-1]:,.2f}"),
        ("Volume", f"{df['volume'].sum()/1e5:.0f}L"),
    ]
    for col, (k, v) in zip(c, stats):
        with col:
            st.metric(k, v)
