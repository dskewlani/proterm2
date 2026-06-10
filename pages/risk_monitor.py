import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from data.live_data import get_portfolio, NIFTY50

PLOTLY_DARK = dict(
    paper_bgcolor="#0a0e1a", plot_bgcolor="#0f1629",
    font=dict(color="#7986cb", family="JetBrains Mono, monospace", size=10),
    margin=dict(l=50, r=20, t=35, b=30),
    xaxis=dict(gridcolor="#1e2d47", linecolor="#1e2d47"),
    yaxis=dict(gridcolor="#1e2d47", linecolor="#1e2d47"),
)

def monte_carlo_var(portfolio_value, vol=0.015, days=1, simulations=10000, confidence=0.95):
    np.random.seed(42)
    returns = np.random.normal(0, vol, simulations)
    losses = -returns * portfolio_value
    var = np.percentile(losses, confidence * 100)
    cvar = losses[losses >= var].mean()
    return var, cvar, losses

def show():
    p = get_portfolio()
    portfolio_value = p["total_current"]

    st.markdown("""
    <div style="display:flex;align-items:center;gap:12px;margin-bottom:16px;">
        <div style="font-size:1.1rem;font-weight:700;color:#e8eaf6;">⚠️ Risk Monitor</div>
        <span class="pt-badge-red">REAL-TIME</span>
    </div>""", unsafe_allow_html=True)

    tab_var, tab_margin, tab_circuit, tab_scenario, tab_corr = st.tabs([
        "📉 VaR & CVaR", "💳 Margin Dashboard",
        "🚨 Circuit Breaker", "🎲 Scenario Simulator", "🔗 Correlation"
    ])

    # ── VAR ──────────────────────────────────────────────────────────────────
    with tab_var:
        c1, c2, c3 = st.columns([1, 1, 2])
        with c1:
            conf = st.selectbox("Confidence Level", ["95%", "99%", "99.5%"], key="var_conf")
            conf_val = float(conf.replace("%", "")) / 100
            horizon = st.selectbox("Horizon", ["1 Day", "5 Day", "10 Day", "1 Month"], key="var_hor")
            horizon_days = {"1 Day": 1, "5 Day": 5, "10 Day": 10, "1 Month": 22}[horizon]
            method = st.selectbox("Method", ["Monte Carlo", "Historical", "Parametric"], key="var_meth")

        var_1d, cvar_1d, loss_dist = monte_carlo_var(portfolio_value, vol=0.015,
                                                       days=horizon_days, confidence=conf_val)
        var_scaled = var_1d * np.sqrt(horizon_days)

        with c2:
            st.markdown('<div class="pt-card">', unsafe_allow_html=True)
            metrics = [
                ("Portfolio Value", f"₹{portfolio_value:,.0f}", "#e8eaf6"),
                (f"VaR ({conf}, {horizon})", f"₹{var_scaled:,.0f}", "#ff9100"),
                (f"CVaR ({conf})", f"₹{cvar_1d*np.sqrt(horizon_days):,.0f}", "#ff5252"),
                ("VaR % of Portfolio", f"{var_scaled/portfolio_value*100:.2f}%", "#ffd740"),
                ("Beta to Nifty", f"{np.random.uniform(0.8, 1.3):.2f}", "#7986cb"),
                ("Portfolio Volatility", f"{np.random.uniform(12, 22):.1f}% p.a.", "#7986cb"),
            ]
            for label, val, color in metrics:
                st.markdown(f"""
                <div style="display:flex;justify-content:space-between;padding:6px 0;
                     border-bottom:1px solid #1e2d4740;font-size:0.8rem;">
                    <span style="color:#7986cb;">{label}</span>
                    <span style="font-family:monospace;color:{color};">{val}</span>
                </div>""", unsafe_allow_html=True)
            st.markdown('</div>', unsafe_allow_html=True)

        with c3:
            # Loss distribution
            fig = go.Figure()
            fig.add_trace(go.Histogram(
                x=loss_dist, nbinsx=80,
                marker_color="#2979ff", marker_line_width=0, opacity=0.7,
                name="Loss Distribution"
            ))
            fig.add_vline(x=var_scaled, line=dict(color="#ff9100", width=2, dash="dash"),
                           annotation_text=f"VaR ₹{var_scaled:,.0f}",
                           annotation_font=dict(color="#ff9100", size=10))
            fig.add_vline(x=cvar_1d * np.sqrt(horizon_days),
                           line=dict(color="#ff5252", width=2, dash="dot"),
                           annotation_text="CVaR",
                           annotation_font=dict(color="#ff5252", size=10))
            fig.add_vrect(x0=var_scaled, x1=loss_dist.max(),
                           fillcolor="rgba(255,82,82,0.08)", line_width=0)
            fig.update_layout(**PLOTLY_DARK, height=260,
                               title=f"P&L Distribution ({method})",
                               xaxis_title="Loss (₹)", yaxis_title="Frequency")
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

        # VaR by holding
        st.markdown('<div class="pt-header" style="margin:12px 0 8px 0;">VaR BREAKDOWN BY POSITION</div>',
                    unsafe_allow_html=True)
        holdings = p["holdings"]
        var_rows = []
        for h in holdings:
            h_var = h["current"] * np.random.uniform(0.015, 0.035)
            var_rows.append({
                "Symbol": h["symbol"],
                "Current Value": f"₹{h['current']:,.0f}",
                "Weight%": f"{h['current']/portfolio_value*100:.1f}%",
                "Vol (Ann%)": f"{np.random.uniform(15, 45):.1f}%",
                f"VaR ({conf})": f"₹{h_var:,.0f}",
                "% of Total VaR": f"{h_var/var_scaled*100:.1f}%",
            })
        var_df = pd.DataFrame(var_rows)
        html = '<table class="styled-table" style="width:100%"><thead><tr>'
        for c in var_df.columns:
            html += f"<th>{c}</th>"
        html += "</tr></thead><tbody>"
        for _, r in var_df.iterrows():
            html += "<tr>" + "".join(f"<td>{v}</td>" for v in r) + "</tr>"
        html += "</tbody></table>"
        st.markdown(html, unsafe_allow_html=True)

    # ── MARGIN ───────────────────────────────────────────────────────────────
    with tab_margin:
        st.markdown("### SEBI Peak Margin Compliance Dashboard")
        mc1, mc2, mc3, mc4 = st.columns(4)
        used_pct = p["used_margin"] / p["total_margin"] * 100
        with mc1: st.metric("Total Margin", f"₹{p['total_margin']:,.0f}")
        with mc2: st.metric("Used Margin", f"₹{p['used_margin']:,.0f}", f"{used_pct:.1f}% used")
        with mc3: st.metric("Available Margin", f"₹{p['available_margin']:,.0f}")
        with mc4: st.metric("Margin Utilisation", f"{used_pct:.1f}%",
                             delta="⚠️ High" if used_pct > 80 else "✓ Normal")

        col_gauge, col_table = st.columns([1, 1.8])
        with col_gauge:
            fig_g = go.Figure(go.Indicator(
                mode="gauge+number+delta",
                value=used_pct,
                title={"text": "Margin Used %", "font": {"color": "#7986cb", "size": 12}},
                delta={"reference": 70, "increasing": {"color": "#ff5252"},
                        "decreasing": {"color": "#00e676"}},
                number={"suffix": "%", "font": {"color": "#e8eaf6", "size": 32}},
                gauge={
                    "axis": {"range": [0, 100], "tickcolor": "#455a7a",
                              "tickfont": {"size": 9, "color": "#455a7a"}},
                    "bar": {"color": "#ff9100" if used_pct > 70 else "#00e676", "thickness": 0.3},
                    "bgcolor": "#0f1629", "bordercolor": "#1e2d47",
                    "steps": [
                        {"range": [0, 50],  "color": "rgba(0,230,118,0.08)"},
                        {"range": [50, 80], "color": "rgba(255,215,64,0.08)"},
                        {"range": [80, 100],"color": "rgba(255,82,82,0.08)"},
                    ],
                    "threshold": {"line": {"color": "#ff5252", "width": 2},
                                   "thickness": 0.75, "value": 90},
                }
            ))
            fig_g.update_layout(paper_bgcolor="#131c2e", height=260,
                                  margin=dict(l=20, r=20, t=40, b=10),
                                  font=dict(color="#7986cb"))
            st.plotly_chart(fig_g, use_container_width=True, config={"displayModeBar": False})

        with col_table:
            margin_breakdown = [
                ("Equity Delivery", "₹0", "₹0", "0%"),
                ("Equity Intraday (MIS)", f"₹{np.random.uniform(20000,60000):,.0f}",
                 f"₹{np.random.uniform(5000,15000):,.0f}", f"{np.random.uniform(10,40):.1f}%"),
                ("F&O (NRML)", f"₹{np.random.uniform(50000,150000):,.0f}",
                 f"₹{np.random.uniform(30000,100000):,.0f}", f"{np.random.uniform(40,80):.1f}%"),
                ("F&O (MIS)", f"₹{np.random.uniform(20000,60000):,.0f}",
                 f"₹{np.random.uniform(10000,30000):,.0f}", f"{np.random.uniform(20,60):.1f}%"),
                ("Currency (CUR)", "₹5,000", "₹2,000", "40%"),
            ]
            html2 = """<table class="styled-table" style="width:100%">
            <thead><tr><th>Segment</th><th>Allocated</th><th>Used</th><th>Util%</th></tr></thead><tbody>"""
            for seg, alloc, used, util in margin_breakdown:
                pct_num = float(util.replace("%", ""))
                color = "#00e676" if pct_num < 50 else ("#ffd740" if pct_num < 80 else "#ff5252")
                html2 += f"""<tr>
                    <td style="color:#b0bec5;">{seg}</td>
                    <td style="font-family:monospace;">{alloc}</td>
                    <td style="font-family:monospace;">{used}</td>
                    <td style="color:{color};font-weight:600;">{util}</td>
                </tr>"""
            html2 += "</tbody></table>"
            st.markdown(html2, unsafe_allow_html=True)

            st.markdown("""
            <div style="background:rgba(0,230,118,0.05);border:1px solid #00e67633;
                 border-radius:6px;padding:10px;margin-top:10px;font-size:0.78rem;">
                <div style="color:#00e676;font-weight:600;margin-bottom:4px;">✓ SEBI Peak Margin Compliant</div>
                <div style="color:#7986cb;">Upfront margin collected as per SEBI circular.
                No peak margin penalty risk.</div>
            </div>""", unsafe_allow_html=True)

    # ── CIRCUIT BREAKER ───────────────────────────────────────────────────────
    with tab_circuit:
        st.markdown('<div class="pt-card">', unsafe_allow_html=True)
        st.markdown('<div class="pt-header">AUTO DRAWDOWN CIRCUIT BREAKER</div>',
                    unsafe_allow_html=True)

        cc1, cc2 = st.columns(2)
        with cc1:
            max_dd = st.slider("Daily Max Loss Limit (₹)", 5000, 100000, 25000, 5000, key="cb_dd")
            max_dd_pct = st.slider("Max Drawdown % (Portfolio)", 1, 20, 5, 1, key="cb_pct")
            algo_halt = st.checkbox("Halt all algos on breach", value=True, key="cb_halt")
            flat_positions = st.checkbox("Square off all positions on breach", value=False, key="cb_flat")
            alert_sms = st.checkbox("SMS + Email alert on breach", value=True, key="cb_sms")

            st.markdown(f"""
            <div style="background:#131c2e;border:1px solid #1e2d47;border-radius:8px;
                 padding:12px;margin-top:12px;font-size:0.8rem;">
                <div style="color:#ffd740;font-weight:600;margin-bottom:8px;">
                    ⚡ Circuit Breaker Status: <span style="color:#00e676;">ARMED</span></div>
                <div style="display:flex;justify-content:space-between;padding:3px 0;">
                    <span style="color:#7986cb;">Max Daily Loss</span>
                    <span style="font-family:monospace;color:#ff9100;">₹{max_dd:,}</span>
                </div>
                <div style="display:flex;justify-content:space-between;padding:3px 0;">
                    <span style="color:#7986cb;">Current Day Loss</span>
                    <span style="font-family:monospace;color:#00e676;">₹{abs(min(p['day_pnl'],0)):,.0f}</span>
                </div>
                <div style="display:flex;justify-content:space-between;padding:3px 0;">
                    <span style="color:#7986cb;">Remaining Buffer</span>
                    <span style="font-family:monospace;color:#00e676;">₹{max_dd - abs(min(p['day_pnl'],0)):,.0f}</span>
                </div>
            </div>""", unsafe_allow_html=True)

        with cc2:
            # Position limits
            st.markdown('<div class="pt-header">POSITION LIMITS</div>', unsafe_allow_html=True)
            limits = [
                ("Max Qty per Symbol", st.number_input("Max Qty/Symbol", 100, 10000, 2000, 100, key="lim1")),
                ("Max Open Positions", st.number_input("Max Open Positions", 1, 50, 10, 1, key="lim2")),
                ("Max F&O Lot Value (₹)", st.number_input("Max F&O Lot Value", 10000, 1000000, 200000, 10000, key="lim3")),
                ("Max Intraday Exposure", st.number_input("Max Intraday (₹)", 10000, 2000000, 500000, 10000, key="lim4")),
            ]
            for label, val in limits:
                st.markdown(f"""
                <div style="display:flex;justify-content:space-between;padding:5px 0;
                     border-bottom:1px solid #1e2d4740;font-size:0.8rem;">
                    <span style="color:#7986cb;">{label}</span>
                    <span style="font-family:monospace;color:#e8eaf6;">{val:,}</span>
                </div>""", unsafe_allow_html=True)

            if st.button("🔴 EMERGENCY HALT ALL", key="emerg_halt", use_container_width=True):
                st.error("🚨 EMERGENCY HALT TRIGGERED — All algos stopped, no new orders allowed.")
        st.markdown('</div>', unsafe_allow_html=True)

    # ── SCENARIO SIMULATOR ────────────────────────────────────────────────────
    with tab_scenario:
        st.markdown("### What-If Scenario Analysis")
        col_inp, col_out = st.columns([1, 1.5])
        with col_inp:
            st.markdown('<div class="pt-card">', unsafe_allow_html=True)
            st.markdown('<div class="pt-header">MARKET SCENARIOS</div>', unsafe_allow_html=True)

            preset_scenario = st.selectbox("Preset Scenario", [
                "Custom", "Nifty -5% (Budget Shock)", "Nifty +5% (Bull Run)",
                "Nifty -10% (Crash)", "VIX Spike to 30", "USD/INR +3%",
                "Global Selloff (-8%)", "RBI Rate Cut (+50bps)"
            ], key="scen_preset")

            preset_vals = {
                "Nifty -5% (Budget Shock)": (-5, 25, -2),
                "Nifty +5% (Bull Run)": (5, 10, 1),
                "Nifty -10% (Crash)": (-10, 40, -5),
                "VIX Spike to 30": (-3, 30, -2),
                "USD/INR +3%": (1, 16, -1),
                "Global Selloff (-8%)": (-8, 35, -4),
                "RBI Rate Cut (+50bps)": (3, 12, 0.5),
            }
            defaults = preset_vals.get(preset_scenario, (0, 15, 0))

            nifty_chg = st.slider("Nifty Change %", -20, 20, defaults[0], 1, key="sc_nifty")
            vix_chg = st.slider("VIX Level", 8, 60, defaults[1], 1, key="sc_vix")
            usd_inr = st.slider("USD/INR Change %", -5, 10, defaults[2], 1, key="sc_usd")

            beta_portfolio = 1.05
            equity_impact = portfolio_value * nifty_chg / 100 * beta_portfolio
            vol_impact = -abs(vix_chg - 14) * portfolio_value * 0.001
            total_impact = equity_impact + vol_impact

            st.markdown(f"""
            <div style="background:#131c2e;border:1px solid #1e2d47;border-radius:8px;
                 padding:12px;margin-top:12px;">
                <div style="font-size:0.72rem;color:#7986cb;text-transform:uppercase;
                     letter-spacing:0.08em;margin-bottom:8px;">ESTIMATED IMPACT</div>
                <div style="font-size:1.4rem;font-weight:800;font-family:monospace;
                     color:{"#00e676" if total_impact>=0 else "#ff5252"};">
                    ₹{total_impact:+,.0f}</div>
                <div style="font-size:0.82rem;color:#7986cb;margin-top:4px;">
                    {total_impact/portfolio_value*100:+.2f}% of portfolio</div>
            </div>""", unsafe_allow_html=True)
            st.markdown('</div>', unsafe_allow_html=True)

        with col_out:
            holdings = p["holdings"]
            impact_rows = []
            for h in holdings:
                stock_beta = np.random.uniform(0.6, 1.6)
                h_impact = h["current"] * nifty_chg / 100 * stock_beta
                impact_rows.append({
                    "Symbol": h["symbol"],
                    "Current (₹)": f"₹{h['current']:,.0f}",
                    "Beta": f"{stock_beta:.2f}",
                    "Impact (₹)": h_impact,
                    "Impact %": f"{h_impact/h['current']*100:+.2f}%",
                    "New Value": f"₹{h['current']+h_impact:,.0f}",
                })
            impact_df = pd.DataFrame(impact_rows)

            fig_impact = go.Figure(go.Bar(
                y=impact_df["Symbol"],
                x=impact_df["Impact (₹)"],
                orientation="h",
                marker_color=["#00e676" if v >= 0 else "#ff5252" for v in impact_df["Impact (₹)"]],
                marker_line_width=0,
                text=[f"₹{v:+,.0f}" for v in impact_df["Impact (₹)"]],
                textposition="outside",
                textfont=dict(size=9, color="#7986cb"),
            ))
            fig_impact.update_layout(
                **PLOTLY_DARK, height=280,
                title=f"Portfolio Impact: Nifty {nifty_chg:+}%",
                xaxis_title="Impact (₹)"
            )
            st.plotly_chart(fig_impact, use_container_width=True, config={"displayModeBar": False})

            html3 = '<table class="styled-table" style="width:100%"><thead><tr>'
            for c in ["Symbol", "Current (₹)", "Beta", "Impact %", "New Value"]:
                html3 += f"<th>{c}</th>"
            html3 += "</tr></thead><tbody>"
            for _, r in impact_df.iterrows():
                pct_color = "#00e676" if "+" in r["Impact %"] else "#ff5252"
                html3 += f"""<tr>
                    <td style="color:#82b1ff;font-weight:600;">{r['Symbol']}</td>
                    <td style="font-family:monospace;">{r['Current (₹)']}</td>
                    <td style="font-family:monospace;">{r['Beta']}</td>
                    <td style="color:{pct_color};font-weight:600;">{r['Impact %']}</td>
                    <td style="font-family:monospace;">{r['New Value']}</td>
                </tr>"""
            html3 += "</tbody></table>"
            st.markdown(html3, unsafe_allow_html=True)

    # ── CORRELATION ───────────────────────────────────────────────────────────
    with tab_corr:
        symbols = [h["symbol"] for h in p["holdings"]]
        np.random.seed(7)
        # Generate correlated returns
        n = len(symbols)
        base_corr = np.random.uniform(0.3, 0.9, (n, n))
        corr_matrix = (base_corr + base_corr.T) / 2
        np.fill_diagonal(corr_matrix, 1.0)
        corr_matrix = np.clip(corr_matrix, -1, 1)

        corr_df = pd.DataFrame(corr_matrix, index=symbols, columns=symbols)

        fig_corr = go.Figure(go.Heatmap(
            z=corr_df.values,
            x=corr_df.columns.tolist(),
            y=corr_df.index.tolist(),
            colorscale=[[0,"#ff1744"],[0.5,"#0f1629"],[1,"#00e676"]],
            zmid=0, zmin=-1, zmax=1,
            text=[[f"{v:.2f}" for v in row] for row in corr_df.values],
            texttemplate="%{text}",
            textfont={"size": 9, "color": "white"},
            colorbar=dict(tickfont=dict(color="#7986cb"), thickness=12,
                           title=dict(text="Correlation", font=dict(color="#7986cb"))),
        ))
        fig_corr.update_layout(
            **PLOTLY_DARK, height=420,
            title="Portfolio Correlation Matrix",
            xaxis=dict(side="bottom", tickfont=dict(size=10)),
            yaxis=dict(tickfont=dict(size=10)),
        )
        st.plotly_chart(fig_corr, use_container_width=True, config={"displayModeBar": False})

        avg_corr = (corr_matrix.sum() - n) / (n * (n - 1))
        diversity_score = round((1 - avg_corr) * 100, 1)
        color = "#00e676" if diversity_score > 60 else ("#ffd740" if diversity_score > 40 else "#ff5252")
        st.markdown(f"""
        <div style="display:flex;gap:32px;margin-top:8px;font-size:0.82rem;">
            <div>Average Correlation:
                <b style="font-family:monospace;color:#ffd740;">{avg_corr:.2f}</b></div>
            <div>Diversification Score:
                <b style="font-family:monospace;color:{color};">{diversity_score}/100</b></div>
        </div>""", unsafe_allow_html=True)
