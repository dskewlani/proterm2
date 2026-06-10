import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from data.live_data import get_portfolio, get_ohlcv
from datetime import datetime, timedelta
import random

PLOTLY_DARK = dict(
    paper_bgcolor="#0a0e1a", plot_bgcolor="#0f1629",
    font=dict(color="#7986cb", family="JetBrains Mono, monospace", size=10),
    margin=dict(l=40, r=20, t=30, b=30),
)

def show():
    p = get_portfolio()

    st.markdown("""
    <div style="font-size:1.1rem;font-weight:700;color:#e8eaf6;margin-bottom:12px;">
        💼 Portfolio & P&L</div>""", unsafe_allow_html=True)

    # Top metrics
    m = st.columns(6)
    metrics = [
        ("Portfolio Value", f"₹{p['total_current']:,.0f}", f"{p['total_pnl_pct']:+.2f}%"),
        ("Total P&L", f"₹{p['total_pnl']:,.0f}", "Unrealised"),
        ("Day P&L", f"₹{p['day_pnl']:,.0f}", "Today"),
        ("Available Margin", f"₹{p['available_margin']:,.0f}", ""),
        ("Used Margin", f"₹{p['used_margin']:,.0f}", f"{p['used_margin']/p['total_margin']*100:.1f}%"),
        ("Total Invested", f"₹{p['total_invested']:,.0f}", "Cost"),
    ]
    for col, (label, val, delta) in zip(m, metrics):
        with col:
            st.metric(label, val, delta if delta else None)

    st.markdown("<br>", unsafe_allow_html=True)

    col_charts, col_right = st.columns([2.2, 1.8])

    with col_charts:
        tab_hold, tab_pos, tab_pnl, tab_analytics = st.tabs(
            ["📦 Holdings", "📊 Positions", "📈 P&L History", "🧮 Analytics"])

        with tab_hold:
            html = """<table class="styled-table" style="width:100%">
            <thead><tr>
                <th>Symbol</th><th>Qty</th><th>Avg Cost</th><th>LTP</th>
                <th>Invested</th><th>Current</th><th>P&L</th><th>P&L %</th>
            </tr></thead><tbody>"""

            for h in p["holdings"]:
                pnl_color = "#00e676" if h["pnl"] >= 0 else "#ff5252"
                badge = "pt-badge-green" if h["pnl"] >= 0 else "pt-badge-red"
                html += f"""<tr>
                    <td style="color:#82b1ff;font-weight:600;">{h['symbol']}</td>
                    <td>{h['qty']}</td>
                    <td style="font-family:monospace;">₹{h['avg']:,.2f}</td>
                    <td style="font-family:monospace;">₹{h['ltp']:,.2f}</td>
                    <td style="font-family:monospace;">₹{h['invested']:,.0f}</td>
                    <td style="font-family:monospace;">₹{h['current']:,.0f}</td>
                    <td style="color:{pnl_color};font-family:monospace;">₹{h['pnl']:,.0f}</td>
                    <td><span class="{badge}">{h['pnl_pct']:+.2f}%</span></td>
                </tr>"""

            html += f"""</tbody>
            <tfoot><tr style="border-top:2px solid #1e2d47;font-weight:700;">
                <td colspan="4" style="color:#7986cb;font-size:0.75rem;">TOTAL</td>
                <td style="font-family:monospace;">₹{p['total_invested']:,.0f}</td>
                <td style="font-family:monospace;">₹{p['total_current']:,.0f}</td>
                <td style="color:{"#00e676" if p['total_pnl']>=0 else '#ff5252'};font-family:monospace;">
                    ₹{p['total_pnl']:,.0f}</td>
                <td><span class="{"pt-badge-green" if p['total_pnl']>=0 else 'pt-badge-red'}">
                    {p['total_pnl_pct']:+.2f}%</span></td>
            </tr></tfoot></table>"""
            st.markdown(html, unsafe_allow_html=True)

        with tab_pos:
            html2 = """<table class="styled-table" style="width:100%">
            <thead><tr>
                <th>Instrument</th><th>Type</th><th>Qty</th>
                <th>Avg Price</th><th>LTP</th><th>P&L</th><th>Expiry</th>
            </tr></thead><tbody>"""
            for pos in p["positions"]:
                pnl_color = "#00e676" if pos["pnl"] >= 0 else "#ff5252"
                type_badges = {"OPTIONS":"pt-badge-blue","FUTURES":"pt-badge-green","EQUITY":"pt-badge-blue"}
                html2 += f"""<tr>
                    <td style="color:#82b1ff;font-weight:600;">{pos['symbol']}</td>
                    <td><span class="{type_badges.get(pos['type'],'')}">{pos['type']}</span></td>
                    <td>{pos['qty']}</td>
                    <td style="font-family:monospace;">₹{pos['avg']:,.2f}</td>
                    <td style="font-family:monospace;">₹{pos['ltp']:,.2f}</td>
                    <td style="color:{pnl_color};font-family:monospace;">₹{pos['pnl']:,.0f}</td>
                    <td style="color:#7986cb;">{pos['expiry']}</td>
                </tr>"""
            html2 += "</tbody></table>"
            st.markdown(html2, unsafe_allow_html=True)

            if st.button("⊠ Square Off All Positions", key="square_all"):
                st.error("⚠️ This will square off ALL open positions. Connect Angel SmartAPI to execute.")

        with tab_pnl:
            # Simulated cumulative P&L curve
            days = 252
            dates = [datetime.today() - timedelta(days=i) for i in range(days, 0, -1)]
            np.random.seed(42)
            daily_ret = np.random.normal(0.001, 0.012, days)
            cum_pnl = np.cumsum(daily_ret) * p["total_invested"]

            fig = go.Figure()
            # Shaded area below 0
            fig.add_trace(go.Scatter(x=dates, y=np.where(cum_pnl < 0, cum_pnl, 0),
                                      fill="tozeroy", fillcolor="rgba(255,82,82,0.1)",
                                      line=dict(width=0), showlegend=False, name="Loss"))
            fig.add_trace(go.Scatter(x=dates, y=np.where(cum_pnl >= 0, cum_pnl, 0),
                                      fill="tozeroy", fillcolor="rgba(0,230,118,0.1)",
                                      line=dict(width=0), showlegend=False, name="Profit"))
            fig.add_trace(go.Scatter(x=dates, y=cum_pnl,
                                      line=dict(color="#2979ff", width=2),
                                      name="Cumulative P&L"))
            fig.add_hline(y=0, line=dict(color="#455a7a", width=1, dash="dot"))
            fig.update_layout(**PLOTLY_DARK, height=320,
                               title="Portfolio P&L (1 Year)",
                               yaxis_title="P&L (₹)")
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

            # Drawdown
            running_max = np.maximum.accumulate(cum_pnl)
            drawdown = (cum_pnl - running_max) / (running_max + 1e-9) * 100
            fig_dd = go.Figure()
            fig_dd.add_trace(go.Scatter(x=dates, y=drawdown,
                                         fill="tozeroy", fillcolor="rgba(255,82,82,0.15)",
                                         line=dict(color="#ff5252", width=1.5),
                                         name="Drawdown %"))
            fig_dd.update_layout(**PLOTLY_DARK, height=160, title="Drawdown (%)",
                                   yaxis_title="%")
            st.plotly_chart(fig_dd, use_container_width=True, config={"displayModeBar": False})

        with tab_analytics:
            a = st.columns(4)
            np.random.seed(42)
            returns = np.random.normal(0.001, 0.012, 252)
            sharpe = round(returns.mean() / returns.std() * np.sqrt(252), 2)
            win_rate = round(np.sum(returns > 0) / len(returns) * 100, 1)
            max_dd = round(min(np.cumsum(returns)) * 100, 2)
            calmar = round(returns.mean() * 252 / abs(max_dd / 100 + 1e-9), 2)
            with a[0]: st.metric("Sharpe Ratio", sharpe)
            with a[1]: st.metric("Win Rate", f"{win_rate}%")
            with a[2]: st.metric("Max Drawdown", f"{max_dd:.1f}%")
            with a[3]: st.metric("Calmar Ratio", calmar)

            col_a, col_b = st.columns(2)
            with col_a:
                # Sector allocation
                holdings_df = pd.DataFrame(p["holdings"])
                sector_map = {
                    "RELIANCE": "Energy", "TCS": "IT", "HDFCBANK": "Banking",
                    "INFY": "IT", "KOTAKBANK": "Banking", "BAJFINANCE": "NBFC",
                    "ASIANPAINT": "Consumer", "SUNPHARMA": "Pharma"
                }
                holdings_df["sector"] = holdings_df["symbol"].map(sector_map).fillna("Others")
                sector_alloc = holdings_df.groupby("sector")["current"].sum()
                fig_pie = go.Figure(go.Pie(
                    labels=sector_alloc.index,
                    values=sector_alloc.values,
                    hole=0.5,
                    marker=dict(colors=["#2979ff","#00e676","#ff9100","#ffd740","#ff5252","#e040fb"]),
                    textfont=dict(size=10, color="#e8eaf6"),
                ))
                fig_pie.update_layout(paper_bgcolor="#131c2e", plot_bgcolor="#131c2e",
                                       height=250, margin=dict(l=10, r=10, t=30, b=10),
                                       font=dict(color="#7986cb"),
                                       title=dict(text="Sector Allocation", font=dict(size=11, color="#7986cb")),
                                       legend=dict(font=dict(size=9)))
                st.plotly_chart(fig_pie, use_container_width=True, config={"displayModeBar": False})

            with col_b:
                # P&L by stock
                holdings_df_sorted = pd.DataFrame(p["holdings"]).sort_values("pnl")
                fig_bar = go.Figure(go.Bar(
                    y=holdings_df_sorted["symbol"],
                    x=holdings_df_sorted["pnl"],
                    orientation="h",
                    marker_color=["#00e676" if v >= 0 else "#ff5252" for v in holdings_df_sorted["pnl"]],
                    marker_line_width=0,
                ))
                fig_bar.update_layout(paper_bgcolor="#131c2e", plot_bgcolor="#131c2e",
                                       height=250, margin=dict(l=10, r=10, t=30, b=10),
                                       font=dict(color="#7986cb"),
                                       xaxis=dict(gridcolor="#1e2d47"),
                                       yaxis=dict(gridcolor="#1e2d47"),
                                       title=dict(text="P&L by Stock (₹)", font=dict(size=11, color="#7986cb")))
                st.plotly_chart(fig_bar, use_container_width=True, config={"displayModeBar": False})

    with col_right:
        # Margin utilisation
        st.markdown('<div class="pt-card">', unsafe_allow_html=True)
        st.markdown('<div class="pt-header">MARGIN UTILISATION</div>', unsafe_allow_html=True)
        margin_pct = p["used_margin"] / p["total_margin"] * 100
        fig_margin = go.Figure(go.Indicator(
            mode="gauge+number",
            value=margin_pct,
            number={"suffix": "%", "font": {"color": "#e8eaf6", "size": 28}},
            gauge={
                "axis": {"range": [0, 100], "tickcolor": "#455a7a"},
                "bar": {"color": "#ffd740" if margin_pct < 70 else "#ff5252", "thickness": 0.35},
                "bgcolor": "#0f1629",
                "bordercolor": "#1e2d47",
                "steps": [
                    {"range": [0, 50], "color": "rgba(0,230,118,0.1)"},
                    {"range": [50, 80], "color": "rgba(255,215,64,0.1)"},
                    {"range": [80, 100], "color": "rgba(255,82,82,0.1)"},
                ],
            }
        ))
        fig_margin.update_layout(paper_bgcolor="#131c2e", height=180,
                                   margin=dict(l=20, r=20, t=20, b=10),
                                   font=dict(color="#7986cb"))
        st.plotly_chart(fig_margin, use_container_width=True, config={"displayModeBar": False})
        st.markdown(f"""
        <div style="font-size:0.78rem;">
            <div style="display:flex;justify-content:space-between;padding:4px 0;border-bottom:1px solid #1e2d4740;">
                <span style="color:#7986cb;">Available</span>
                <span style="font-family:monospace;color:#00e676;">₹{p['available_margin']:,.0f}</span>
            </div>
            <div style="display:flex;justify-content:space-between;padding:4px 0;border-bottom:1px solid #1e2d4740;">
                <span style="color:#7986cb;">Used</span>
                <span style="font-family:monospace;color:#ffd740;">₹{p['used_margin']:,.0f}</span>
            </div>
            <div style="display:flex;justify-content:space-between;padding:4px 0;">
                <span style="color:#7986cb;">Total</span>
                <span style="font-family:monospace;color:#e8eaf6;">₹{p['total_margin']:,.0f}</span>
            </div>
        </div>""", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

        # Quick P&L summary
        st.markdown('<div class="pt-card">', unsafe_allow_html=True)
        st.markdown('<div class="pt-header">P&L SUMMARY</div>', unsafe_allow_html=True)
        pnl_data = [
            ("Realised P&L (Today)", f"₹{random.uniform(3000, 15000):,.0f}", "#00e676"),
            ("Unrealised P&L", f"₹{p['total_pnl']:,.0f}", "#00e676" if p["total_pnl"]>0 else "#ff5252"),
            ("Day P&L", f"₹{p['day_pnl']:,.0f}", "#00e676" if p["day_pnl"]>0 else "#ff5252"),
            ("MTD P&L", f"₹{random.uniform(20000, 80000):,.0f}", "#00e676"),
            ("YTD P&L", f"₹{random.uniform(100000, 500000):,.0f}", "#00e676"),
            ("XIRR", f"{random.uniform(12, 28):.1f}%", "#00e676"),
        ]
        for label, val, color in pnl_data:
            st.markdown(f"""
            <div style="display:flex;justify-content:space-between;padding:6px 0;
                 border-bottom:1px solid #1e2d4740;font-size:0.8rem;">
                <span style="color:#7986cb;">{label}</span>
                <span style="font-family:monospace;color:{color};">{val}</span>
            </div>""", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
