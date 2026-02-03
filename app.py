import streamlit as st
import yfinance as yf
import pandas as pd
import pandas_ta as ta
from datetime import datetime

st.set_page_config(page_title="Forex 1m Pro Scalper", layout="wide")

# Initialize History
if 'history' not in st.session_state:
    st.session_state.history = []

FOREX_PAIRS = {
    "EUR/USD": "EURUSD=X",
    "GBP/USD": "GBPUSD=X",
    "USD/JPY": "USDJPY=X",
    "AUD/USD": "AUDUSD=X",
    "BTC/USD": "BTC-USD"
}

st.sidebar.header("🕹️ Bot Controls")
selected_label = st.sidebar.selectbox("Choose Pair", list(FOREX_PAIRS.keys()))
ticker = FOREX_PAIRS[selected_label]

# Manual Trigger
get_signal = st.sidebar.button("🚀 GET SIGNAL NOW", use_container_width=True)

if st.sidebar.button("🗑️ Clear History"):
    st.session_state.history = []
    st.rerun()

st.title(f"📊 Live Scalper: {selected_label}")

def fetch_and_analyze():
    try:
        with st.spinner('Fetching live 1m data...'):
            # Download 1-minute data
            df = yf.download(ticker, period="2d", interval="1m", progress=False)
        
        if df.empty or len(df) < 30:
            st.error("Market data unavailable. Check if the market is open.")
            return

        # --- THE FIX FOR MULTI-INDEX ERROR ---
        # This flattens the columns if yfinance returns them in multiple layers
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        # -------------------------------------

        # Technical Analysis
        df.ta.rsi(length=14, append=True)
        df.ta.bbands(length=20, std=2, append=True)

        # Find columns dynamically
        rsi_col = [c for c in df.columns if 'RSI' in str(c)][0]
        l_band = [c for c in df.columns if 'BBL' in str(c)][0]
        u_band = [c for c in df.columns if 'BBU' in str(c)][0]

        last_row = df.iloc[-1]
        price = last_row['Close']
        rsi_val = last_row[rsi_col]

        # Signal Logic
        signal = "NEUTRAL"
        if price <= last_row[l_band] and rsi_val > 30:
            signal = "BUY (CALL)"
        elif price >= last_row[u_band] and rsi_val < 70:
            signal = "SELL (PUT)"

        # Save to History
        if signal != "NEUTRAL":
            st.session_state.history.insert(0, {
                "Time": datetime.now().strftime("%H:%M:%S"),
                "Signal": signal,
                "Price": f"{price:.4f}",
                "RSI": f"{rsi_val:.1f}"
            })

        # --- UI DISPLAY ---
        c1, c2, c3 = st.columns(3)
        c1.metric("Live Price", f"{price:.4f}")
        
        color = "green" if "BUY" in signal else "red" if "SELL" in signal else "gray"
        c2.markdown(f"### Signal: :{color}[{signal}]")
        c3.write(f"**Last Sync:** {datetime.now().strftime('%H:%M:%S')}")

        st.line_chart(df['Close'].tail(50))
        
        st.subheader("📝 Recent Signal History")
        if st.session_state.history:
            st.table(pd.DataFrame(st.session_state.history).head(10))

    except Exception as e:
        st.error(f"Technical Error: {e}")
        st.info("Check if your requirements.txt includes: pandas, yfinance, and pandas_ta")

# Run on button click or first load
if get_signal or not st.session_state.history:
    fetch_and_analyze()
else:
    st.info("Click 'GET SIGNAL NOW' to refresh.")