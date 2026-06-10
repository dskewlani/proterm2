import streamlit as st
import pandas as pd
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from data.live_data import NIFTY50, get_quote, get_market_depth
import random

DEFAULT_LISTS = {
    "Nifty 50": NIFTY50[:15],
    "F&O Stocks": ["RELIANCE","TCS","HDFCBANK","INFY","ICICIBANK","BAJFINANCE","AXISBANK","KOTAKBANK","LT","MARUTI"],
    "IT Sector": ["TCS","INFY","WIPRO","HCLTECH","TECHM"],
    "Banking": ["HDFCBANK","ICICIBANK","SBIN","KOTAKBANK","AXISBANK","INDUSINDBK"],
    "My Watchlist": ["RELIANCE","TCS","HDFCBANK","SUNPHARMA","TITAN"],
}

def show():
    st.markdown("""
    <div style="display:flex;align-items:center;gap:12px;margin-bottom:16px;">
        <div style="font-size:1.1rem;font-weight:700;color:#e8eaf6;">👁️ Watchlist</div>
        <span class="pt-badge-blue">LIVE</span>
    </div>""", unsafe_allow_html=True)

    col_list, col_detail = st.columns([2, 1.2])

    with col_list:
        # Watchlist selector
        wl_tabs = st.tabs(list(DEFAULT_LISTS.keys()))

        for tab, (wl_name, symbols) in zip(wl_tabs, DEFAULT_LISTS.items()):
            with tab:
                # Add symbol row
                c1, c2 = st.columns([4, 1])
                with c1:
                    new_sym = st.text_input("Add symbol", placeholder="e.g. SBIN", key=f"add_{wl_name}", label_visibility="collapsed")
                with c2:
                    if st.button("＋ Add", key=f"addbtn_{wl_name}", use_container_width=True):
                        if new_sym.upper() in NIFTY50:
                            st.success(f"Added {new_sym.upper()}")
                        else:
                            st.warning("Symbol not found")

                # Build table
                rows = []
                for sym in symbols:
                    q = get_quote(sym)
                    rows.append(q)

                html = """
                <table class="styled-table" style="width:100%">
                <thead><tr>
                    <th>Symbol</th><th>LTP</th><th>Chg</th><th>Chg%</th>
                    <th>Volume</th><th>High</th><th>Low</th><th>VWAP</th>
                </tr></thead><tbody>"""

                for q in rows:
                    color = "#00e676" if q["change"] >= 0 else "#ff5252"
                    sign = "+" if q["change"] >= 0 else ""
                    badge = "pt-badge-green" if q["change"] >= 0 else "pt-badge-red"
                    html += f"""<tr>
                        <td style="font-weight:600;color:#82b1ff;">{q['symbol']}</td>
                        <td style="font-family:monospace;">₹{q['ltp']:,.2f}</td>
                        <td style="color:{color};font-family:monospace;">{sign}{q['change']:.2f}</td>
                        <td><span class="{badge}">{sign}{q['change_pct']:.2f}%</span></td>
                        <td style="color:#7986cb;">{q['volume']/1e5:.1f}L</td>
                        <td style="font-family:monospace;">₹{q['high']:,.2f}</td>
                        <td style="font-family:monospace;">₹{q['low']:,.2f}</td>
                        <td style="color:#7986cb;font-family:monospace;">₹{q['vwap']:,.2f}</td>
                    </tr>"""
                html += "</tbody></table>"
                st.markdown(html, unsafe_allow_html=True)

                st.markdown("<br>", unsafe_allow_html=True)
                # Refresh
                if st.button("🔄 Refresh Quotes", key=f"ref_{wl_name}"):
                    st.rerun()

    with col_detail:
        # Quote detail panel
        st.markdown('<div class="pt-card">', unsafe_allow_html=True)
        st.markdown('<div class="pt-header">QUOTE DETAIL</div>', unsafe_allow_html=True)

        sel_sym = st.selectbox("Select Symbol", NIFTY50[:20], key="wl_sel")
        q = get_quote(sel_sym)

        color = "#00e676" if q["change"] >= 0 else "#ff5252"
        sign = "+" if q["change"] >= 0 else ""
        st.markdown(f"""
        <div style="margin: 12px 0 8px 0;">
            <div style="font-size:1.5rem;font-weight:800;font-family:monospace;color:#e8eaf6;">
                ₹{q['ltp']:,.2f}</div>
            <div style="font-size:0.9rem;color:{color};font-family:monospace;">
                {sign}{q['change']:.2f} ({sign}{q['change_pct']:.2f}%)</div>
        </div>""", unsafe_allow_html=True)

        details = [
            ("Open", f"₹{q['open']:,.2f}"),
            ("High", f"₹{q['high']:,.2f}"),
            ("Low", f"₹{q['low']:,.2f}"),
            ("Prev Close", f"₹{q['prev_close']:,.2f}"),
            ("VWAP", f"₹{q['vwap']:,.2f}"),
            ("Volume", f"{q['volume']/1e5:.2f}L"),
            ("52W High", f"₹{q['52w_high']:,.2f}"),
            ("52W Low", f"₹{q['52w_low']:,.2f}"),
            ("Market Cap", f"₹{q['market_cap']:.0f}Cr"),
            ("Sector", q["sector"]),
        ]
        for k, v in details:
            st.markdown(f"""
            <div style="display:flex;justify-content:space-between;padding:5px 0;
                 border-bottom:1px solid #1e2d4740;font-size:0.8rem;">
                <span style="color:#7986cb;">{k}</span>
                <span style="font-family:monospace;color:#e8eaf6;">{v}</span>
            </div>""", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

        # Market depth
        st.markdown('<div class="pt-card">', unsafe_allow_html=True)
        st.markdown('<div class="pt-header">MARKET DEPTH (L2)</div>', unsafe_allow_html=True)
        depth = get_market_depth(sel_sym)

        depth_html = """
        <table style="width:100%;font-size:0.78rem;font-family:monospace;border-collapse:collapse;">
        <thead><tr>
            <th style="color:#7986cb;text-align:right;padding:4px 6px;">Bid Qty</th>
            <th style="color:#7986cb;text-align:center;padding:4px 6px;">Bid</th>
            <th style="color:#7986cb;text-align:center;padding:4px 6px;">Ask</th>
            <th style="color:#7986cb;text-align:left;padding:4px 6px;">Ask Qty</th>
        </tr></thead><tbody>"""

        max_qty = max([b["qty"] for b in depth["bids"]] + [a["qty"] for a in depth["asks"]])
        for b, a in zip(depth["bids"], depth["asks"]):
            bid_w = int(b["qty"] / max_qty * 60)
            ask_w = int(a["qty"] / max_qty * 60)
            depth_html += f"""<tr>
                <td style="text-align:right;color:#00e676;padding:3px 6px;">{b['qty']:,}</td>
                <td style="text-align:center;padding:3px 6px;">
                    <div style="background:linear-gradient(to left, rgba(0,230,118,0.3) {bid_w}%, transparent {bid_w}%);
                         color:#00c853;padding:2px 4px;border-radius:2px;">{b['price']:.2f}</div>
                </td>
                <td style="text-align:center;padding:3px 6px;">
                    <div style="background:linear-gradient(to right, rgba(255,82,82,0.3) {ask_w}%, transparent {ask_w}%);
                         color:#ff5252;padding:2px 4px;border-radius:2px;">{a['price']:.2f}</div>
                </td>
                <td style="color:#ff5252;padding:3px 6px;">{a['qty']:,}</td>
            </tr>"""
        depth_html += "</tbody></table>"
        st.markdown(depth_html, unsafe_allow_html=True)

        total_bid = sum(b["qty"] for b in depth["bids"])
        total_ask = sum(a["qty"] for a in depth["asks"])
        ratio = total_bid / (total_bid + total_ask)
        st.markdown(f"""
        <div style="margin-top:10px;">
            <div style="display:flex;justify-content:space-between;font-size:0.72rem;
                 color:#7986cb;margin-bottom:4px;">
                <span>BUY {ratio*100:.0f}%</span>
                <span>SELL {(1-ratio)*100:.0f}%</span>
            </div>
            <div style="height:6px;border-radius:3px;background:#ff5252;overflow:hidden;">
                <div style="width:{ratio*100:.0f}%;height:100%;background:#00e676;
                     border-radius:3px;"></div>
            </div>
        </div>""", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

        # Quick order buttons
        st.markdown('<div style="display:flex;gap:8px;margin-top:8px;">', unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        with c1:
            if st.button(f"🟢 BUY {sel_sym}", use_container_width=True, key="wl_buy"):
                st.session_state["order_symbol"] = sel_sym
                st.session_state["order_side"] = "BUY"
                st.session_state["page"] = "Order Book"
                st.rerun()
        with c2:
            if st.button(f"🔴 SELL {sel_sym}", use_container_width=True, key="wl_sell"):
                st.session_state["order_symbol"] = sel_sym
                st.session_state["order_side"] = "SELL"
                st.session_state["page"] = "Order Book"
                st.rerun()
