import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from data.live_data  import (
    get_live_indices, get_fii_dii, get_screener_data, get_ohlcv,
    GLOBAL_INDICES, MCX_COMMODITIES,
)
from data.nse_api import get_nse_vix

PLOTLY_DARK = dict(
    paper_bgcolor="#0a0e1a", plot_bgcolor="#0f1629",
    font=dict(color="#7986cb", family="JetBrains Mono, monospace", size=10),
    xaxis=dict(gridcolor="#1e2d47", linecolor="#1e2d47", showgrid=True),
    yaxis=dict(gridcolor="#1e2d47", linecolor="#1e2d47", showgrid=True),
    margin=dict(l=40, r=20, t=30, b=30),
)

def show():
    # ── Live indices ──────────────────────────────────────────────────────────
    INDICES = get_live_indices()

    # ── Ticker tape ───────────────────────────────────────────────────────────
    tickers = []
    for name, d in INDICES.items():
        color = "#00e676" if d["chg"] >= 0 else "#ff5252"
        sign  = "▲" if d["chg"] >= 0 else "▼"
        tickers.append(
            f'<span class="ticker-item"><b style="color:#e8eaf6">{name}</b>'
            f' <span style="color:{color}">{d["ltp"]:,.2f} {sign}{abs(d["pct"]):.2f}%</span></span>'
        )
    st.markdown(f'<div class="ticker-tape">{"".join(tickers * 3)}</div>', unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    # ── Index cards ───────────────────────────────────────────────────────────
    idx_cols = st.columns(len(INDICES))
    for col, (name, d) in zip(idx_cols, INDICES.items()):
        color  = "#00e676" if d["chg"] >= 0 else "#ff5252"
        sign   = "+" if d["chg"] >= 0 else ""
        bg     = "rgba(0,230,118,0.05)" if d["chg"] >= 0 else "rgba(255,82,82,0.05)"
        border = "#00e676" if d["chg"] >= 0 else "#ff5252"
        with col:
            st.markdown(f"""
            <div style="background:{bg};border:1px solid {border}33;border-top:2px solid {border};
                 border-radius:8px;padding:12px 10px;text-align:center;">
                <div style="font-size:0.62rem;color:#7986cb;text-transform:uppercase;
                     letter-spacing:0.08em;margin-bottom:4px;">{name}</div>
                <div style="font-size:1.05rem;font-weight:700;font-family:monospace;
                     color:#e8eaf6;">{d['ltp']:,.2f}</div>
                <div style="font-size:0.75rem;color:{color};font-family:monospace;margin-top:2px;">
                    {sign}{d['chg']:.2f} ({sign}{d['pct']:.2f}%)</div>
            </div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    col_left, col_mid, col_right = st.columns([2.2, 2.2, 1.6])

    # ── Left: Nifty chart + FII/DII ───────────────────────────────────────────
    with col_left:
        st.markdown('<div class="pt-card">', unsafe_allow_html=True)
        st.markdown('<div class="pt-header">NIFTY 50 · INTRADAY</div>', unsafe_allow_html=True)
        df = get_ohlcv("NIFTY 50", "5min", 78)
        if not df.empty and df["close"].max() > 0:
            fig = go.Figure(data=[go.Candlestick(
                x=df["time"].astype(str), open=df["open"], high=df["high"],
                low=df["low"], close=df["close"],
                increasing_line_color="#00e676", decreasing_line_color="#ff5252",
                increasing_fillcolor="rgba(0,230,118,0.2)",
                decreasing_fillcolor="rgba(255,82,82,0.2)",
                line=dict(width=1),
            )])
            fig.update_layout(**PLOTLY_DARK, height=280, showlegend=False)
            fig.update_xaxes(rangeslider_visible=False, type="category",
                              tickangle=-30, nticks=8)
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("Nifty chart data loading… (Angel One API required for historical OHLCV)")
        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div class="pt-card">', unsafe_allow_html=True)
        st.markdown('<div class="pt-header">FII / DII CASH FLOWS (₹ Cr)</div>', unsafe_allow_html=True)
        fdf = get_fii_dii()
        if not fdf.empty:
            fig2 = go.Figure()
            fig2.add_trace(go.Bar(name="FII Net", x=fdf["Date"], y=fdf["FII Net"],
                                   marker_color=["#00e676" if v > 0 else "#ff5252" for v in fdf["FII Net"]]))
            fig2.add_trace(go.Bar(name="DII Net", x=fdf["Date"], y=fdf["DII Net"],
                                   marker_color=["#82b1ff" if v > 0 else "#ff9100" for v in fdf["DII Net"]]))
            fig2.update_layout(**PLOTLY_DARK, height=200, barmode="group",
                                legend=dict(orientation="h", y=1.1, font=dict(size=9)))
            st.plotly_chart(fig2, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("FII/DII data unavailable (NSE API)")
        st.markdown('</div>', unsafe_allow_html=True)

    # ── Mid: Top movers + sector heatmap ─────────────────────────────────────
    with col_mid:
        st.markdown('<div class="pt-card">', unsafe_allow_html=True)
        st.markdown('<div class="pt-header">TOP MOVERS · NSE</div>', unsafe_allow_html=True)
        sdf = get_screener_data()
        tab_g, tab_l, tab_oi = st.tabs(["🟢 Gainers", "🔴 Losers", "📊 OI Surge"])

        def _movers_html(rows, pct_col):
            html = '<table class="styled-table"><thead><tr><th>Symbol</th><th>LTP</th><th>Chg%</th><th>Volume</th></tr></thead><tbody>'
            for _, r in rows.iterrows():
                badge = "pt-badge-green" if r[pct_col] > 0 else "pt-badge-red"
                sign  = "+" if r[pct_col] > 0 else ""
                html += f"""<tr>
                    <td>{r['Symbol']}</td>
                    <td>₹{r['LTP']:,.2f}</td>
                    <td><span class="{badge}">{sign}{r[pct_col]:.2f}%</span></td>
                    <td>{r['Volume']/1e5:.1f}L</td></tr>"""
            return html + "</tbody></table>"

        with tab_g:
            if not sdf.empty:
                st.markdown(_movers_html(sdf.nlargest(8, "Chg%"), "Chg%"), unsafe_allow_html=True)
            else:
                st.info("Loading…")
        with tab_l:
            if not sdf.empty:
                st.markdown(_movers_html(sdf.nsmallest(8, "Chg%"), "Chg%"), unsafe_allow_html=True)
            else:
                st.info("Loading…")
        with tab_oi:
            if not sdf.empty:
                top_oi = sdf.nlargest(8, "OI Chg%")
                html = '<table class="styled-table"><thead><tr><th>Symbol</th><th>LTP</th><th>Price%</th><th>OI Chg%</th></tr></thead><tbody>'
                for _, r in top_oi.iterrows():
                    pc = "pt-price-up" if r["Chg%"] > 0 else "pt-price-down"
                    b  = "pt-badge-green" if r["OI Chg%"] > 0 else "pt-badge-red"
                    html += f"""<tr><td>{r['Symbol']}</td><td>₹{r['LTP']:,.2f}</td>
                        <td class="{pc}">{r['Chg%']:+.2f}%</td>
                        <td><span class="{b}">{r['OI Chg%']:+.1f}%</span></td></tr>"""
                st.markdown(html + "</tbody></table>", unsafe_allow_html=True)
            else:
                st.info("Loading…")
        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div class="pt-card">', unsafe_allow_html=True)
        st.markdown('<div class="pt-header">SECTOR PERFORMANCE</div>', unsafe_allow_html=True)
        if not sdf.empty:
            sector_perf = sdf.groupby("Sector")["Chg%"].mean().reset_index()
            sector_perf.columns = ["Sector", "Avg Chg%"]
            fig3 = px.bar(sector_perf.sort_values("Avg Chg%"),
                           x="Avg Chg%", y="Sector", orientation="h",
                           color="Avg Chg%",
                           color_continuous_scale=[(0,"#ff5252"),(0.5,"#1e2d47"),(1,"#00e676")],
                           color_continuous_midpoint=0)
            fig3.update_layout(**PLOTLY_DARK, height=220, showlegend=False,
                                coloraxis_showscale=False)
            fig3.update_traces(marker_line_width=0)
            st.plotly_chart(fig3, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("Loading sector data…")
        st.markdown('</div>', unsafe_allow_html=True)

    # ── Right: Global indices + VIX ───────────────────────────────────────────
    with col_right:
        st.markdown('<div class="pt-card">', unsafe_allow_html=True)
        st.markdown('<div class="pt-header">GLOBAL INDICES</div>', unsafe_allow_html=True)
        for name, d in GLOBAL_INDICES.items():
            color = "#00e676" if d["chg"] >= 0 else "#ff5252"
            sign  = "▲" if d["chg"] >= 0 else "▼"
            st.markdown(f"""
            <div style="display:flex;justify-content:space-between;align-items:center;
                 padding:6px 0;border-bottom:1px solid #1e2d4740;">
                <span style="font-size:0.78rem;color:#b0bec5;">{name}</span>
                <div style="text-align:right;">
                    <div style="font-family:monospace;font-size:0.82rem;color:#e8eaf6;">{d['ltp']:,.0f}</div>
                    <div style="font-size:0.7rem;color:{color};">{sign}{abs(d['pct']):.2f}%</div>
                </div>
            </div>""", unsafe_allow_html=True)
        st.markdown("""
        <div style="font-size:0.65rem;color:#455a7a;margin-top:6px;padding-top:4px;">
            ⚡ Connect a market data feed for live global indices</div>""", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div class="pt-card">', unsafe_allow_html=True)
        st.markdown('<div class="pt-header">MCX COMMODITIES</div>', unsafe_allow_html=True)
        for name, d in MCX_COMMODITIES.items():
            color = "#00e676" if d["chg"] >= 0 else "#ff5252"
            sign  = "▲" if d["chg"] >= 0 else "▼"
            st.markdown(f"""
            <div style="display:flex;justify-content:space-between;align-items:center;
                 padding:6px 0;border-bottom:1px solid #1e2d4740;">
                <div>
                    <div style="font-size:0.78rem;color:#b0bec5;">{name}</div>
                    <div style="font-size:0.62rem;color:#455a7a;">{d['unit']}</div>
                </div>
                <div style="text-align:right;">
                    <div style="font-family:monospace;font-size:0.82rem;color:#e8eaf6;">
                        ₹{d['ltp']:,}</div>
                    <div style="font-size:0.7rem;color:{color};">{sign}{abs(d['pct']):.2f}%</div>
                </div>
            </div>""", unsafe_allow_html=True)
        st.markdown("""
        <div style="font-size:0.65rem;color:#455a7a;margin-top:6px;">
            ⚡ MCX feed via MCX API / Angel WebSocket needed for live prices</div>""",
            unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

        # VIX gauge — live from NSE
        vix_data = get_nse_vix()
        vix = vix_data.get("ltp", 0.0)
        st.markdown('<div class="pt-card">', unsafe_allow_html=True)
        st.markdown('<div class="pt-header">INDIA VIX (LIVE)</div>', unsafe_allow_html=True)
        fig_vix = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=vix,
            delta={"reference": vix_data.get("prev", vix),
                    "decreasing": {"color":"#00e676"}, "increasing": {"color":"#ff5252"}},
            number={"font": {"color":"#e8eaf6","size":28,"family":"JetBrains Mono"}},
            gauge={
                "axis": {"range":[0,40],"tickcolor":"#455a7a","tickfont":{"color":"#455a7a","size":8}},
                "bar":  {"color":"#ffd740","thickness":0.3},
                "bgcolor": "#0f1629", "bordercolor": "#1e2d47",
                "steps": [
                    {"range":[0,12], "color":"rgba(0,230,118,0.15)"},
                    {"range":[12,20],"color":"rgba(255,215,64,0.15)"},
                    {"range":[20,40],"color":"rgba(255,82,82,0.15)"},
                ],
                "threshold": {"line":{"color":"#ff5252","width":2},"thickness":0.75,"value":20},
            }
        ))
        fig_vix.update_layout(paper_bgcolor="#131c2e", plot_bgcolor="#131c2e",
                               height=160, margin=dict(l=20,r=20,t=20,b=10),
                               font=dict(color="#7986cb"))
        st.plotly_chart(fig_vix, use_container_width=True, config={"displayModeBar": False})
        vix_label = "LOW FEAR" if vix < 12 else ("MODERATE" if vix < 20 else "HIGH FEAR")
        badge = "green" if vix < 12 else ("blue" if vix < 20 else "red")
        st.markdown(f'<div style="text-align:center;"><span class="pt-badge-{badge}">{vix_label}</span></div>',
                    unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
