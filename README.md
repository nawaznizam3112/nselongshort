# Nifty 500 AI Stock Screener & Long/Short Alert Engine

## Features
- **Full Nifty 500 Universe:** Dynamically loads Nifty 500 constituents from NSE Indices.
- **Long & Short Institutional Setups:**
  - *Swing Long:* Weekly Trend Gate + TTM Volatility Squeeze Breakout & Stage-2 21-EMA Pullback.
  - *Swing Short:* Weekly Bearish Gate + Squeeze Breakdown & Stage-4 21-EMA Rejection (filtered to F&O stocks).
  - *Intraday Long & Short:* 30-Min Opening Range Breakout/Breakdown (ORB) + VWAP + Supertrend + 1.8x RVOL.
- **Gemini 2.5 Flash News Gatekeeper:** Checks live NSE headlines and vetoes alerts facing conflicting news catalysts.
- **Cloud-Ready Secrets:** Works seamlessly with local `.env` and Streamlit Community Cloud `st.secrets`.
