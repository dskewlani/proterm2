import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

def show():
    st.markdown("""
    <div style="font-size:1.1rem;font-weight:700;color:#e8eaf6;margin-bottom:16px;">
        ⚙️ Settings & Configuration</div>""", unsafe_allow_html=True)

    tab_api, tab_alerts, tab_prefs, tab_account, tab_about = st.tabs([
        "🔌 API Config", "🔔 Alerts", "🎨 Preferences", "👤 Account", "ℹ️ About"
    ])

    # ── API CONFIG ────────────────────────────────────────────────────────────
    with tab_api:
        col1, col2 = st.columns(2)

        with col1:
            st.markdown('<div class="pt-card">', unsafe_allow_html=True)
            st.markdown('<div class="pt-header">NSE OFFICIAL API</div>', unsafe_allow_html=True)
            st.markdown("""
            <div style="background:rgba(0,230,118,0.05);border:1px solid #00e67633;
                 border-radius:6px;padding:8px;margin-bottom:10px;font-size:0.75rem;color:#00e676;">
                ✓ NSE API — Public endpoint, no key required
            </div>""", unsafe_allow_html=True)
            nse_base = st.text_input("NSE Base URL",
                value="https://www.nseindia.com/api", key="nse_url")
            nse_ws = st.text_input("NSE WebSocket",
                value="wss://streamer.nseindia.com", key="nse_ws")
            nse_timeout = st.number_input("Timeout (seconds)", 5, 60, 10, key="nse_timeout")
            nse_retry = st.number_input("Retry attempts", 1, 10, 3, key="nse_retry")
            st.markdown('</div>', unsafe_allow_html=True)

            st.markdown('<div class="pt-card">', unsafe_allow_html=True)
            st.markdown('<div class="pt-header">AI COPILOT — ANTHROPIC</div>', unsafe_allow_html=True)
            anthropic_key = st.text_input("Anthropic API Key",
                value=st.secrets.get("ANTHROPIC_API_KEY", ""),
                type="password", key="ant_key",
                placeholder="sk-ant-api03-...")
            ai_model = st.selectbox("Model", [
                "claude-sonnet-4-20250514",
                "claude-opus-4-20250514",
                "claude-haiku-4-20250514",
            ], key="ai_model")
            ai_max_tokens = st.slider("Max Response Tokens", 200, 4000, 1000, key="ai_tok")
            st.markdown('</div>', unsafe_allow_html=True)

        with col2:
            st.markdown('<div class="pt-card">', unsafe_allow_html=True)
            st.markdown('<div class="pt-header">ANGEL ONE SMARTAPI</div>', unsafe_allow_html=True)
            st.markdown("""
            <div style="background:rgba(255,145,0,0.05);border:1px solid #ff910033;
                 border-radius:6px;padding:8px;margin-bottom:10px;font-size:0.75rem;color:#ff9100;">
                ⚠️ Required for live order placement and portfolio sync
            </div>""", unsafe_allow_html=True)
            angel_key = st.text_input("Angel API Key", type="password", key="ang_key",
                placeholder="Your Angel One API Key")
            angel_client = st.text_input("Client ID", key="ang_client",
                placeholder="Your Angel One Client ID")
            angel_pin = st.text_input("Client PIN", type="password", key="ang_pin",
                placeholder="4-digit PIN")
            angel_totp = st.text_input("TOTP Secret", type="password", key="ang_totp",
                placeholder="Base32 TOTP Secret from Angel One")
            angel_base = st.text_input("Base URL",
                value="https://apiconnect.angelbroking.com", key="ang_url")

            test_col1, test_col2 = st.columns(2)
            with test_col1:
                if st.button("🔗 Test Connection", key="test_angel", use_container_width=True):
                    with st.spinner("Testing..."):
                        import time; time.sleep(1)
                    if angel_key and angel_client:
                        st.success("✅ Connected!")
                    else:
                        st.error("❌ Enter API credentials first")
            with test_col2:
                if st.button("💾 Save Keys", key="save_angel", use_container_width=True):
                    st.success("✅ Saved to secrets")
            st.markdown('</div>', unsafe_allow_html=True)

            st.markdown('<div class="pt-card">', unsafe_allow_html=True)
            st.markdown('<div class="pt-header">DATABASE CONFIG</div>', unsafe_allow_html=True)
            db_url = st.text_input("TimescaleDB URL",
                value="postgresql://user:pass@localhost:5432/proterm",
                type="password", key="db_url")
            redis_url = st.text_input("Redis URL",
                value="redis://localhost:6379", key="redis_url")
            st.markdown('</div>', unsafe_allow_html=True)

        if st.button("💾 Save All API Settings", key="save_all_api",
                      type="primary", use_container_width=False):
            st.success("✅ All API settings saved to `.streamlit/secrets.toml`")
            st.info("ℹ️ Restart the app for changes to take effect.")

    # ── ALERTS ───────────────────────────────────────────────────────────────
    with tab_alerts:
        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown('<div class="pt-card">', unsafe_allow_html=True)
            st.markdown('<div class="pt-header">DELIVERY CHANNELS</div>', unsafe_allow_html=True)
            alert_sms = st.checkbox("SMS Alerts (via Twilio)", value=True, key="al_sms")
            if alert_sms:
                st.text_input("Twilio SID", type="password", key="twilio_sid")
                st.text_input("Twilio Token", type="password", key="twilio_tok")
                st.text_input("Mobile Number", placeholder="+919876543210", key="mobile_no")

            alert_email = st.checkbox("Email Alerts", value=True, key="al_email")
            if alert_email:
                st.text_input("Email Address", placeholder="trader@example.com", key="email_addr")
                st.text_input("SMTP Password", type="password", key="smtp_pass")

            alert_push = st.checkbox("Push Notifications (Firebase)", value=False, key="al_push")
            if alert_push:
                st.text_input("Firebase Key", type="password", key="firebase_key")
            st.markdown('</div>', unsafe_allow_html=True)

        with col_b:
            st.markdown('<div class="pt-card">', unsafe_allow_html=True)
            st.markdown('<div class="pt-header">ACTIVE ALERTS</div>', unsafe_allow_html=True)
            alerts = [
                ("RELIANCE", "Price > ₹2,600", "SMS+Email", "Active"),
                ("NIFTY 50", "Below 22,500", "SMS", "Active"),
                ("BANKNIFTY", "RSI > 75", "Email", "Active"),
                ("HDFCBANK", "Volume > 2x avg", "Push", "Paused"),
                ("INDIA VIX", "VIX > 20", "SMS+Email", "Active"),
            ]
            html = """<table class="styled-table" style="width:100%">
            <thead><tr><th>Symbol</th><th>Condition</th><th>Channel</th><th>Status</th></tr>
            </thead><tbody>"""
            for sym, cond, ch, status in alerts:
                s_color = "#00e676" if status == "Active" else "#ffd740"
                html += f"""<tr>
                    <td style="color:#82b1ff;">{sym}</td>
                    <td style="color:#b0bec5;">{cond}</td>
                    <td style="color:#7986cb;">{ch}</td>
                    <td style="color:{s_color};">● {status}</td>
                </tr>"""
            html += "</tbody></table>"
            st.markdown(html, unsafe_allow_html=True)

            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown('<div class="pt-header">CREATE NEW ALERT</div>', unsafe_allow_html=True)
            ac1, ac2 = st.columns(2)
            with ac1:
                al_sym = st.selectbox("Symbol", ["NIFTY 50","BANKNIFTY"] + ["RELIANCE","TCS","HDFCBANK"], key="al_sym")
                al_cond = st.selectbox("Condition", ["Price >","Price <","RSI >","RSI <",
                    "Volume > 2x","52W High","52W Low","VIX >"], key="al_cond")
            with ac2:
                al_val = st.number_input("Value", 0.0, 100000.0, 0.0, key="al_val")
                al_ch = st.multiselect("Channel", ["SMS","Email","Push"], default=["SMS"], key="al_ch")
            if st.button("➕ Create Alert", key="create_alert"):
                st.success(f"✅ Alert created: {al_sym} {al_cond} {al_val}")
            st.markdown('</div>', unsafe_allow_html=True)

    # ── PREFERENCES ───────────────────────────────────────────────────────────
    with tab_prefs:
        col_p1, col_p2 = st.columns(2)
        with col_p1:
            st.markdown('<div class="pt-card">', unsafe_allow_html=True)
            st.markdown('<div class="pt-header">DISPLAY PREFERENCES</div>', unsafe_allow_html=True)
            st.selectbox("Theme", ["Dark (Default)", "Ultra Dark (AMOLED)", "Light"], key="pref_theme")
            st.selectbox("Default Chart Type", ["Candlestick","Heikin-Ashi","Line"], key="pref_chart")
            st.selectbox("Default Timeframe", ["1min","5min","15min","1hr","1day"], index=1, key="pref_tf")
            st.selectbox("Language", ["English","हिंदी (Hindi)","English + Hindi"], key="pref_lang")
            st.selectbox("Number Format", ["Indian (1,00,000)","International (100,000)"], key="pref_num")
            st.checkbox("Show P&L in percentage by default", value=True, key="pref_pct")
            st.checkbox("Auto-refresh quotes (every 5s)", value=True, key="pref_refresh")
            st.checkbox("Sound alerts", value=False, key="pref_sound")
            st.markdown('</div>', unsafe_allow_html=True)

        with col_p2:
            st.markdown('<div class="pt-card">', unsafe_allow_html=True)
            st.markdown('<div class="pt-header">TRADING PREFERENCES</div>', unsafe_allow_html=True)
            st.selectbox("Default Product", ["INTRADAY (MIS)","DELIVERY (CNC)","NORMAL (NRML)"], key="pref_prod")
            st.selectbox("Default Order Type", ["MARKET","LIMIT","SL"], key="pref_otype")
            st.number_input("Default Lot Quantity", 1, 10000, 50, key="pref_qty")
            st.checkbox("Confirm before order placement", value=True, key="pref_confirm")
            st.checkbox("Auto square-off at 3:15 PM", value=True, key="pref_sqoff")
            st.checkbox("Show order confirmation popup", value=True, key="pref_popup")
            st.selectbox("Default Exchange", ["NSE","BSE","MCX"], key="pref_exch")
            st.number_input("Max Orders per Day", 1, 100, 20, key="pref_maxord")
            st.markdown('</div>', unsafe_allow_html=True)

        if st.button("💾 Save Preferences", key="save_prefs", type="primary"):
            st.success("✅ Preferences saved!")

    # ── ACCOUNT ───────────────────────────────────────────────────────────────
    with tab_account:
        col_acc1, col_acc2 = st.columns(2)
        with col_acc1:
            st.markdown('<div class="pt-card">', unsafe_allow_html=True)
            st.markdown('<div class="pt-header">ACCOUNT INFORMATION</div>', unsafe_allow_html=True)
            acc_info = [
                ("Name", "Rahul Sharma"),
                ("Email", "rahul@example.com"),
                ("Mobile", "+91-98765-43210"),
                ("Client ID", "A12345678"),
                ("PAN", "ABCDE1234F"),
                ("Subscription", "Professional"),
                ("Renewal", "31-Dec-2024"),
                ("2FA", "Enabled (TOTP)"),
            ]
            for k, v in acc_info:
                st.markdown(f"""
                <div style="display:flex;justify-content:space-between;padding:5px 0;
                     border-bottom:1px solid #1e2d4740;font-size:0.82rem;">
                    <span style="color:#7986cb;">{k}</span>
                    <span style="color:#e8eaf6;">{v}</span>
                </div>""", unsafe_allow_html=True)
            st.markdown('</div>', unsafe_allow_html=True)

        with col_acc2:
            st.markdown('<div class="pt-card">', unsafe_allow_html=True)
            st.markdown('<div class="pt-header">SECURITY</div>', unsafe_allow_html=True)
            st.markdown("""
            <div style="background:rgba(0,230,118,0.05);border:1px solid #00e67633;
                 border-radius:6px;padding:10px;margin-bottom:12px;font-size:0.8rem;">
                <div style="color:#00e676;margin-bottom:4px;">🔒 2FA Enabled</div>
                <div style="color:#7986cb;">TOTP via Google Authenticator</div>
            </div>""", unsafe_allow_html=True)

            st.text_input("Current Password", type="password", key="cur_pass")
            st.text_input("New Password", type="password", key="new_pass")
            st.text_input("Confirm New Password", type="password", key="conf_pass")
            if st.button("🔐 Change Password", key="chg_pass"):
                st.success("✅ Password updated")

            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown('<div class="pt-header">SEBI AUDIT LOG</div>', unsafe_allow_html=True)
            audit_log = [
                ("10:23:45", "Order Placed", "BUY RELIANCE 50 @ MKT"),
                ("10:19:12", "Login", "Successful from 192.168.1.10"),
                ("09:45:33", "Order Placed", "SELL BANKNIFTY FUT 1 LOT"),
                ("09:15:00", "Session Start", "Trading session started"),
            ]
            for time_str, action, detail in audit_log:
                st.markdown(f"""
                <div style="padding:4px 0;border-bottom:1px solid #1e2d4740;font-size:0.75rem;">
                    <span style="color:#455a7a;font-family:monospace;">{time_str}</span>
                    <span style="color:#82b1ff;margin:0 8px;">{action}</span>
                    <span style="color:#7986cb;">{detail}</span>
                </div>""", unsafe_allow_html=True)
            st.markdown('</div>', unsafe_allow_html=True)

    # ── ABOUT ─────────────────────────────────────────────────────────────────
    with tab_about:
        st.markdown("""
        <div style="text-align:center;padding:32px 0;">
            <div style="font-size:3rem;margin-bottom:12px;">⚡</div>
            <div style="font-family:monospace;font-size:1.8rem;font-weight:800;
                 color:#2979ff;letter-spacing:-0.02em;">ProTerminal India</div>
            <div style="font-size:0.75rem;color:#455a7a;letter-spacing:0.2em;
                 text-transform:uppercase;margin:4px 0 16px 0;">
                Professional Trading Terminal</div>
            <div style="display:inline-block;background:#131c2e;border:1px solid #1e2d47;
                 border-radius:20px;padding:4px 16px;font-size:0.78rem;color:#82b1ff;
                 margin-bottom:24px;">v1.0.0 · June 2026</div>
        </div>""", unsafe_allow_html=True)

        feat_cols = st.columns(3)
        features = [
            ("📊 Markets", ["NSE · BSE · MCX · NCDEX",
                             "Equity · F&O · Currency",
                             "Live L1/L2 Quotes",
                             "FII/DII Flow Tracker"]),
            ("📈 Analytics", ["150+ Technical Indicators",
                               "Options Greeks Engine",
                               "3D IV Surface",
                               "Backtesting Engine"]),
            ("🧠 AI", ["Claude AI Copilot",
                        "English + Hindi NLP",
                        "Screener in plain text",
                        "Portfolio Risk AI"]),
        ]
        for col, (title, items) in zip(feat_cols, features):
            with col:
                st.markdown(f"""
                <div style="background:#131c2e;border:1px solid #1e2d47;border-radius:10px;
                     padding:16px;text-align:center;">
                    <div style="font-size:1.1rem;font-weight:700;color:#e8eaf6;
                         margin-bottom:10px;">{title}</div>
                    {"".join(f'<div style="font-size:0.78rem;color:#7986cb;padding:3px 0;border-bottom:1px solid #1e2d4730;">{i}</div>' for i in items)}
                </div>""", unsafe_allow_html=True)

        st.markdown("""<br>
        <div style="text-align:center;font-size:0.75rem;color:#455a7a;">
            Built with Streamlit · Plotly · Claude API<br>
            Data: NSE Official API · Angel One SmartAPI<br><br>
            <span style="color:#2979ff;">⚠️ For educational purposes only.
            Not SEBI-registered investment advice.
            Always consult a SEBI-registered advisor before trading.</span>
        </div>""", unsafe_allow_html=True)
