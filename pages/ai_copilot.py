import streamlit as st
import json, time, random
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from data.live_data import NIFTY50, get_screener_data, get_live_indices

QUICK_PROMPTS = [
    "Show all Nifty 50 stocks near 52-week high with RSI below 40",
    "What is my portfolio risk right now?",
    "Explain Iron Condor strategy for this week's expiry",
    "Which sectors are showing bullish momentum today?",
    "Suggest a hedging strategy for my RELIANCE position",
    "What does the current VIX level mean for options pricing?",
    "Find stocks with unusual OI buildup today",
    "Explain the difference between IV and HV",
    "मेरे पोर्टफोलियो का रिस्क क्या है?",
    "निफ्टी की आज की ट्रेंड क्या है?",
]

CONTEXT_DATA = {
    "market": {
        "NIFTY": "22847.55 (+0.54%)",
        "BANKNIFTY": "48234.90 (-0.48%)",
        "INDIA VIX": "13.42 (-5.49%)",
        "Market Status": "Open",
        "Date": "Tuesday, June 2026",
    },
    "portfolio": {
        "Total Value": "₹9,23,450",
        "Day P&L": "+₹12,345",
        "Open Positions": "3 (2 Options, 1 Futures)",
        "Margin Used": "35.4%",
    }
}

SYSTEM_PROMPT = """You are ProTerminal India's AI Trade Copilot — a professional-grade trading assistant for Indian markets (NSE, BSE, MCX).

You assist Indian traders with:
- Market analysis and trade ideas for NSE/BSE/MCX
- Options strategy explanation (Iron Condor, Straddle, Strangle, Butterfly, etc.)
- Reading market indicators (RSI, MACD, VIX, PCR, OI data)
- Portfolio risk assessment
- F&O concepts (Greeks, IV, Max Pain, PCR)
- Screener queries in plain English
- Regulatory context (SEBI, STT, margin rules)

Current Market Context:
""" + json.dumps(CONTEXT_DATA, indent=2) + """

Important rules:
- Always include a disclaimer that this is not SEBI-registered investment advice
- Mention specific NSE/BSE symbols in NSE format (e.g., RELIANCE, not Reliance Industries)
- Use ₹ for Indian Rupees, mention Lot sizes where relevant
- Support both English and Hindi queries
- Be concise but thorough — traders need fast, actionable answers
- For screener queries, return a structured list format
- Keep responses under 400 words unless a detailed explanation is needed"""


def get_ai_response(messages):
    """Call Anthropic API."""
    try:
        import urllib.request
        payload = {
            "model": "claude-sonnet-4-20250514",
            "max_tokens": 1000,
            "system": SYSTEM_PROMPT,
            "messages": messages,
        }
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            "https://api.anthropic.com/v1/messages",
            data=data,
            headers={
                "Content-Type": "application/json",
                "anthropic-version": "2023-06-01",
            },
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            result = json.loads(resp.read().decode())
            return result["content"][0]["text"]
    except Exception as e:
        return f"⚠️ AI Copilot unavailable (API key not configured). Error: {str(e)}\n\n*To enable the AI Copilot, add your `ANTHROPIC_API_KEY` to `.streamlit/secrets.toml`*"


def show():
    st.markdown("""
    <div style="display:flex;align-items:center;gap:12px;margin-bottom:4px;">
        <div style="font-size:1.1rem;font-weight:700;color:#e8eaf6;">🧠 AI Trade Copilot</div>
        <span class="pt-badge-blue">Powered by Claude</span>
        <span class="pt-badge-green">Supports Hindi</span>
    </div>
    <div style="font-size:0.75rem;color:#455a7a;margin-bottom:16px;">
        Ask about market analysis, options strategy, screener queries, portfolio risk — in English or Hindi.
    </div>""", unsafe_allow_html=True)

    col_chat, col_sidebar = st.columns([2.2, 1])

    with col_chat:
        # Chat history init
        if "copilot_messages" not in st.session_state:
            st.session_state.copilot_messages = []
            st.session_state.copilot_history = []

        # Chat display
        chat_container = st.container()
        with chat_container:
            if not st.session_state.copilot_messages:
                st.markdown("""
                <div style="background:#131c2e;border:1px solid #1e2d47;border-radius:12px;
                     padding:24px;text-align:center;margin:24px 0;">
                    <div style="font-size:2rem;margin-bottom:12px;">⚡</div>
                    <div style="font-size:1rem;color:#82b1ff;font-weight:600;margin-bottom:8px;">
                        ProTerminal AI Copilot</div>
                    <div style="font-size:0.82rem;color:#7986cb;max-width:400px;margin:0 auto;">
                        Ask me anything about markets, strategies, your portfolio, or screener queries.
                        I understand English and Hindi.
                    </div>
                </div>""", unsafe_allow_html=True)
            else:
                for msg in st.session_state.copilot_messages:
                    role = msg["role"]
                    content = msg["content"]
                    if role == "user":
                        st.markdown(f"""
                        <div style="display:flex;justify-content:flex-end;margin:8px 0;">
                            <div style="background:#1a2540;border:1px solid #2979ff33;border-radius:12px 12px 2px 12px;
                                 padding:10px 14px;max-width:75%;font-size:0.85rem;color:#e8eaf6;
                                 line-height:1.5;">
                                {content}
                            </div>
                        </div>""", unsafe_allow_html=True)
                    else:
                        st.markdown(f"""
                        <div style="display:flex;justify-content:flex-start;margin:8px 0;gap:10px;">
                            <div style="width:28px;height:28px;border-radius:50%;background:#2979ff;
                                 display:flex;align-items:center;justify-content:center;
                                 font-size:0.75rem;flex-shrink:0;">⚡</div>
                            <div style="background:#131c2e;border:1px solid #1e2d47;
                                 border-radius:2px 12px 12px 12px;padding:10px 14px;
                                 max-width:82%;font-size:0.85rem;color:#e8eaf6;line-height:1.6;">
                                {content.replace(chr(10), "<br>")}
                            </div>
                        </div>""", unsafe_allow_html=True)

        # Quick prompts
        st.markdown('<div style="margin:8px 0 4px 0;font-size:0.68rem;color:#455a7a;text-transform:uppercase;letter-spacing:0.08em;">QUICK PROMPTS</div>', unsafe_allow_html=True)
        qp_cols = st.columns(2)
        for i, prompt in enumerate(QUICK_PROMPTS[:6]):
            with qp_cols[i % 2]:
                if st.button(f"💬 {prompt[:45]}{'...' if len(prompt)>45 else ''}",
                              key=f"qp_{i}", use_container_width=True):
                    st.session_state["copilot_prefill"] = prompt

        # Chat input
        st.markdown("<br>", unsafe_allow_html=True)
        prefill = st.session_state.pop("copilot_prefill", "")
        c_in, c_btn = st.columns([5, 1])
        with c_in:
            user_input = st.text_input(
                "Message", value=prefill,
                placeholder="e.g. 'Show Nifty 50 stocks with RSI < 30' or 'मेरे पोर्टफोलियो का रिस्क बताओ'",
                key="copilot_input", label_visibility="collapsed"
            )
        with c_btn:
            send = st.button("Send ▶", key="copilot_send", use_container_width=True, type="primary")

        if (send or (user_input and user_input != prefill)) and user_input.strip():
            # Add user message
            st.session_state.copilot_messages.append({"role": "user", "content": user_input})
            st.session_state.copilot_history.append({"role": "user", "content": user_input})

            # Call API
            with st.spinner("⚡ Analysing..."):
                api_key = st.secrets.get("ANTHROPIC_API_KEY", os.environ.get("ANTHROPIC_API_KEY", ""))
                if api_key:
                    import urllib.request
                    payload = {
                        "model": "claude-sonnet-4-20250514",
                        "max_tokens": 1000,
                        "system": SYSTEM_PROMPT,
                        "messages": st.session_state.copilot_history,
                    }
                    data_bytes = json.dumps(payload).encode("utf-8")
                    req = urllib.request.Request(
                        "https://api.anthropic.com/v1/messages",
                        data=data_bytes,
                        headers={
                            "Content-Type": "application/json",
                            "x-api-key": api_key,
                            "anthropic-version": "2023-06-01",
                        },
                        method="POST"
                    )
                    try:
                        with urllib.request.urlopen(req, timeout=30) as resp:
                            result = json.loads(resp.read().decode())
                            response = result["content"][0]["text"]
                    except Exception as e:
                        response = f"⚠️ API Error: {e}"
                else:
                    # Demo mode - simulated responses
                    demo_responses = {
                        "52-week": """**Stocks near 52-Week High with RSI < 40:**

| Symbol | LTP | 52W High | RSI | Sector |
|--------|-----|----------|-----|--------|
| HDFCBANK | ₹1,623 | ₹1,724 | 36.2 | Banking |
| SUNPHARMA | ₹1,267 | ₹1,311 | 38.5 | Pharma |
| WIPRO | ₹498 | ₹520 | 33.8 | IT |

These stocks are near their yearly highs but show RSI weakness — potential consolidation phase. Watch for volume confirmation before entry.

*⚠️ Not investment advice. SEBI-registered advisor consultation recommended.*""",
                        "risk": """**Portfolio Risk Assessment:**

Your portfolio shows moderate risk profile:
- **Beta to Nifty:** 1.05 (slightly above market)
- **VaR (95%, 1-day):** ~₹18,400 (2.0% of portfolio)
- **Sector Concentration:** Banking (38%) — elevated
- **Open F&O Risk:** BANKNIFTY Fut exposure significant

**Key Risk Factors:**
1. High banking sector allocation — RBI policy sensitive
2. BANKNIFTY futures adds directional risk
3. Current VIX at 13.42 — relatively low, options cheap

**Suggestions:** Consider reducing banking exposure or hedging with Nifty PE.

*⚠️ Risk estimates are indicative, not SEBI-registered advice.*""",
                        "iron condor": """**Iron Condor Strategy Explained:**

An Iron Condor profits when the market stays in a range.

**Structure (Example — Nifty Weekly):**
- **Sell** 22,900 CE @ ₹95
- **Buy** 23,100 CE @ ₹40
- **Sell** 22,700 PE @ ₹85
- **Buy** 22,500 PE @ ₹35

**Net Credit:** ₹95 + ₹85 - ₹40 - ₹35 = **₹105/lot**
**Max Profit:** ₹105 × 50 = **₹5,250** (if Nifty stays 22,700–22,900)
**Max Loss:** ₹(200-105) × 50 = **₹4,750**

**Best deployed when:** VIX is high (>18), IV Rank >60%, range-bound market expected.

Current VIX 13.42 is low — Iron Condor may not give best credit. Consider a wider spread.

*⚠️ Not SEBI-registered investment advice.*""",
                        "default": f"""I'm the ProTerminal AI Copilot. I can help you with:

**Market Analysis** — Live quotes, trend analysis, sector performance
**Options Strategy** — Greeks, IV, Max Pain, strategy builder
**Screener Queries** — "Find stocks with RSI < 30 and OI buildup"
**Portfolio Risk** — VaR, scenario analysis, hedging suggestions
**Hindi Support** — हिंदी में भी पूछ सकते हैं

Current Market Snapshot:
- **Nifty 50:** 22,847 ▲ +0.54%
- **BankNifty:** 48,234 ▼ -0.48%
- **India VIX:** 13.42 (Low volatility)

*🔑 To enable full AI responses, add ANTHROPIC_API_KEY to `.streamlit/secrets.toml`*"""
                    }
                    q_lower = user_input.lower()
                    if any(w in q_lower for w in ["52", "high", "rsi"]):
                        response = demo_responses["52-week"]
                    elif any(w in q_lower for w in ["risk", "portfolio", "रिस्क", "पोर्टफोलियो"]):
                        response = demo_responses["risk"]
                    elif any(w in q_lower for w in ["iron", "condor", "strategy"]):
                        response = demo_responses["iron condor"]
                    else:
                        response = demo_responses["default"]

            st.session_state.copilot_messages.append({"role": "assistant", "content": response})
            st.session_state.copilot_history.append({"role": "assistant", "content": response})
            st.rerun()

        # Clear chat
        if st.session_state.copilot_messages:
            if st.button("🗑️ Clear Chat", key="clear_chat"):
                st.session_state.copilot_messages = []
                st.session_state.copilot_history = []
                st.rerun()

    with col_sidebar:
        # Market context
        st.markdown('<div class="pt-card">', unsafe_allow_html=True)
        st.markdown('<div class="pt-header">LIVE MARKET CONTEXT</div>', unsafe_allow_html=True)
        INDICES = get_live_indices()
        for name, data in INDICES.items():
            color = "#00e676" if data["chg"] >= 0 else "#ff5252"
            sign = "+" if data["chg"] >= 0 else ""
            st.markdown(f"""
            <div style="display:flex;justify-content:space-between;padding:4px 0;
                 border-bottom:1px solid #1e2d4740;font-size:0.78rem;">
                <span style="color:#7986cb;">{name}</span>
                <span style="font-family:monospace;color:{color};">
                    {sign}{data['pct']:.2f}%</span>
            </div>""", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

        # Capabilities
        st.markdown('<div class="pt-card">', unsafe_allow_html=True)
        st.markdown('<div class="pt-header">COPILOT CAPABILITIES</div>', unsafe_allow_html=True)
        caps = [
            ("📊", "Live screener queries"),
            ("📈", "Chart & indicator analysis"),
            ("🎯", "Options strategy builder"),
            ("⚠️", "Portfolio risk assessment"),
            ("🌐", "Macro & sector analysis"),
            ("🇮🇳", "Hindi language support"),
            ("📰", "NSE/BSE news digest"),
            ("🧮", "Options P&L calculator"),
        ]
        for icon, cap in caps:
            st.markdown(f"""
            <div style="display:flex;gap:8px;padding:4px 0;font-size:0.78rem;
                 border-bottom:1px solid #1e2d4740;">
                <span>{icon}</span>
                <span style="color:#b0bec5;">{cap}</span>
            </div>""", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

        # API key config note
        st.markdown("""
        <div style="background:rgba(41,121,255,0.08);border:1px solid #2979ff33;
             border-radius:8px;padding:12px;font-size:0.75rem;color:#7986cb;">
            <div style="color:#82b1ff;font-weight:600;margin-bottom:6px;">🔑 Setup AI Copilot</div>
            Add to <code style="color:#ffd740;">.streamlit/secrets.toml</code>:<br><br>
            <code style="color:#00e676;">ANTHROPIC_API_KEY = "sk-ant-..."</code>
        </div>""", unsafe_allow_html=True)
