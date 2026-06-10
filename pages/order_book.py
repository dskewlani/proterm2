import streamlit as st
from data.angel_api import place_order as _angel_place_order, SYMBOL_TOKENS, angel_login
import pandas as pd
import random
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from data.live_data import NIFTY50, get_quote, get_orders_history, get_market_depth

def show():
    st.markdown("""
    <div style="font-size:1.1rem;font-weight:700;color:#e8eaf6;margin-bottom:16px;">
        📝 Order Book & Order Placement</div>""", unsafe_allow_html=True)

    col_form, col_depth, col_orders = st.columns([1.3, 1, 2.2])

    # ── ORDER FORM ────────────────────────────────────────────────────────────
    with col_form:
        st.markdown('<div class="pt-card">', unsafe_allow_html=True)
        st.markdown('<div class="pt-header">PLACE ORDER · ANGEL SMARTAPI</div>', unsafe_allow_html=True)

        default_sym = st.session_state.get("order_symbol", "RELIANCE")
        default_side = st.session_state.get("order_side", "BUY")

        sym = st.selectbox("Symbol", NIFTY50[:30], index=NIFTY50.index(default_sym) if default_sym in NIFTY50 else 0, key="ob_sym")
        exchange = st.selectbox("Exchange", ["NSE","BSE","MCX"], key="ob_exch")
        segment = st.selectbox("Segment", ["EQ","F&O","CUR"], key="ob_seg")

        q = get_quote(sym)
        st.markdown(f"""
        <div style="background:#1a2540;border-radius:6px;padding:10px;margin:8px 0;font-family:monospace;">
            <span style="color:#7986cb;font-size:0.72rem;">LTP  </span>
            <span style="color:#e8eaf6;font-size:1rem;font-weight:700;">₹{q['ltp']:,.2f}</span>
            <span style="color:{"#00e676" if q["change"]>=0 else "#ff5252"};font-size:0.78rem;margin-left:10px;">
                {"+" if q["change"]>=0 else ""}{q["change_pct"]:.2f}%</span>
        </div>""", unsafe_allow_html=True)

        side_col = st.columns(2)
        with side_col[0]:
            if st.button("🟢 BUY", key="side_buy", use_container_width=True,
                          type="primary" if default_side=="BUY" else "secondary"):
                st.session_state["order_side"] = "BUY"
        with side_col[1]:
            if st.button("🔴 SELL", key="side_sell", use_container_width=True):
                st.session_state["order_side"] = "SELL"

        current_side = st.session_state.get("order_side", "BUY")
        side_color = "#00e676" if current_side == "BUY" else "#ff5252"
        st.markdown(f'<div style="text-align:center;color:{side_color};font-weight:700;font-size:0.9rem;margin:4px 0;">▶ {current_side}</div>', unsafe_allow_html=True)

        order_type = st.selectbox("Order Type", ["MARKET","LIMIT","SL","SL-M"], key="ob_type")
        product = st.selectbox("Product", ["INTRADAY (MIS)","DELIVERY (CNC)","NORMAL (NRML)"], key="ob_prod")
        qty = st.number_input("Quantity", min_value=1, value=25, step=25, key="ob_qty")

        price = q["ltp"]
        if order_type in ["LIMIT","SL"]:
            price = st.number_input("Price", value=float(q["ltp"]), step=0.05, format="%.2f", key="ob_price")
        if order_type in ["SL","SL-M"]:
            trigger = st.number_input("Trigger Price", value=float(q["ltp"] * 0.99), step=0.05, format="%.2f", key="ob_trigger")

        # Margin estimate
        margin_req = round(qty * price * (0.20 if "MIS" in product else 1.0), 2)
        st.markdown(f"""
        <div style="background:#131c2e;border:1px solid #1e2d47;border-radius:6px;padding:10px;margin:8px 0;">
            <div style="display:flex;justify-content:space-between;font-size:0.78rem;margin-bottom:4px;">
                <span style="color:#7986cb;">Order Value</span>
                <span style="font-family:monospace;color:#e8eaf6;">₹{qty*price:,.2f}</span>
            </div>
            <div style="display:flex;justify-content:space-between;font-size:0.78rem;margin-bottom:4px;">
                <span style="color:#7986cb;">Margin Required</span>
                <span style="font-family:monospace;color:#ffd740;">₹{margin_req:,.2f}</span>
            </div>
            <div style="display:flex;justify-content:space-between;font-size:0.78rem;">
                <span style="color:#7986cb;">Available Margin</span>
                <span style="font-family:monospace;color:#00e676;">₹2,45,678.50</span>
            </div>
        </div>""", unsafe_allow_html=True)

        if st.button(f"{'🟢 BUY' if current_side=='BUY' else '🔴 SELL'} {qty} {sym}",
                      use_container_width=True, type="primary", key="place_order"):
            import time
            with st.spinner("Placing order via Angel SmartAPI..."):
                token = SYMBOL_TOKENS.get(sym, "")
                if not token:
                    st.error(f"❌ Symbol token not found for {sym}. Add it to SYMBOL_TOKENS in angel_api.py.")
                elif not st.session_state.get("angel_token"):
                    if not angel_login():
                        st.error("❌ Angel One login failed. Check credentials in Streamlit Secrets.")
                    else:
                        result = _angel_place_order(
                            symbol=sym, token=token, side=current_side,
                            qty=qty, order_type=order_type,
                            price=price if order_type != "MARKET" else 0.0,
                            trigger_price=trigger if order_type in ["SL","SL-M"] else 0.0,
                            product=product,
                        )
                        if result and result.get("status"):
                            order_id = result.get("data", {}).get("orderid", "N/A")
                            st.success(f"✅ Order Placed! ID: {order_id}")
                            st.balloons()
                        else:
                            msg = result.get("message","Unknown error") if result else "No response"
                            st.error(f"❌ Order failed: {msg}")
                else:
                    result = _angel_place_order(
                        symbol=sym, token=token, side=current_side,
                        qty=qty, order_type=order_type,
                        price=price if order_type != "MARKET" else 0.0,
                        trigger_price=trigger if order_type in ["SL","SL-M"] else 0.0,
                        product=product,
                    )
                    if result and result.get("status"):
                        order_id = result.get("data", {}).get("orderid", "N/A")
                        st.success(f"✅ Order Placed! ID: {order_id}")
                        st.balloons()
                    else:
                        msg = result.get("message","Unknown error") if result else "No response"
                        st.error(f"❌ Order failed: {msg}")

        st.markdown('</div>', unsafe_allow_html=True)

    # ── MARKET DEPTH ─────────────────────────────────────────────────────────
    with col_depth:
        st.markdown('<div class="pt-card">', unsafe_allow_html=True)
        st.markdown('<div class="pt-header">MARKET DEPTH · L2</div>', unsafe_allow_html=True)

        depth = get_market_depth(sym)
        st.markdown(f"""
        <div style="text-align:center;padding:8px 0;border-bottom:1px solid #1e2d47;margin-bottom:8px;">
            <span style="font-family:monospace;font-size:1.2rem;font-weight:700;color:#e8eaf6;">
                ₹{depth['ltp']:,.2f}</span>
        </div>""", unsafe_allow_html=True)

        depth_html = """
        <table style="width:100%;font-size:0.78rem;font-family:monospace;border-collapse:collapse;">
        <thead><tr>
            <th style="color:#7986cb;text-align:right;padding:4px;">Orders</th>
            <th style="color:#7986cb;text-align:right;padding:4px;">Qty</th>
            <th style="color:#7986cb;text-align:center;padding:4px;background:#0f1629;">BID</th>
            <th style="color:#7986cb;text-align:center;padding:4px;background:#0f1629;">ASK</th>
            <th style="color:#7986cb;text-align:left;padding:4px;">Qty</th>
            <th style="color:#7986cb;text-align:left;padding:4px;">Orders</th>
        </tr></thead><tbody>"""

        for b, a in zip(depth["bids"], depth["asks"]):
            depth_html += f"""<tr>
                <td style="text-align:right;color:#455a7a;padding:4px 2px;">{b['orders']}</td>
                <td style="text-align:right;color:#00e676;padding:4px 2px;">{b['qty']:,}</td>
                <td style="text-align:center;padding:4px;background:rgba(0,230,118,0.1);color:#00c853;font-weight:600;">
                    {b['price']:.2f}</td>
                <td style="text-align:center;padding:4px;background:rgba(255,82,82,0.1);color:#ff5252;font-weight:600;">
                    {a['price']:.2f}</td>
                <td style="color:#ff5252;padding:4px 2px;">{a['qty']:,}</td>
                <td style="color:#455a7a;padding:4px 2px;">{a['orders']}</td>
            </tr>"""
        depth_html += "</tbody></table>"
        st.markdown(depth_html, unsafe_allow_html=True)

        total_bid = sum(b["qty"] for b in depth["bids"])
        total_ask = sum(a["qty"] for a in depth["asks"])
        ratio = total_bid / (total_bid + total_ask)
        st.markdown(f"""
        <div style="margin:10px 0;padding:8px 0;border-top:1px solid #1e2d47;">
            <div style="display:flex;justify-content:space-between;font-size:0.72rem;margin-bottom:4px;">
                <span style="color:#00e676;">BUY {total_bid:,}</span>
                <span style="color:#ff5252;">SELL {total_ask:,}</span>
            </div>
            <div style="height:8px;border-radius:4px;background:#ff5252;overflow:hidden;">
                <div style="width:{ratio*100:.0f}%;height:100%;background:#00e676;border-radius:4px;"></div>
            </div>
        </div>""", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # ── ORDER HISTORY ─────────────────────────────────────────────────────────
    with col_orders:
        orders_df = get_orders_history()
        tab_today, tab_pending, tab_trades = st.tabs(
            [f"📋 Today's Orders ({len(orders_df)})", "⏳ Pending", "✅ Trades"])

        def style_orders(df):
            html = '<table class="styled-table" style="width:100%"><thead><tr>'
            for c in df.columns:
                html += f"<th>{c}</th>"
            html += "</tr></thead><tbody>"
            for _, r in df.iterrows():
                side_color = "#00e676" if r["Side"] == "BUY" else "#ff5252"
                status_styles = {
                    "COMPLETE": ("pt-badge-green", "✓ COMPLETE"),
                    "OPEN": ("pt-badge-blue", "⏳ OPEN"),
                    "REJECTED": ("pt-badge-red", "✗ REJECTED"),
                    "CANCELLED": ("", "⊘ CANCELLED"),
                }
                badge_class, status_label = status_styles.get(r["Status"], ("", r["Status"]))
                html += "<tr>"
                for col in df.columns:
                    v = r[col]
                    if col == "Side":
                        html += f'<td style="color:{side_color};font-weight:600;">{v}</td>'
                    elif col == "Status":
                        html += f'<td><span class="{badge_class}">{status_label}</span></td>'
                    elif col == "Symbol":
                        html += f'<td style="color:#82b1ff;font-weight:600;">{v}</td>'
                    else:
                        html += f"<td>{v}</td>"
                html += "</tr>"
            html += "</tbody></table>"
            return html

        with tab_today:
            st.markdown(style_orders(orders_df), unsafe_allow_html=True)

        with tab_pending:
            pending = orders_df[orders_df["Status"] == "OPEN"]
            if len(pending) > 0:
                st.markdown(style_orders(pending), unsafe_allow_html=True)
                if st.button("❌ Cancel All Pending", key="cancel_all"):
                    st.warning("All pending orders cancelled.")
            else:
                st.info("No pending orders.")

        with tab_trades:
            completed = orders_df[orders_df["Status"] == "COMPLETE"]
            st.markdown(style_orders(completed), unsafe_allow_html=True)
            if len(completed) > 0:
                total_buy = completed[completed["Side"]=="BUY"]["Qty"].sum()
                total_sell = completed[completed["Side"]=="SELL"]["Qty"].sum()
                st.markdown(f"""
                <div style="display:flex;gap:24px;margin-top:12px;font-size:0.8rem;">
                    <span>Total Buy Trades: <b style="color:#00e676">{len(completed[completed['Side']=='BUY'])}</b></span>
                    <span>Total Sell Trades: <b style="color:#ff5252">{len(completed[completed['Side']=='SELL'])}</b></span>
                    <span>Total Qty: <b style="color:#82b1ff">{total_buy + total_sell}</b></span>
                </div>""", unsafe_allow_html=True)
