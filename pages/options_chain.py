import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from data.live_data import get_option_chain, get_live_indices
from data.nse_api import get_nse_expiry_dates
import random

PLOTLY_DARK = dict(
    paper_bgcolor="#0a0e1a", plot_bgcolor="#0f1629",
    font=dict(color="#7986cb", family="JetBrains Mono, monospace", size=10),
    margin=dict(l=40, r=20, t=30, b=30),
)

def show():
    st.markdown("""
    <div style="display:flex;align-items:center;gap:12px;margin-bottom:12px;">
        <div style="font-size:1.1rem;font-weight:700;color:#e8eaf6;">📋 Option Chain</div>
        <span class="pt-badge-blue">LIVE · 15s REFRESH</span>
    </div>""", unsafe_allow_html=True)

    ctrl = st.columns([1.5, 1.5, 1, 1, 1, 1])
    with ctrl[0]:
        underlying = st.selectbox("Underlying", ["NIFTY","BANKNIFTY","FINNIFTY","MIDCPNIFTY"], key="oc_und")
    with ctrl[1]:
        expiry = st.selectbox("Expiry", ["27-Jun-2024","04-Jul-2024","11-Jul-2024","25-Jul-2024"], key="oc_exp")
    with ctrl[2]:
        show_0dte = st.checkbox("0DTE Mode", key="oc_0dte")
    with ctrl[3]:
        show_greeks = st.checkbox("Greeks", value=True, key="oc_greeks")
    with ctrl[4]:
        if st.button("🔄 Refresh", key="oc_refresh"):
            st.rerun()

    live_idx = get_live_indices()
    spot_map = {"NIFTY": live_idx.get("NIFTY 50",{}).get("ltp",0), "BANKNIFTY": live_idx.get("BANKNIFTY",{}).get("ltp",0), "FINNIFTY": live_idx.get("FINNIFTY",{}).get("ltp",0), "MIDCPNIFTY": live_idx.get("MIDCPNIFTY",{}).get("ltp",0)}
    spot = spot_map.get(underlying, 0) or 22847

    # Key stats
    df = get_option_chain(underlying)
    total_ce_oi = df["CE OI"].sum()
    total_pe_oi = df["PE OI"].sum()
    pcr = round(total_pe_oi / total_ce_oi, 3)

    atm_row = df[df["is_atm"]].iloc[0] if df["is_atm"].any() else df.iloc[len(df)//2]
    atm_iv = (atm_row["CE IV"] + atm_row["PE IV"]) / 2

    max_pain_strike = df.loc[df["CE OI"].add(df["PE OI"]).idxmax(), "Strike"]

    s = st.columns(6)
    stats = [
        ("SPOT", f"₹{spot:,}"),
        ("ATM IV", f"{atm_iv:.1f}%"),
        ("PCR (OI)", f"{pcr:.3f}"),
        ("Max Pain", f"₹{max_pain_strike:,}"),
        ("Total CE OI", f"{total_ce_oi/1e7:.2f}Cr"),
        ("Total PE OI", f"{total_pe_oi/1e7:.2f}Cr"),
    ]
    for col, (k, v) in zip(s, stats):
        with col:
            st.metric(k, v)

    tab_chain, tab_oi, tab_pcr, tab_iv = st.tabs(
        ["📊 Option Chain", "📈 OI Analysis", "📉 PCR Chart", "🌊 IV Skew"])

    with tab_chain:
        # Render styled option chain table
        st.markdown("""
        <style>
        .oc-table { width:100%; border-collapse:collapse; font-size:0.75rem; font-family:monospace; }
        .oc-table th { background:#0f1629; color:#455a7a; text-transform:uppercase;
                       font-size:0.62rem; letter-spacing:0.06em; padding:8px 6px;
                       border-bottom:1px solid #1e2d47; }
        .oc-table td { padding:5px 6px; border-bottom:1px solid #1e2d4730; }
        .oc-table .ce { text-align:right; }
        .oc-table .strike { text-align:center; font-weight:700; }
        .oc-table .pe { text-align:left; }
        .atm-row td { background:rgba(41,121,255,0.1) !important; }
        .atm-row .strike-cell { color:#2979ff !important; }
        .oi-bar-ce { display:inline-block; background:rgba(0,230,118,0.3);
                     border-radius:2px; height:10px; vertical-align:middle; }
        .oi-bar-pe { display:inline-block; background:rgba(255,82,82,0.3);
                     border-radius:2px; height:10px; vertical-align:middle; }
        </style>
        """, unsafe_allow_html=True)

        max_oi = df[["CE OI","PE OI"]].values.max()

        html = '<table class="oc-table"><thead><tr>'
        if show_greeks:
            ce_cols = ["CE OI", "CE IV", "CE Delta", "CE LTP", "CE Chg"]
        else:
            ce_cols = ["CE OI", "CE Volume", "CE IV", "CE LTP", "CE Chg"]

        for c in ce_cols:
            html += f'<th class="ce">{c.replace("CE ","")}</th>'
        html += '<th class="strike" style="background:#131c2e;">STRIKE</th>'
        if show_greeks:
            pe_cols = ["PE Chg", "PE LTP", "PE Delta", "PE IV", "PE OI"]
        else:
            pe_cols = ["PE Chg", "PE LTP", "PE IV", "PE Volume", "PE OI"]

        for c in pe_cols:
            html += f'<th class="pe">{c.replace("PE ","")}</th>'
        html += '</tr></thead><tbody>'

        for _, row in df.iterrows():
            is_atm = row["is_atm"]
            tr_class = "atm-row" if is_atm else ""
            html += f'<tr class="{tr_class}">'

            # CE side
            oi_w = int(row["CE OI"] / max_oi * 80)
            ce_chg_color = "#00e676" if row["CE Chg"] >= 0 else "#ff5252"
            if show_greeks:
                html += f'<td class="ce"><div style="display:flex;align-items:center;gap:4px;justify-content:flex-end"><span class="oi-bar-ce" style="width:{oi_w}px;"></span>{row["CE OI"]/1e5:.0f}L</div></td>'
                html += f'<td class="ce" style="color:#ffd740;">{row["CE IV"]:.1f}%</td>'
                html += f'<td class="ce" style="color:#7986cb;">{row["CE Delta"]:.2f}</td>'
            else:
                html += f'<td class="ce"><div style="display:flex;align-items:center;gap:4px;justify-content:flex-end"><span class="oi-bar-ce" style="width:{oi_w}px;"></span>{row["CE OI"]/1e5:.0f}L</div></td>'
                html += f'<td class="ce" style="color:#7986cb;">{row["CE Volume"]/1e3:.0f}K</td>'
                html += f'<td class="ce" style="color:#ffd740;">{row["CE IV"]:.1f}%</td>'
            html += f'<td class="ce" style="font-weight:600;">{row["CE LTP"]:.2f}</td>'
            html += f'<td class="ce" style="color:{ce_chg_color};">{row["CE Chg"]:+.1f}</td>'

            # Strike
            atm_style = "color:#2979ff;font-size:0.85rem;" if is_atm else "color:#e8eaf6;"
            atm_marker = " 🎯" if is_atm else ""
            html += f'<td class="strike strike-cell" style="background:#131c2e;{atm_style}">{int(row["Strike"])}{atm_marker}</td>'

            # PE side
            pe_chg_color = "#00e676" if row["PE Chg"] >= 0 else "#ff5252"
            html += f'<td class="pe" style="color:{pe_chg_color};">{row["PE Chg"]:+.1f}</td>'
            html += f'<td class="pe" style="font-weight:600;">{row["PE LTP"]:.2f}</td>'
            if show_greeks:
                html += f'<td class="pe" style="color:#7986cb;">{row["PE Delta"]:.2f}</td>'
                html += f'<td class="pe" style="color:#ffd740;">{row["PE IV"]:.1f}%</td>'
            else:
                html += f'<td class="pe" style="color:#ffd740;">{row["PE IV"]:.1f}%</td>'
                html += f'<td class="pe" style="color:#7986cb;">{row["PE Volume"]/1e3:.0f}K</td>'

            pe_oi_w = int(row["PE OI"] / max_oi * 80)
            html += f'<td class="pe"><div style="display:flex;align-items:center;gap:4px"><span class="oi-bar-pe" style="width:{pe_oi_w}px;"></span>{row["PE OI"]/1e5:.0f}L</div></td>'
            html += '</tr>'

        html += '</tbody></table>'
        st.markdown(html, unsafe_allow_html=True)

    with tab_oi:
        col1, col2 = st.columns(2)
        with col1:
            st.markdown('<div class="pt-header" style="margin-bottom:8px;">CE vs PE OPEN INTEREST</div>', unsafe_allow_html=True)
            fig = go.Figure()
            fig.add_trace(go.Bar(name="CE OI", x=df["Strike"].astype(str),
                                  y=df["CE OI"]/1e5, marker_color="rgba(0,230,118,0.6)",
                                  marker_line_width=0))
            fig.add_trace(go.Bar(name="PE OI", x=df["Strike"].astype(str),
                                  y=df["PE OI"]/1e5, marker_color="rgba(255,82,82,0.6)",
                                  marker_line_width=0))
            fig.add_vline(x=str(int(df[df["is_atm"]]["Strike"].values[0]) if df["is_atm"].any() else df["Strike"].mean()),
                           line=dict(color="#2979ff", width=2, dash="dot"))
            fig.update_layout(**PLOTLY_DARK, height=320, barmode="group",
                               xaxis_title="Strike", yaxis_title="OI (Lakh)",
                               legend=dict(orientation="h", y=1.05))
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

        with col2:
            st.markdown('<div class="pt-header" style="margin-bottom:8px;">OI CHANGE HEATMAP</div>', unsafe_allow_html=True)
            # OI change as heatmap
            heatmap_data = df[["Strike","CE OI Chg","PE OI Chg"]].copy()
            heatmap_data["CE OI Chg"] = heatmap_data["CE OI Chg"] / 1e4
            heatmap_data["PE OI Chg"] = heatmap_data["PE OI Chg"] / 1e4

            fig2 = go.Figure(data=go.Heatmap(
                z=[heatmap_data["CE OI Chg"].values, heatmap_data["PE OI Chg"].values],
                x=heatmap_data["Strike"].astype(str).values,
                y=["CE", "PE"],
                colorscale=[[0,"#ff1744"],[0.5,"#0f1629"],[1,"#00e676"]],
                zmid=0,
                colorbar=dict(tickfont=dict(color="#7986cb"), thickness=10),
            ))
            fig2.update_layout(**PLOTLY_DARK, height=320,
                                xaxis_title="Strike", yaxis_title="")
            st.plotly_chart(fig2, use_container_width=True, config={"displayModeBar": False})

        # Max pain chart
        st.markdown('<div class="pt-header" style="margin-bottom:8px;">MAX PAIN ANALYSIS</div>', unsafe_allow_html=True)
        pain_vals = []
        for k in df["Strike"]:
            ce_pain = df[df["Strike"] >= k]["CE OI"].sum() * abs(k - spot)
            pe_pain = df[df["Strike"] <= k]["PE OI"].sum() * abs(k - spot)
            pain_vals.append(ce_pain + pe_pain)
        df["max_pain"] = pain_vals

        fig3 = go.Figure()
        fig3.add_trace(go.Scatter(x=df["Strike"].astype(str), y=df["max_pain"]/1e7,
                                   fill="tozeroy", fillcolor="rgba(41,121,255,0.1)",
                                   line=dict(color="#2979ff", width=2), name="Pain Value"))
        fig3.add_vline(x=str(int(df.loc[df["max_pain"].idxmin(), "Strike"])),
                        line=dict(color="#ffd740", width=2, dash="dash"),
                        annotation_text="Max Pain", annotation_font=dict(color="#ffd740"))
        fig3.update_layout(**PLOTLY_DARK, height=200,
                            xaxis_title="Strike", yaxis_title="Pain (₹ Cr)")
        st.plotly_chart(fig3, use_container_width=True, config={"displayModeBar": False})

    with tab_pcr:
        strikes = df["Strike"].values
        pcr_vals = (df["PE OI"] / df["CE OI"]).values
        fig4 = go.Figure()
        fig4.add_trace(go.Bar(x=strikes.astype(str), y=pcr_vals,
                               marker_color=["#00e676" if v > 1 else "#ff5252" for v in pcr_vals],
                               name="PCR", marker_line_width=0))
        fig4.add_hline(y=1.0, line=dict(color="#ffd740", width=1.5, dash="dot"),
                        annotation_text="PCR=1 (Neutral)")
        fig4.update_layout(**PLOTLY_DARK, height=400,
                            title="Put-Call Ratio by Strike",
                            xaxis_title="Strike", yaxis_title="PCR")
        st.plotly_chart(fig4, use_container_width=True, config={"displayModeBar": False})

    with tab_iv:
        fig5 = go.Figure()
        fig5.add_trace(go.Scatter(x=df["Strike"].astype(str), y=df["CE IV"],
                                   line=dict(color="#00e676", width=2),
                                   mode="lines+markers", name="Call IV",
                                   marker=dict(size=4)))
        fig5.add_trace(go.Scatter(x=df["Strike"].astype(str), y=df["PE IV"],
                                   line=dict(color="#ff5252", width=2),
                                   mode="lines+markers", name="Put IV",
                                   marker=dict(size=4)))
        avg_iv = (df["CE IV"] + df["PE IV"]) / 2
        fig5.add_trace(go.Scatter(x=df["Strike"].astype(str), y=avg_iv,
                                   line=dict(color="#ffd740", width=1.5, dash="dot"),
                                   name="Avg IV", opacity=0.7))
        fig5.update_layout(**PLOTLY_DARK, height=380,
                            title=f"IV Skew — {underlying} | ATM IV: {atm_iv:.1f}%",
                            xaxis_title="Strike", yaxis_title="IV (%)",
                            legend=dict(orientation="h", y=1.05))
        st.plotly_chart(fig5, use_container_width=True, config={"displayModeBar": False})
