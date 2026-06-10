import streamlit as st
import plotly.express as px
import pandas as pd
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from data.live_data import get_screener_data, NIFTY50

def show():
    st.markdown("""
    <div style="font-size:1.1rem;font-weight:700;color:#e8eaf6;margin-bottom:12px;">
        🔎 Stock Screener · NSE Real-time</div>""", unsafe_allow_html=True)

    df = get_screener_data()

    tab_tech, tab_fund, tab_oi = st.tabs(
        ["⚙️ Technical Screener", "📊 Fundamental Screener", "📈 OI / Options Flow"])

    with tab_tech:
        st.markdown('<div class="pt-card">', unsafe_allow_html=True)
        st.markdown('<div class="pt-header">TECHNICAL FILTERS</div>', unsafe_allow_html=True)

        f1, f2, f3, f4, f5, f6 = st.columns(6)
        with f1:
            rsi_min, rsi_max = st.slider("RSI Range", 0, 100, (0, 100), key="scr_rsi")
        with f2:
            vol_min = st.number_input("Min Vol Ratio", 0.0, 10.0, 0.0, 0.5, key="scr_vol")
        with f3:
            chg_min = st.number_input("Min Chg%", -20.0, 20.0, -20.0, 0.5, key="scr_chgmin")
        with f4:
            chg_max = st.number_input("Max Chg%", -20.0, 20.0, 20.0, 0.5, key="scr_chgmax")
        with f5:
            sectors = ["All"] + sorted(df["Sector"].unique().tolist())
            sector_filter = st.selectbox("Sector", sectors, key="scr_sec")
        with f6:
            preset = st.selectbox("Preset Scan", [
                "None","RSI Oversold (<30)","RSI Overbought (>70)",
                "52W High Breakout","High OI Buildup","Volume Surge (3x+)",
            ], key="scr_preset")

        # Apply preset
        filtered = df.copy()
        if preset == "RSI Oversold (<30)":
            filtered = filtered[filtered["RSI"] < 30]
        elif preset == "RSI Overbought (>70)":
            filtered = filtered[filtered["RSI"] > 70]
        elif preset == "52W High Breakout":
            filtered = filtered[filtered["52W H%"] < 2]
        elif preset == "High OI Buildup":
            filtered = filtered[filtered["OI Chg%"] > 15]
        elif preset == "Volume Surge (3x+)":
            filtered = filtered[filtered["Vol Ratio"] >= 3]

        filtered = filtered[
            (filtered["RSI"] >= rsi_min) & (filtered["RSI"] <= rsi_max) &
            (filtered["Vol Ratio"] >= vol_min) &
            (filtered["Chg%"] >= chg_min) & (filtered["Chg%"] <= chg_max)
        ]
        if sector_filter != "All":
            filtered = filtered[filtered["Sector"] == sector_filter]

        st.markdown(f"""<div style="font-size:0.78rem;color:#7986cb;margin-bottom:8px;">
            Found <b style="color:#2979ff">{len(filtered)}</b> stocks matching criteria</div>""",
            unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

        # Results table
        html = """<table class="styled-table" style="width:100%">
        <thead><tr>
            <th>Symbol</th><th>Sector</th><th>LTP</th><th>Chg%</th>
            <th>RSI</th><th>MACD</th><th>Vol Ratio</th>
            <th>52W H%</th><th>52W L%</th><th>Mkt Cap</th>
        </tr></thead><tbody>"""

        for _, r in filtered.iterrows():
            chg_badge = "pt-badge-green" if r["Chg%"] > 0 else "pt-badge-red"
            rsi_color = "#ff5252" if r["RSI"] > 70 else ("#00e676" if r["RSI"] < 30 else "#7986cb")
            macd_color = "#00e676" if r["MACD"] > 0 else "#ff5252"
            html += f"""<tr>
                <td style="color:#82b1ff;font-weight:600;">{r['Symbol']}</td>
                <td style="color:#7986cb;">{r['Sector']}</td>
                <td style="font-family:monospace;">₹{r['LTP']:,.2f}</td>
                <td><span class="{chg_badge}">{r['Chg%']:+.2f}%</span></td>
                <td style="color:{rsi_color};font-family:monospace;">{r['RSI']:.1f}</td>
                <td style="color:{macd_color};font-family:monospace;">{r['MACD']:+.2f}</td>
                <td style="font-family:monospace;">{r['Vol Ratio']:.2f}x</td>
                <td style="font-family:monospace;">{r['52W H%']:.1f}%</td>
                <td style="font-family:monospace;">{r['52W L%']:.1f}%</td>
                <td style="font-family:monospace;">₹{r['Mkt Cap (Cr)']:.0f}Cr</td>
            </tr>"""
        html += "</tbody></table>"
        st.markdown(html, unsafe_allow_html=True)

        # Scatter plot
        if len(filtered) > 2:
            st.markdown("<br>", unsafe_allow_html=True)
            fig = px.scatter(
                filtered, x="RSI", y="Chg%", size="Volume",
                color="Sector", hover_name="Symbol",
                title="RSI vs Price Change",
                color_discrete_sequence=px.colors.qualitative.Dark24,
            )
            fig.add_vline(x=30, line=dict(color="#00e676", width=1, dash="dot"))
            fig.add_vline(x=70, line=dict(color="#ff5252", width=1, dash="dot"))
            fig.add_hline(y=0, line=dict(color="#455a7a", width=1))
            fig.update_layout(
                paper_bgcolor="#0a0e1a", plot_bgcolor="#0f1629",
                font=dict(color="#7986cb"), height=320,
                xaxis=dict(gridcolor="#1e2d47"), yaxis=dict(gridcolor="#1e2d47"),
                margin=dict(l=40, r=20, t=40, b=30),
            )
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    with tab_fund:
        st.markdown('<div class="pt-card">', unsafe_allow_html=True)
        st.markdown('<div class="pt-header">FUNDAMENTAL FILTERS</div>', unsafe_allow_html=True)
        f1, f2, f3, f4 = st.columns(4)
        with f1:
            pe_max = st.number_input("Max P/E Ratio", 0.0, 200.0, 80.0, 5.0, key="scr_pe")
        with f2:
            mcap_min = st.number_input("Min Mkt Cap (Cr)", 0, 1000000, 0, 10000, key="scr_mc")
        with f3:
            sector2 = st.selectbox("Sector", ["All"] + sorted(df["Sector"].unique().tolist()), key="scr_sec2")
        with f4:
            sort_by = st.selectbox("Sort By", ["Mkt Cap (Cr)","PE Ratio","Chg%"], key="scr_sort")
        st.markdown('</div>', unsafe_allow_html=True)

        fund_df = df.copy()
        fund_df = fund_df[fund_df["PE Ratio"] <= pe_max]
        fund_df = fund_df[fund_df["Mkt Cap (Cr)"] >= mcap_min]
        if sector2 != "All":
            fund_df = fund_df[fund_df["Sector"] == sector2]
        fund_df = fund_df.sort_values(sort_by, ascending=(sort_by not in ["Chg%","Mkt Cap (Cr)"]))

        display_cols = ["Symbol","Sector","LTP","Chg%","PE Ratio","Mkt Cap (Cr)","Vol Ratio"]
        html2 = '<table class="styled-table" style="width:100%"><thead><tr>'
        for c in display_cols:
            html2 += f"<th>{c}</th>"
        html2 += "</tr></thead><tbody>"
        for _, r in fund_df.iterrows():
            chg_b = "pt-badge-green" if r["Chg%"] > 0 else "pt-badge-red"
            html2 += f"""<tr>
                <td style="color:#82b1ff;font-weight:600;">{r['Symbol']}</td>
                <td style="color:#7986cb;">{r['Sector']}</td>
                <td style="font-family:monospace;">₹{r['LTP']:,.2f}</td>
                <td><span class="{chg_b}">{r['Chg%']:+.2f}%</span></td>
                <td style="font-family:monospace;">{r['PE Ratio']:.1f}</td>
                <td style="font-family:monospace;">₹{r['Mkt Cap (Cr)']:.0f}Cr</td>
                <td style="font-family:monospace;">{r['Vol Ratio']:.2f}x</td>
            </tr>"""
        html2 += "</tbody></table>"
        st.markdown(html2, unsafe_allow_html=True)

    with tab_oi:
        st.markdown('<div class="pt-header" style="margin-bottom:8px;">OPTIONS FLOW SCREENER · UNUSUAL ACTIVITY</div>', unsafe_allow_html=True)

        # Simulated options flow data
        import random
        flow_data = []
        for sym in NIFTY50[:25]:
            if random.random() > 0.4:
                flow_data.append({
                    "Time": f"{random.randint(9,14):02d}:{random.randint(0,59):02d}",
                    "Symbol": sym,
                    "Type": random.choice(["CALL","PUT"]),
                    "Strike": round(random.uniform(100, 5000) / 50) * 50,
                    "Expiry": random.choice(["27-Jun","04-Jul","11-Jul"]),
                    "OI Chg": f"{random.randint(10000, 500000):,}",
                    "Premium": f"₹{random.uniform(5, 500):.1f}",
                    "Signal": random.choice(["🦁 BULL SWEEP","🐻 BEAR SWEEP","⚡ UNUSUAL","🔥 GOLDEN"]),
                })
        flow_df = pd.DataFrame(flow_data)

        if len(flow_df) > 0:
            html3 = '<table class="styled-table" style="width:100%"><thead><tr>'
            for c in flow_df.columns:
                html3 += f"<th>{c}</th>"
            html3 += "</tr></thead><tbody>"
            for _, r in flow_df.iterrows():
                type_color = "#00e676" if r["Type"] == "CALL" else "#ff5252"
                html3 += f"""<tr>
                    <td style="color:#7986cb;">{r['Time']}</td>
                    <td style="color:#82b1ff;font-weight:600;">{r['Symbol']}</td>
                    <td style="color:{type_color};font-weight:600;">{r['Type']}</td>
                    <td style="font-family:monospace;">{r['Strike']:.0f}</td>
                    <td style="color:#7986cb;">{r['Expiry']}</td>
                    <td style="font-family:monospace;">{r['OI Chg']}</td>
                    <td style="font-family:monospace;">{r['Premium']}</td>
                    <td>{r['Signal']}</td>
                </tr>"""
            html3 += "</tbody></table>"
            st.markdown(html3, unsafe_allow_html=True)
