# ⚡ ProTerminal India

**Professional-grade trading terminal for Indian markets — NSE · BSE · MCX**

Built with Streamlit + Plotly + Claude AI. Deployable to Streamlit Cloud in minutes.

---

## 🖥️ Screenshots

| Dashboard | Option Chain | AI Copilot |
|-----------|-------------|------------|
| Live indices, FII/DII, top movers | Full chain with Greeks & IV Skew | Claude-powered NLP trading assistant |

---

## 🚀 Deploy to Streamlit Cloud (Free)

### Step 1 — Fork / Clone
```bash
git clone https://github.com/YOUR_USERNAME/proterm-india.git
cd proterm-india
```

### Step 2 — Install locally (optional test)
```bash
pip install -r requirements.txt
streamlit run app.py
```

### Step 3 — Push to GitHub
```bash
git init
git add .
git commit -m "Initial ProTerminal India"
git remote add origin https://github.com/YOUR_USERNAME/proterm-india.git
git push -u origin main
```

### Step 4 — Deploy on Streamlit Cloud
1. Go to **[share.streamlit.io](https://share.streamlit.io)**
2. Click **"New app"**
3. Select your repo → branch: `main` → Main file: `app.py`
4. Click **"Deploy"**

### Step 5 — Add API Keys (Streamlit Cloud Secrets)
In your app on Streamlit Cloud → **Settings → Secrets**, paste:
```toml
ANTHROPIC_API_KEY = "sk-ant-api03-..."
ANGEL_API_KEY = "your_key"
ANGEL_CLIENT_ID = "your_id"
```

---

## 📦 Features

### 🏠 Dashboard
- Live Nifty 50, BankNifty, FinNifty, Sensex ticker tape
- Intraday candlestick chart
- Top gainers / losers / OI surge
- FII/DII cash flow bar chart
- India VIX gauge
- Global indices + MCX commodities panel

### 👁️ Watchlist
- 5 configurable watchlists
- Live bid/ask, volume, VWAP
- Level 2 market depth with visual bars
- One-click buy/sell routing to Order Book

### 📈 Charts
- Candlestick, Heikin-Ashi, Line, OHLC
- Indicators: EMA 20/50, Bollinger Bands, VWAP, SuperTrend
- RSI, MACD, Volume subplots
- Multiple timeframes: 1min → 1day

### 📋 Option Chain
- Full NSE-style option chain: Nifty, BankNifty, FinNifty
- Live Greeks: Delta, IV per strike
- ATM highlighted with 🎯
- OI bar visualisation
- Tabs: Chain · OI Analysis · PCR Chart · IV Skew
- Max Pain calculator + PCR display

### 📝 Order Book
- Full order form: Market/Limit/SL/SL-M
- Buy/Sell with margin estimate
- Level 2 depth with bid/ask pressure bar
- Today's orders, pending orders, trades history
- Status badges: COMPLETE / OPEN / REJECTED / CANCELLED

### 💼 Portfolio
- Holdings with P&L, invested vs current
- Open F&O positions
- 1-year cumulative P&L curve + drawdown chart
- Sector allocation pie chart
- P&L by stock bar chart
- Analytics: Sharpe, Win Rate, Max Drawdown, Calmar
- Margin utilisation gauge

### 🔎 Screener
- Technical screener: RSI, Volume Ratio, Chg%, Sector filter
- Preset scans: RSI Oversold, 52W Breakout, Volume Surge, OI Buildup
- Fundamental screener: P/E, Market Cap, Sector
- Options Flow Screener: Bull Sweep, Bear Sweep, Golden Sweep
- RSI vs Chg% scatter plot

### 🤖 Algo Builder
- Strategy configuration UI (entry/exit indicators, SL, target)
- Auto-generates Python strategy code preview
- Backtester: RSI-based, equity curve, trade list
- Paper trading stats panel
- Live strategy manager with per-strategy kill switch

### ⚠️ Risk Monitor
- Monte Carlo VaR & CVaR with configurable confidence/horizon
- Loss distribution histogram
- VaR breakdown by position
- SEBI Peak Margin Compliance Dashboard
- Margin gauge + segment breakdown
- Drawdown Circuit Breaker configuration
- What-If Scenario Simulator (Nifty crash, VIX spike, etc.)
- Portfolio Correlation Matrix heatmap

### 🧠 AI Copilot (Claude API)
- Natural language trading queries in English + Hindi
- Quick prompts for common questions
- Full conversation history
- Demo mode (no API key needed) with realistic sample answers
- Live market context injected into every prompt

### ⚙️ Settings
- NSE API + Angel SmartAPI configuration
- Anthropic API key management
- Alert creation (price, RSI, volume) with SMS/Email/Push
- Display and trading preferences
- Account info + SEBI Audit Log
- 2FA (TOTP) status

---

## 🏗️ Project Structure

```
proterm-india/
├── app.py                    # Main entry point + navigation
├── requirements.txt          # Python dependencies
├── .streamlit/
│   ├── config.toml           # Dark theme + server config
│   └── secrets.toml.example  # API keys template
├── pages/
│   ├── dashboard.py          # Market overview
│   ├── watchlist.py          # Live quotes + depth
│   ├── charts.py             # Advanced charting
│   ├── options_chain.py      # NSE option chain
│   ├── order_book.py         # Order placement
│   ├── portfolio.py          # Holdings + P&L
│   ├── screener.py           # Stock screener
│   ├── algo_builder.py       # Strategy builder + backtester
│   ├── risk_monitor.py       # VaR + scenario simulator
│   ├── ai_copilot.py         # Claude AI assistant
│   └── settings.py           # Configuration
└── data/
    └── mock_data.py          # NSE mock data (replace with live API)
```

---

## 🔌 Connecting Live Data

All data currently uses realistic mock generators. To connect live APIs:

### NSE Live Data
Replace `data/mock_data.py` functions with calls to:
```python
# NSE API (public, no key)
GET https://www.nseindia.com/api/quote-equity?symbol=RELIANCE
GET https://www.nseindia.com/api/option-chain-indices?symbol=NIFTY
```

### Angel One SmartAPI
```python
from SmartApi import SmartConnect
obj = SmartConnect(api_key=ANGEL_API_KEY)
data = obj.generateSession(clientCode, password, totp)
```

---

## 🛡️ Disclaimer

> This terminal is for **educational and research purposes only**.
> It does not constitute SEBI-registered investment advice.
> Always consult a SEBI-registered investment advisor before trading.
> Trading in F&O carries significant risk of loss.

---

## 📄 License

MIT License — free to use, modify, and deploy.

---

*ProTerminal India v1.0 · Built with ❤️ for Indian traders*
