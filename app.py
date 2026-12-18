
import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(
    page_title="India AI Stock Scanner",
    page_icon="📈",
    layout="wide"
)

# ---------- DESIGN ----------
st.markdown("""
<style>
.stApp {
    background-color: #0b1220;
    color: white;
}
[data-testid="stMetric"] {
    background: #17243a;
    padding: 14px;
    border-radius: 12px;
}
</style>
""", unsafe_allow_html=True)

st.title("📈 INDIA AI STOCK SCANNER")
st.caption("NSE / BSE | Historical Analysis | Educational Paper Trading")

# ---------- WATCHLIST ----------
watchlist = {
    "RELIANCE": "RELIANCE.NS",
    "TCS": "TCS.NS",
    "INFOSYS": "INFY.NS",
    "HDFC BANK": "HDFCBANK.NS",
    "ICICI BANK": "ICICIBANK.NS",
    "SBI": "SBIN.NS"
}

@st.cache_data(ttl=900)
def get_data(symbol, period):
    df = yf.download(
        symbol,
        period=period,
        interval="1d",
        auto_adjust=True,
        progress=False
    )

    if df.empty:
        return pd.DataFrame()

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    df = df.copy()

    close = df["Close"]
    df["EMA_9"] = close.ewm(span=9, adjust=False).mean()
    df["EMA_21"] = close.ewm(span=21, adjust=False).mean()

    delta = close.diff()
    gain = delta.clip(lower=0).ewm(
        alpha=1/14, adjust=False
    ).mean()
    loss = -delta.clip(upper=0).ewm(
        alpha=1/14, adjust=False
    ).mean()

    rs = gain / loss.replace(0, float("nan"))
    df["RSI"] = 100 - (100 / (1 + rs))

    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()

    df["MACD"] = ema12 - ema26
    df["MACD_Signal"] = df["MACD"].ewm(
        span=9, adjust=False
    ).mean()

    return df.dropna(subset=["Close"])

def read_signal(row):
    if (
        row["EMA_9"] > row["EMA_21"]
        and row["MACD"] > row["MACD_Signal"]
        and row["RSI"] < 70
    ):
        return "Bullish setup"

    if (
        row["EMA_9"] < row["EMA_21"]
        and row["MACD"] < row["MACD_Signal"]
        and row["RSI"] > 30
    ):
        return "Bearish setup"

    return "Neutral"

# ---------- SIDEBAR ----------
st.sidebar.header("Dashboard Settings")

selected_name = st.sidebar.selectbox(
    "Select NSE stock",
    list(watchlist.keys())
)

period = st.sidebar.selectbox(
    "Historical period",
    ["1mo", "3mo", "6mo", "1y", "2y"],
    index=2
)

selected_symbol = watchlist[selected_name]

data = get_data(selected_symbol, period)

if data.empty:
    st.error("Historical data unavailable. Please retry later.")
    st.stop()

latest = data.iloc[-1]
price = float(latest["Close"])

# ---------- METRICS ----------
st.subheader("Market Overview")

c1, c2, c3, c4 = st.columns(4)

c1.metric("Latest Close", f"₹{price:,.2f}")
c2.metric("RSI", f"{latest['RSI']:.2f}")
c3.metric("EMA 9", f"₹{latest['EMA_9']:,.2f}")
c4.metric("EMA 21", f"₹{latest['EMA_21']:,.2f}")

st.info(
    f"Indicator reading: **{read_signal(latest)}**. "
    "This is a technical classification, not a trade recommendation."
)

# ---------- PRICE CHART ----------
st.subheader(f"{selected_name} - Historical Price")

fig = go.Figure()

fig.add_trace(go.Scatter(
    x=data.index,
    y=data["Close"],
    name="Closing Price"
))

fig.add_trace(go.Scatter(
    x=data.index,
    y=data["EMA_9"],
    name="EMA 9"
))

fig.add_trace(go.Scatter(
    x=data.index,
    y=data["EMA_21"],
    name="EMA 21"
))

fig.update_layout(
    template="plotly_dark",
    height=430,
    xaxis_title="Date",
    yaxis_title="Price (INR)"
)

st.plotly_chart(fig, use_container_width=True)

# ---------- RSI CHART ----------
st.subheader("Relative Strength Index")

rsi_fig = go.Figure()

rsi_fig.add_trace(go.Scatter(
    x=data.index,
    y=data["RSI"],
    name="RSI"
))

rsi_fig.add_hline(y=70, line_dash="dash")
rsi_fig.add_hline(y=30, line_dash="dash")

rsi_fig.update_layout(
    template="plotly_dark",
    height=300
)

st.plotly_chart(rsi_fig, use_container_width=True)

# ---------- MACD CHART ----------
st.subheader("MACD Analysis")

macd_fig = go.Figure()

macd_fig.add_trace(go.Scatter(
    x=data.index,
    y=data["MACD"],
    name="MACD"
))

macd_fig.add_trace(go.Scatter(
    x=data.index,
    y=data["MACD_Signal"],
    name="Signal"
))

macd_fig.update_layout(
    template="plotly_dark",
    height=300
)

st.plotly_chart(macd_fig, use_container_width=True)

# ---------- MULTI-STOCK SCANNER ----------
st.subheader("NSE Watchlist Scanner")

if st.button("Scan all watchlist stocks"):
    results = []

    for name, symbol in watchlist.items():
        stock_data = get_data(symbol, period)

        if stock_data.empty:
            continue

        row = stock_data.iloc[-1]

        results.append({
            "Stock": name,
            "Price": round(float(row["Close"]), 2),
            "RSI": round(float(row["RSI"]), 2),
            "EMA 9": round(float(row["EMA_9"]), 2),
            "EMA 21": round(float(row["EMA_21"]), 2),
            "MACD": round(float(row["MACD"]), 3),
            "Reading": read_signal(row)
        })

    if results:
        st.dataframe(
            pd.DataFrame(results),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.warning("No watchlist data available.")

# ---------- PAPER TRADING ----------
st.divider()
st.header("💰 Virtual Paper Trading")

if "cash" not in st.session_state:
    st.session_state.cash = 100000.0

if "holdings" not in st.session_state:
    st.session_state.holdings = {}

if "history" not in st.session_state:
    st.session_state.history = []

st.metric("Available Virtual Cash",
          f"₹{st.session_state.cash:,.2f}")

quantity = st.number_input(
    "Number of virtual shares",
    min_value=1,
    max_value=1000,
    value=1
)

if st.button("Simulate BUY"):
    cost = price * quantity

    if cost > st.session_state.cash:
        st.error("Insufficient virtual cash.")
    else:
        old = st.session_state.holdings.get(
            selected_name,
            {"qty": 0, "avg": 0.0}
        )

        new_qty = old["qty"] + quantity
        new_avg = (
            old["qty"] * old["avg"] + cost
        ) / new_qty

        st.session_state.cash -= cost

        st.session_state.holdings[selected_name] = {
            "qty": new_qty,
            "avg": new_avg
        }

        st.session_state.history.append({
            "Stock": selected_name,
            "Action": "BUY",
            "Quantity": quantity,
            "Price": price
        })

        st.success("Virtual purchase recorded!")

if selected_name in st.session_state.holdings:
    if st.button("Simulate SELL"):
        holding = st.session_state.holdings[selected_name]

        sell_qty = min(quantity, holding["qty"])
        proceeds = sell_qty * price

        holding["qty"] -= sell_qty
        st.session_state.cash += proceeds

        st.session_state.history.append({
            "Stock": selected_name,
            "Action": "SELL",
            "Quantity": sell_qty,
            "Price": price
        })

        if holding["qty"] == 0:
            del st.session_state.holdings[selected_name]

        st.success("Virtual sale recorded!")

# ---------- HOLDINGS ----------
st.subheader("Your Virtual Holdings")

portfolio_value = 0
invested = 0
holding_rows = []

for name, holding in st.session_state.holdings.items():
    symbol = watchlist[name]
    stock_data = get_data(symbol, period)

    if stock_data.empty:
        continue

    current = float(stock_data["Close"].iloc[-1])
    value = holding["qty"] * current
    cost = holding["qty"] * holding["avg"]

    portfolio_value += value
    invested += cost

    holding_rows.append({
        "Stock": name,
        "Quantity": holding["qty"],
        "Average Price": round(holding["avg"], 2),
        "Latest Price": round(current, 2),
        "Market Value": round(value, 2),
        "Unrealized P&L": round(value - cost, 2)
    })

if holding_rows:
    st.dataframe(
        pd.DataFrame(holding_rows),
        use_container_width=True,
        hide_index=True
    )
else:
    st.write("No virtual holdings yet.")

total_equity = st.session_state.cash + portfolio_value

m1, m2, m3 = st.columns(3)
m1.metric("Portfolio Value", f"₹{portfolio_value:,.2f}")
m2.metric("Unrealized P&L", f"₹{portfolio_value-invested:,.2f}")
m3.metric("Total Virtual Equity", f"₹{total_equity:,.2f}")

# ---------- HISTORY ----------
st.subheader("Virtual Transaction History")

if st.session_state.history:
    st.dataframe(
        pd.DataFrame(st.session_state.history),
        use_container_width=True,
        hide_index=True
    )
else:
    st.write("No virtual transactions yet.")

st.caption(
    "Educational demonstration only. Historical data may be delayed "
    "or unavailable. Prices are not guaranteed live quotes. "
    "No brokerage connection or real orders are enabled. "
    "Paper-trading state is held in the current app session."
)
