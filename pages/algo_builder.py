import streamlit as st
import plotly.graph_objects as go
import pandas as pd
import numpy as np
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from data.live_data import NIFTY50, get_ohlcv

PLOTLY_DARK = dict(
    paper_bgcolor="#0a0e1a", plot_bgcolor="#0f1629",
    font=dict(color="#7986cb", family="JetBrains Mono, monospace", size=10),
    margin=dict(l=50, r=20, t=30, b=30),
    xaxis=dict(gridcolor="#1e2d47", linecolor="#1e2d47"),
    yaxis=dict(gridcolor="#1e2d47", linecolor="#1e2d47"),
)

def run_backtest(df, entry_rsi, exit_rsi, sl_pct, target_pct):
    """Simple RSI-based backtest."""
    from data.live_data import get_ohlcv as _g
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
    import numpy as np

    close = df["close"].values
    delta = np.diff(close)
    gain = np.where(delta > 0, delta, 0)
    loss = np.where(delta < 0, -delta, 0)
    avg_gain = np.concatenate([[np.nan]*14, [np.mean(gain[:14])]])
    avg_loss = np.concatenate([[np.nan]*14, [np.mean(loss[:14])]])
    for i in range(15, len(close)):
        avg_gain = np.append(avg_gain, (avg_gain[-1]*13 + gain[i-1]) / 14)
        avg_loss = np.append(avg_loss, (avg_loss[-1]*13 + loss[i-1]) / 14)
    rs = np.where(avg_loss == 0, 100, avg_gain / (avg_loss + 1e-9))
    rsi = 100 - 100 / (1 + rs)

    trades, in_trade, entry_price, entry_idx = [], False, 0, 0
    for i in range(15, len(close) - 1):
        if not in_trade and rsi[i] < entry_rsi:
            in_trade, entry_price, entry_idx = True, close[i+1], i+1
        elif in_trade:
            pnl_pct = (close[i] - entry_price) / entry_price * 100
            if (rsi[i] > exit_rsi or pnl_pct <= -sl_pct or pnl_pct >= target_pct):
                trades.append({
                    "entry_idx": entry_idx, "exit_idx": i,
                    "entry": entry_price, "exit": close[i],
                    "pnl_pct": pnl_pct,
                    "pnl": round((close[i] - entry_price) / entry_price * 100, 2),
                })
                in_trade = False

    return trades

def show():
    st.markdown("""
    <div style="font-size:1.1rem;font-weight:700;color:#e8eaf6;margin-bottom:12px;">
        🤖 Algo Strategy Builder & Backtester</div>""", unsafe_allow_html=True)

    tab_build, tab_back, tab_paper, tab_live = st.tabs(
        ["🔧 Strategy Builder", "📊 Backtester", "📋 Paper Trading", "⚡ Live Strategies"])

    with tab_build:
        col_conf, col_preview = st.columns([1.2, 1.8])

        with col_conf:
            st.markdown('<div class="pt-card">', unsafe_allow_html=True)
            st.markdown('<div class="pt-header">STRATEGY CONFIGURATION</div>', unsafe_allow_html=True)

            strat_name = st.text_input("Strategy Name", value="RSI Mean Reversion", key="alg_name")
            symbol = st.selectbox("Symbol", NIFTY50[:20], key="alg_sym")
            timeframe = st.selectbox("Timeframe", ["1min","5min","15min","1hr"], index=1, key="alg_tf")
            product = st.selectbox("Product Type", ["INTRADAY","DELIVERY","FUTURES"], key="alg_prod")

            st.markdown('<div class="pt-header" style="margin-top:12px;">ENTRY CONDITIONS</div>', unsafe_allow_html=True)
            entry_indicator = st.selectbox("Entry Indicator", ["RSI","MACD Crossover","EMA Crossover","Supertrend","Bollinger Bands"], key="alg_entry")
            if "RSI" in entry_indicator:
                entry_val = st.slider("RSI Entry Level (Buy when RSI below)", 10, 50, 30, key="alg_rsi_e")
            else:
                entry_val = 30

            st.markdown('<div class="pt-header" style="margin-top:12px;">EXIT CONDITIONS</div>', unsafe_allow_html=True)
            exit_indicator = st.selectbox("Exit Indicator", ["RSI","Target+SL","EMA Cross","Time Exit"], key="alg_exit")
            if "RSI" in exit_indicator:
                exit_val = st.slider("RSI Exit Level (Sell when RSI above)", 50, 90, 65, key="alg_rsi_x")
            else:
                exit_val = 65

            st.markdown('<div class="pt-header" style="margin-top:12px;">RISK MANAGEMENT</div>', unsafe_allow_html=True)
            sl_pct = st.number_input("Stop Loss %", 0.1, 10.0, 1.5, 0.1, key="alg_sl")
            target_pct = st.number_input("Target %", 0.1, 20.0, 3.0, 0.1, key="alg_tgt")
            position_size = st.number_input("Position Size (Qty)", 1, 10000, 50, 25, key="alg_qty")
            max_trades_day = st.number_input("Max Trades/Day", 1, 20, 5, 1, key="alg_mtd")
            auto_sq_off = st.checkbox("Auto Square-off at 3:15 PM", value=True, key="alg_aso")

            if st.button("💾 Save Strategy", key="alg_save", use_container_width=True):
                st.success(f"✅ Strategy '{strat_name}' saved!")
            st.markdown('</div>', unsafe_allow_html=True)

        with col_preview:
            st.markdown('<div class="pt-card">', unsafe_allow_html=True)
            st.markdown('<div class="pt-header">STRATEGY LOGIC PREVIEW</div>', unsafe_allow_html=True)
            st.code(f"""# Strategy: {strat_name}
# Symbol: {symbol} | TF: {timeframe}

def on_bar(bar):
    rsi = indicator.RSI(bar.close, period=14)
    
    # ENTRY: {entry_indicator}
    if not position.active:
        if rsi < {entry_val}:  # Oversold
            order.buy(
                symbol="{symbol}",
                qty={position_size},
                product="{product}",
                sl_pct={sl_pct},
                target_pct={target_pct}
            )
    
    # EXIT: {exit_indicator}
    elif position.active:
        if rsi > {exit_val}:  # Overbought exit
            order.sell(
                symbol="{symbol}",
                qty=position.qty,
                reason="RSI Exit"
            )
        
        # Auto risk checks
        if position.pnl_pct <= -{sl_pct}:
            order.exit("Stop Loss Hit")
        if position.pnl_pct >= {target_pct}:
            order.exit("Target Hit")

# Limits
max_trades_per_day = {max_trades_day}
auto_sqoff = {auto_sq_off}
""", language="python")
            st.markdown('</div>', unsafe_allow_html=True)

    with tab_back:
        st.markdown('<div class="pt-card">', unsafe_allow_html=True)
        st.markdown('<div class="pt-header">BACKTEST CONFIGURATION</div>', unsafe_allow_html=True)
        bc1, bc2, bc3, bc4 = st.columns(4)
        with bc1:
            bt_sym = st.selectbox("Symbol", NIFTY50[:15], key="bt_sym")
        with bc2:
            bt_tf = st.selectbox("Timeframe", ["5min","15min","1hr","1day"], key="bt_tf")
        with bc3:
            bt_entry = st.slider("Entry RSI", 10, 50, 30, key="bt_e")
        with bc4:
            bt_exit = st.slider("Exit RSI", 50, 90, 65, key="bt_x")
        bc5, bc6 = st.columns(2)
        with bc5:
            bt_sl = st.number_input("SL%", 0.5, 10.0, 1.5, 0.5, key="bt_sl")
        with bc6:
            bt_tgt = st.number_input("Target%", 0.5, 20.0, 3.0, 0.5, key="bt_tgt")
        st.markdown('</div>', unsafe_allow_html=True)

        if st.button("▶ Run Backtest", key="run_bt", type="primary"):
            with st.spinner("Running backtest on 200 bars..."):
                df = get_ohlcv(bt_sym, bt_tf, 200)
                trades = run_backtest(df, bt_entry, bt_exit, bt_sl, bt_tgt)

            if trades:
                trades_df = pd.DataFrame(trades)
                wins = trades_df[trades_df["pnl"] > 0]
                losses = trades_df[trades_df["pnl"] < 0]
                total_pnl = trades_df["pnl"].sum()
                win_rate = len(wins) / len(trades_df) * 100

                m = st.columns(5)
                with m[0]: st.metric("Total Trades", len(trades_df))
                with m[1]: st.metric("Win Rate", f"{win_rate:.1f}%")
                with m[2]: st.metric("Total Return", f"{total_pnl:.2f}%",
                                      delta=f"{'↑' if total_pnl>0 else '↓'}{abs(total_pnl):.2f}%")
                with m[3]: st.metric("Avg Win", f"{wins['pnl'].mean():.2f}%" if len(wins)>0 else "N/A")
                with m[4]: st.metric("Avg Loss", f"{losses['pnl'].mean():.2f}%" if len(losses)>0 else "N/A")

                # Equity curve
                cumulative = np.cumsum(trades_df["pnl"].values)
                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    y=cumulative,
                    mode="lines+markers",
                    line=dict(color="#2979ff", width=2),
                    marker=dict(
                        color=["#00e676" if p>0 else "#ff5252" for p in trades_df["pnl"]],
                        size=6,
                    ),
                    name="Equity Curve"
                ))
                fig.add_hline(y=0, line=dict(color="#455a7a", width=1, dash="dot"))
                fig.update_layout(**PLOTLY_DARK, height=280,
                                   title="Equity Curve (Cumulative Return %)",
                                   yaxis_title="Return %")
                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

                # Trade list
                trade_html = '<table class="styled-table" style="width:100%"><thead><tr><th>#</th><th>Entry</th><th>Exit</th><th>P&L %</th></tr></thead><tbody>'
                for i, t in enumerate(trades[:20]):
                    c = "#00e676" if t["pnl"] > 0 else "#ff5252"
                    trade_html += f"""<tr>
                        <td style="color:#7986cb;">{i+1}</td>
                        <td style="font-family:monospace;">₹{t['entry']:.2f}</td>
                        <td style="font-family:monospace;">₹{t['exit']:.2f}</td>
                        <td style="color:{c};font-family:monospace;">{t['pnl']:+.2f}%</td>
                    </tr>"""
                trade_html += "</tbody></table>"
                st.markdown(trade_html, unsafe_allow_html=True)
            else:
                st.warning("No trades generated. Adjust parameters.")

    with tab_paper:
        st.markdown('<div class="pt-card">', unsafe_allow_html=True)
        st.markdown('<div class="pt-header">PAPER TRADING · SIMULATED LIVE</div>', unsafe_allow_html=True)

        paper_stats = [
            ("Portfolio Value", "₹10,34,567", "+3.46%"),
            ("Day P&L", "₹12,345", "+1.23%"),
            ("Total Trades", "47", "Today: 8"),
            ("Win Rate", "63.8%", "30d average"),
            ("Sharpe", "1.82", "Annualised"),
        ]
        cols = st.columns(5)
        for col, (k, v, d) in zip(cols, paper_stats):
            with col:
                st.metric(k, v, d)

        st.markdown("""
        <div style="background:#1a2540;border:1px solid #2979ff33;border-radius:8px;
             padding:12px;margin-top:12px;font-size:0.8rem;color:#7986cb;">
            💡 Paper trading uses real NSE market data but simulates orders without real money.
            Perfect for testing strategies before going live.
        </div>""", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with tab_live:
        st.markdown('<div class="pt-card">', unsafe_allow_html=True)
        st.markdown('<div class="pt-header">LIVE RUNNING STRATEGIES</div>', unsafe_allow_html=True)

        strategies = [
            {"name": "RSI Mean Reversion", "symbol": "RELIANCE", "status": "RUNNING",
             "pnl": 2340.50, "trades": 3, "start": "09:15"},
            {"name": "EMA Crossover", "symbol": "TCS", "status": "RUNNING",
             "pnl": -890.00, "trades": 1, "start": "10:30"},
            {"name": "VWAP Bounce", "symbol": "NIFTY FUT", "status": "PAUSED",
             "pnl": 0, "trades": 0, "start": "09:30"},
        ]

        for strat in strategies:
            s_color = "#00e676" if strat["status"] == "RUNNING" else "#ffd740"
            p_color = "#00e676" if strat["pnl"] >= 0 else "#ff5252"
            c1, c2, c3, c4, c5, c6 = st.columns([2, 1.2, 1, 1, 1, 1.5])
            with c1: st.markdown(f'<div style="font-weight:600;color:#e8eaf6;">{strat["name"]}</div>', unsafe_allow_html=True)
            with c2: st.markdown(f'<div style="color:#82b1ff;">{strat["symbol"]}</div>', unsafe_allow_html=True)
            with c3: st.markdown(f'<span style="color:{s_color};">● {strat["status"]}</span>', unsafe_allow_html=True)
            with c4: st.markdown(f'<div style="color:{p_color};font-family:monospace;">₹{strat["pnl"]:+,.2f}</div>', unsafe_allow_html=True)
            with c5: st.markdown(f'<div style="color:#7986cb;">{strat["trades"]} trades</div>', unsafe_allow_html=True)
            with c6:
                if st.button(f"⏹ STOP", key=f"stop_{strat['name']}", use_container_width=True):
                    st.warning(f"Stopped: {strat['name']}")
            st.markdown('<hr style="border-color:#1e2d47;margin:6px 0;">', unsafe_allow_html=True)

        st.markdown('</div>', unsafe_allow_html=True)
