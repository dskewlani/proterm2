import streamlit as st

st.set_page_config(
    page_title="ProTerminal India",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Apply global dark theme CSS
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600&family=Inter:wght@300;400;500;600;700&display=swap');

:root {
    --bg-primary: #0a0e1a;
    --bg-secondary: #0f1629;
    --bg-card: #131c2e;
    --bg-hover: #1a2540;
    --border: #1e2d47;
    --accent-blue: #2979ff;
    --accent-green: #00e676;
    --accent-red: #ff1744;
    --accent-orange: #ff9100;
    --accent-yellow: #ffd740;
    --text-primary: #e8eaf6;
    --text-secondary: #7986cb;
    --text-muted: #455a7a;
    --mono: 'JetBrains Mono', monospace;
    --sans: 'Inter', sans-serif;
}

html, body, [class*="css"] {
    font-family: var(--sans);
    background-color: var(--bg-primary) !important;
    color: var(--text-primary) !important;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background-color: var(--bg-secondary) !important;
    border-right: 1px solid var(--border) !important;
}
section[data-testid="stSidebar"] .stRadio label {
    color: var(--text-primary) !important;
    font-size: 0.85rem;
}

/* Main content */
.main .block-container {
    padding: 1rem 1.5rem !important;
    max-width: 100% !important;
    background-color: var(--bg-primary) !important;
}

/* Metric cards */
div[data-testid="metric-container"] {
    background-color: var(--bg-card) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    padding: 12px !important;
}
div[data-testid="metric-container"] label {
    color: var(--text-secondary) !important;
    font-size: 0.72rem !important;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}
div[data-testid="metric-container"] div[data-testid="stMetricValue"] {
    color: var(--text-primary) !important;
    font-family: var(--mono) !important;
    font-size: 1.1rem !important;
}

/* DataFrames */
.stDataFrame {
    background-color: var(--bg-card) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
}

/* Buttons */
.stButton button {
    background-color: var(--accent-blue) !important;
    color: white !important;
    border: none !important;
    border-radius: 6px !important;
    font-weight: 600 !important;
    font-size: 0.8rem !important;
    padding: 0.4rem 1rem !important;
    transition: all 0.15s ease;
}
.stButton button:hover {
    opacity: 0.85 !important;
    transform: translateY(-1px);
}
.buy-btn button { background-color: #00c853 !important; }
.sell-btn button { background-color: #d50000 !important; }

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
    background-color: var(--bg-secondary) !important;
    border-bottom: 1px solid var(--border) !important;
    gap: 0px;
}
.stTabs [data-baseweb="tab"] {
    color: var(--text-secondary) !important;
    font-size: 0.8rem !important;
    font-weight: 500;
    padding: 8px 16px !important;
    border-radius: 0 !important;
}
.stTabs [aria-selected="true"] {
    color: var(--accent-blue) !important;
    border-bottom: 2px solid var(--accent-blue) !important;
    background-color: transparent !important;
}

/* Selectbox */
.stSelectbox div[data-baseweb="select"] > div {
    background-color: var(--bg-card) !important;
    border-color: var(--border) !important;
    color: var(--text-primary) !important;
    font-size: 0.85rem !important;
}

/* Input */
.stTextInput input, .stNumberInput input {
    background-color: var(--bg-card) !important;
    border-color: var(--border) !important;
    color: var(--text-primary) !important;
    font-family: var(--mono) !important;
    font-size: 0.85rem !important;
}

/* Custom cards */
.pt-card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 16px;
    margin-bottom: 12px;
}
.pt-header {
    font-size: 0.65rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: var(--text-muted);
    margin-bottom: 8px;
    border-bottom: 1px solid var(--border);
    padding-bottom: 6px;
}
.pt-price-up { color: var(--accent-green) !important; font-family: var(--mono); }
.pt-price-down { color: var(--accent-red) !important; font-family: var(--mono); }
.pt-price-neutral { color: var(--text-primary) !important; font-family: var(--mono); }
.pt-badge-green {
    background: rgba(0,230,118,0.15); color: #00e676;
    padding: 2px 8px; border-radius: 4px; font-size: 0.72rem; font-weight: 600;
}
.pt-badge-red {
    background: rgba(255,23,68,0.15); color: #ff5252;
    padding: 2px 8px; border-radius: 4px; font-size: 0.72rem; font-weight: 600;
}
.pt-badge-blue {
    background: rgba(41,121,255,0.15); color: #82b1ff;
    padding: 2px 8px; border-radius: 4px; font-size: 0.72rem; font-weight: 600;
}

/* Scrollbar */
::-webkit-scrollbar { width: 4px; height: 4px; }
::-webkit-scrollbar-track { background: var(--bg-primary); }
::-webkit-scrollbar-thumb { background: var(--border); border-radius: 2px; }

/* Hide streamlit elements */
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }
header { visibility: hidden; }

/* Ticker tape */
.ticker-tape {
    background: var(--bg-secondary);
    border-bottom: 1px solid var(--border);
    padding: 6px 0;
    overflow: hidden;
    white-space: nowrap;
    font-family: var(--mono);
    font-size: 0.75rem;
}
.ticker-item { display: inline-block; margin: 0 24px; }

/* Table styling */
.styled-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.8rem;
    font-family: var(--mono);
}
.styled-table th {
    background: var(--bg-secondary);
    color: var(--text-muted);
    text-transform: uppercase;
    font-size: 0.65rem;
    letter-spacing: 0.08em;
    padding: 8px 10px;
    text-align: right;
    border-bottom: 1px solid var(--border);
}
.styled-table th:first-child { text-align: left; }
.styled-table td {
    padding: 7px 10px;
    border-bottom: 1px solid rgba(30,45,71,0.5);
    text-align: right;
    color: var(--text-primary);
}
.styled-table td:first-child { text-align: left; color: var(--text-primary); font-weight: 500; }
.styled-table tr:hover td { background: var(--bg-hover); }

.logo-text {
    font-family: var(--mono);
    font-size: 1.1rem;
    font-weight: 700;
    color: var(--accent-blue);
    letter-spacing: -0.02em;
}
.logo-sub {
    font-size: 0.6rem;
    color: var(--text-muted);
    letter-spacing: 0.15em;
    text-transform: uppercase;
}
</style>
""", unsafe_allow_html=True)

from pages import (
    dashboard, watchlist, charts, options_chain,
    order_book, portfolio, screener, algo_builder,
    risk_monitor, ai_copilot, settings
)

# ── Sidebar Navigation ──────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="padding: 12px 0 20px 0; border-bottom: 1px solid #1e2d47; margin-bottom: 16px;">
        <div class="logo-text">⚡ ProTerminal</div>
        <div class="logo-sub">India · NSE · BSE · MCX</div>
    </div>
    """, unsafe_allow_html=True)

    nav_sections = {
        "📊 MARKET": {
            "🏠 Dashboard": "Dashboard",
            "👁️ Watchlist": "Watchlist",
            "📈 Charts": "Charts",
        },
        "🔧 TRADING": {
            "📋 Option Chain": "Option Chain",
            "📝 Order Book": "Order Book",
            "💼 Portfolio": "Portfolio",
        },
        "🔍 ANALYSIS": {
            "🔎 Screener": "Screener",
            "🤖 Algo Builder": "Algo Builder",
            "⚠️ Risk Monitor": "Risk Monitor",
        },
        "🧠 AI": {
            "💬 AI Copilot": "AI Copilot",
        },
        "⚙️ SYSTEM": {
            "⚙️ Settings": "Settings",
        },
    }

    if "page" not in st.session_state:
        st.session_state.page = "Dashboard"

    for section, pages in nav_sections.items():
        st.markdown(f"""<div style="font-size:0.6rem;font-weight:700;letter-spacing:0.12em;
            color:#455a7a;padding:10px 0 4px 0;text-transform:uppercase">{section}</div>""",
            unsafe_allow_html=True)
        for label, key in pages.items():
            selected = st.session_state.page == key
            btn_style = "background:#1a2540;color:#2979ff;border-left:2px solid #2979ff;" if selected else ""
            if st.button(
                label,
                key=f"nav_{key}",
                use_container_width=True,
            ):
                st.session_state.page = key
                st.rerun()

    st.markdown("---")
    # Market status indicator
    import datetime
    now = datetime.datetime.now()
    market_open = (9 <= now.hour < 15) or (now.hour == 15 and now.minute <= 30)
    status_color = "#00e676" if market_open else "#ff5252"
    status_text = "MARKET OPEN" if market_open else "MARKET CLOSED"
    st.markdown(f"""
    <div style="display:flex;align-items:center;gap:8px;padding:8px 0;font-size:0.72rem;">
        <div style="width:8px;height:8px;border-radius:50%;background:{status_color};
             box-shadow:0 0 6px {status_color};animation:pulse 2s infinite;"></div>
        <span style="color:{status_color};font-weight:600;font-family:monospace;">{status_text}</span>
    </div>
    <div style="font-size:0.65rem;color:#455a7a;">NSE · BSE · MCX</div>
    """, unsafe_allow_html=True)

# ── Page Router ──────────────────────────────────────────────────────────────
page = st.session_state.get("page", "Dashboard")

page_map = {
    "Dashboard": dashboard.show,
    "Watchlist": watchlist.show,
    "Charts": charts.show,
    "Option Chain": options_chain.show,
    "Order Book": order_book.show,
    "Portfolio": portfolio.show,
    "Screener": screener.show,
    "Algo Builder": algo_builder.show,
    "Risk Monitor": risk_monitor.show,
    "AI Copilot": ai_copilot.show,
    "Settings": settings.show,
}

if page in page_map:
    page_map[page]()
