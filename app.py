import streamlit as st
import pandas as pd
from concurrent.futures import ThreadPoolExecutor, as_completed
import config
from universe import load_nifty500
from kite_provider import MarketDataProvider
from strategies import evaluate_swing, evaluate_intraday
from news_engine import fetch_stock_news
from ai_engine import validate_signal_with_news, parse_natural_language_screen
from alerts import send_telegram_alert

st.set_page_config(page_title="Nifty 500 AI Screener Pro", layout="wide")
st.title("📈 Nifty 500 AI Stock Screener & Long/Short Alert Engine")
st.caption("Powered by Zerodha Kite Connect + Gemini 2.5 Flash News Gatekeeper")

# --- Sidebar: Kite Authentication & Scan Settings ---
with st.sidebar:
    st.header("🔑 Zerodha Kite Session")
    api_key = st.text_input("Kite API Key", value=config.KITE_API_KEY, type="password")
    api_secret = st.text_input("Kite API Secret", value=config.KITE_API_SECRET, type="password")
    access_token = st.text_input("Daily Access Token", value=config.KITE_ACCESS_TOKEN, type="password")

    if api_key:
        st.markdown(f"[1. Open Zerodha Login URL]({MarketDataProvider.generate_login_url(api_key)})")
    req_token = st.text_input("2. Paste request_token from redirect URL")
    if st.button("Generate Access Token") and api_key and api_secret and req_token:
        try:
            new_token = MarketDataProvider.exchange_request_token(api_key, api_secret, req_token)
            st.success("Access Token generated! Copy into Secrets/.env:")
            st.code(new_token)
        except Exception as e:
            st.error(f"Token exchange failed: {e}")

    st.divider()
    st.header("⚙️ Scanner Controls")
    scan_mode = st.selectbox("Strategy Mode", ["Swing (Multi-Timeframe)", "Intraday (30m ORB + VWAP)"])
    direction_choice = st.radio("Trade Direction", ["BOTH", "LONG", "SHORT"], horizontal=True)
    max_stocks = st.slider("Nifty 500 Stocks to Scan", min_value=20, max_value=500, value=100, step=20)
    send_tg = st.checkbox("Send Approved Alerts to Telegram", value=False)

# --- Natural Language AI Screener Bar ---
nl_query = st.text_input(
    "🤖 Ask AI Screener (Plain English)",
    placeholder="e.g., Show high volume bearish short setups in IT or Auto stocks with strong trend"
)

universe_df = load_nifty500()
st.info(f"Loaded **{len(universe_df)}** Nifty 500 constituents.")

if st.button("🚀 Run Nifty 500 AI Scan", type="primary"):
    ai_filters = parse_natural_language_screen(nl_query) if nl_query else {
        "direction": direction_choice, "min_rsi": 0, "max_rsi": 100,
        "min_rvol": 1.0, "min_adx": 0, "sector_keyword": ""
    }

    target_dir = direction_choice if direction_choice != "BOTH" else ai_filters.get("direction", "BOTH")
    sector_kw = ai_filters.get("sector_keyword", "").strip().lower()

    filtered_universe = universe_df.copy()
    if sector_kw:
        filtered_universe = filtered_universe[
            filtered_universe["Industry"].str.lower().str.contains(sector_kw, na=False)
        ]
    symbols = filtered_universe["Symbol"].head(max_stocks).tolist()

    provider = MarketDataProvider(api_key=api_key, access_token=access_token)
    mode_key = "swing" if "Swing" in scan_mode else "intraday"

    results = []
    progress = st.progress(0)
    status_text = st.empty()

    def process_one(sym: str):
        daily_df = provider.get_historical(sym, interval="day", days=320)
        if daily_df.empty:
            return []
        if mode_key == "swing":
            sigs = evaluate_swing(sym, daily_df, is_fno=provider.is_fno(sym))
        else:
            df_5m = provider.get_historical(sym, interval="5minute", days=5)
            sigs = evaluate_intraday(sym, df_5m, daily_df)

        valid = []
        for s in sigs:
            if target_dir != "BOTH" and s.direction != target_dir:
                continue
            if not (ai_filters["min_rsi"] <= s.rsi <= ai_filters["max_rsi"]):
                continue
            if s.rvol < ai_filters["min_rvol"] or s.adx < ai_filters["min_adx"]:
                continue

            headlines = fetch_stock_news(sym, limit=4)
            verdict = validate_signal_with_news(s, headlines)
            if verdict.get("approved", True):
                row = s.to_dict()
                row["AI_Confidence"] = verdict.get("adjusted_confidence", s.confidence)
                row["News_Sentiment"] = verdict.get("sentiment", "NEUTRAL")
                row["AI_Catalyst_Note"] = verdict.get("ai_summary", "")
                valid.append((s, verdict, row))
        return valid

    completed = 0
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {pool.submit(process_one, sym): sym for sym in symbols}
        for fut in as_completed(futures):
            completed += 1
            progress.progress(completed / max(len(symbols), 1))
            status_text.text(f"Scanned {completed}/{len(symbols)} stocks...")
            for sig, verdict, row in fut.result():
                results.append(row)
                if send_tg:
                    send_telegram_alert(sig, verdict)

    status_text.empty()
    if results:
        res_df = pd.DataFrame(results).sort_values(by="AI_Confidence", ascending=False)
        st.success(f"Found {len(res_df)} AI-validated setups!")
        st.dataframe(res_df, use_container_width=True)
    else:
        st.warning("No stocks passed all multi-timeframe technical + AI news filters right now.")
