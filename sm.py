"""
Global Stock Explorer
----------------------
A Streamlit app that fetches live stock data from Yahoo Finance (yfinance),
shows the current price, and plots an interactive line chart across
multiple time periods.

Run locally:
    streamlit run app.py

Deploy free on Streamlit Community Cloud (share.streamlit.io):
    1. Push this folder (app.py + requirements.txt) to a public GitHub repo.
    2. Go to https://share.streamlit.io -> "New app".
    3. Point it at your repo / branch / app.py -> Deploy.
"""

import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime

# ----------------------------------------------------------------------
# Page configuration
# ----------------------------------------------------------------------
st.set_page_config(
    page_title="Global Stock Explorer",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ----------------------------------------------------------------------
# Suggested stocks — a curated global mix (name shown to user, ticker used for lookup)
# ----------------------------------------------------------------------
SUGGESTED_STOCKS = {
    "Apple (USA)": "AAPL",
    "Microsoft (USA)": "MSFT",
    "NVIDIA (USA)": "NVDA",
    "Alphabet / Google (USA)": "GOOGL",
    "Amazon (USA)": "AMZN",
    "Tesla (USA)": "TSLA",
    "Reliance Industries (India)": "RELIANCE.NS",
    "Tata Consultancy Services (India)": "TCS.NS",
    "HDFC Bank (India)": "HDFCBANK.NS",
    "Infosys (India)": "INFY.NS",
    "Samsung Electronics (South Korea)": "005930.KS",
    "Toyota Motor (Japan)": "7203.T",
    "Alibaba (China)": "BABA",
    "SAP (Germany)": "SAP.DE",
    "ASML Holding (Netherlands)": "ASML.AS",
    "Nestlé (Switzerland)": "NESN.SW",
    "Shell (UK)": "SHEL.L",
    "LVMH (France)": "MC.PA",
}

PERIOD_OPTIONS = {
    "1 Day": "1d",
    "5 Days": "5d",
    "1 Month": "1mo",
    "6 Months": "6mo",
    "Year to Date": "ytd",
    "1 Year": "1y",
    "5 Years": "5y",
    "Max": "max",
}

INTRADAY_INTERVAL = {"1d": "5m", "5d": "15m"}

# ----------------------------------------------------------------------
# Custom CSS for a cleaner, modern look
# ----------------------------------------------------------------------
st.markdown(
    """
    <style>
    .main { background-color: #0e1117; }
    .stMetric { background-color: #161b22; padding: 16px; border-radius: 12px; border: 1px solid #262c36; }
    div[data-testid="stMetricValue"] { font-size: 2rem; }
    .block-container { padding-top: 2rem; }
    h1, h2, h3 { font-weight: 700; }
    .stock-pill {
        display:inline-block; padding:4px 12px; border-radius:20px;
        background:#1f6feb22; color:#58a6ff; font-size:0.85rem; margin-right:6px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ----------------------------------------------------------------------
# Data fetching helpers (cached to avoid hammering Yahoo Finance)
# ----------------------------------------------------------------------
@st.cache_data(ttl=60, show_spinner=False)
def get_ticker_info(ticker: str) -> dict:
    t = yf.Ticker(ticker)
    try:
        info = t.info
    except Exception:
        info = {}
    return info


@st.cache_data(ttl=60, show_spinner=False)
def get_history(ticker: str, period: str) -> pd.DataFrame:
    interval = INTRADAY_INTERVAL.get(period, "1d")
    t = yf.Ticker(ticker)
    hist = t.history(period=period, interval=interval)
    return hist


@st.cache_data(ttl=30, show_spinner=False)
def get_fast_price(ticker: str):
    t = yf.Ticker(ticker)
    try:
        fi = t.fast_info
        price = fi.get("last_price") or fi.get("lastPrice")
        prev_close = fi.get("previous_close") or fi.get("previousClose")
        currency = fi.get("currency", "")
        return price, prev_close, currency
    except Exception:
        return None, None, ""


# ----------------------------------------------------------------------
# Sidebar — stock selection
# ----------------------------------------------------------------------
with st.sidebar:
    st.title("📈 Stock Explorer")
    st.caption("Live data via Yahoo Finance (yfinance)")

    st.subheader("Choose a stock")
    choice_mode = st.radio(
        "Pick how you want to select a stock",
        ["Suggested stocks", "Custom ticker"],
        horizontal=False,
    )

    if choice_mode == "Suggested stocks":
        chosen_name = st.selectbox("Suggested global stocks", list(SUGGESTED_STOCKS.keys()))
        ticker_symbol = SUGGESTED_STOCKS[chosen_name]
    else:
        ticker_symbol = st.text_input(
            "Enter a Yahoo Finance ticker symbol",
            value="AAPL",
            help="Examples: AAPL, MSFT, RELIANCE.NS, TCS.NS, 7203.T, SAP.DE",
        ).strip().upper()

    st.subheader("Chart time period")
    period_label = st.select_slider("Select period", options=list(PERIOD_OPTIONS.keys()), value="6 Months")
    period_value = PERIOD_OPTIONS[period_label]

    chart_type = st.radio("Chart style", ["Line", "Candlestick"], horizontal=True)

    st.divider()
    st.caption(f"Last refreshed: {datetime.now().strftime('%H:%M:%S')}")
    if st.button("🔄 Refresh data"):
        st.cache_data.clear()
        st.rerun()

# ----------------------------------------------------------------------
# Main panel
# ----------------------------------------------------------------------
if not ticker_symbol:
    st.warning("Please enter or select a ticker symbol from the sidebar.")
    st.stop()

info = get_ticker_info(ticker_symbol)
company_name = info.get("longName") or info.get("shortName") or ticker_symbol

st.markdown(f"## {company_name}  <span class='stock-pill'>{ticker_symbol}</span>", unsafe_allow_html=True)

sector = info.get("sector", "—")
industry = info.get("industry", "—")
exchange = info.get("exchange", "—")
st.caption(f"Sector: {sector}  |  Industry: {industry}  |  Exchange: {exchange}")

# --- Current price row ---
price, prev_close, currency = get_fast_price(ticker_symbol)

col1, col2, col3, col4 = st.columns(4)

if price is not None and prev_close:
    change = price - prev_close
    pct_change = (change / prev_close) * 100
    col1.metric(
        label=f"Current Price ({currency})",
        value=f"{price:,.2f}",
        delta=f"{change:,.2f} ({pct_change:,.2f}%)",
    )
else:
    col1.metric(label="Current Price", value="N/A")

day_high = info.get("dayHigh")
day_low = info.get("dayLow")
market_cap = info.get("marketCap")
volume = info.get("volume") or info.get("regularMarketVolume")

col2.metric("Day High", f"{day_high:,.2f}" if day_high else "N/A")
col3.metric("Day Low", f"{day_low:,.2f}" if day_low else "N/A")

if market_cap:
    if market_cap >= 1e12:
        cap_display = f"{market_cap / 1e12:,.2f} T"
    elif market_cap >= 1e9:
        cap_display = f"{market_cap / 1e9:,.2f} B"
    else:
        cap_display = f"{market_cap / 1e6:,.2f} M"
    col4.metric("Market Cap", cap_display)
else:
    col4.metric("Market Cap", "N/A")

st.divider()

# --- Historical chart ---
hist = get_history(ticker_symbol, period_value)

if hist.empty:
    st.error("No historical data found for this ticker/period combination. Try a different symbol or period.")
else:
    st.subheader(f"Price chart — {period_label}")

    fig = go.Figure()

    if chart_type == "Line":
        fig.add_trace(
            go.Scatter(
                x=hist.index,
                y=hist["Close"],
                mode="lines",
                name="Close",
                line=dict(color="#58a6ff", width=2),
                fill="tozeroy",
                fillcolor="rgba(88,166,255,0.08)",
            )
        )
    else:
        fig.add_trace(
            go.Candlestick(
                x=hist.index,
                open=hist["Open"],
                high=hist["High"],
                low=hist["Low"],
                close=hist["Close"],
                name=ticker_symbol,
                increasing_line_color="#3fb950",
                decreasing_line_color="#f85149",
            )
        )

    fig.update_layout(
        template="plotly_dark",
        height=500,
        margin=dict(l=10, r=10, t=10, b=10),
        xaxis_rangeslider_visible=False,
        paper_bgcolor="#0e1117",
        plot_bgcolor="#0e1117",
        hovermode="x unified",
    )
    st.plotly_chart(fig, use_container_width=True)

    # Volume chart
    with st.expander("📊 Volume"):
        vol_fig = go.Figure()
        vol_fig.add_trace(go.Bar(x=hist.index, y=hist["Volume"], marker_color="#8b949e"))
        vol_fig.update_layout(
            template="plotly_dark",
            height=250,
            margin=dict(l=10, r=10, t=10, b=10),
            paper_bgcolor="#0e1117",
            plot_bgcolor="#0e1117",
        )
        st.plotly_chart(vol_fig, use_container_width=True)

    # Raw data table
    with st.expander("🔍 View raw data"):
        st.dataframe(hist.sort_index(ascending=False), use_container_width=True)
        csv = hist.to_csv().encode("utf-8")
        st.download_button(
            "⬇️ Download as CSV",
            data=csv,
            file_name=f"{ticker_symbol}_{period_value}.csv",
            mime="text/csv",
        )

st.divider()
st.caption(
    "Data provided by Yahoo Finance via the yfinance library. "
    "Prices may be delayed and are for informational purposes only — not investment advice."
)
