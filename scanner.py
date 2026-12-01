import argparse
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from universe import load_nifty500
from kite_provider import MarketDataProvider
from strategies import evaluate_swing, evaluate_intraday
from news_engine import fetch_stock_news
from ai_engine import validate_signal_with_news
from alerts import send_telegram_alert

def scan_symbol(provider: MarketDataProvider, symbol: str, mode: str, direction_filter: str):
    daily_df = provider.get_historical(symbol, interval="day", days=320)
    if daily_df.empty:
        return []

    if mode == "swing":
        raw_signals = evaluate_swing(symbol, daily_df, is_fno=provider.is_fno(symbol))
    else:
        df_5m = provider.get_historical(symbol, interval="5minute", days=5)
        raw_signals = evaluate_intraday(symbol, df_5m, daily_df)

    approved_results = []
    for sig in raw_signals:
        if direction_filter != "BOTH" and sig.direction != direction_filter:
            continue
        headlines = fetch_stock_news(symbol, limit=4)
        verdict = validate_signal_with_news(sig, headlines)
        if verdict.get("approved", True) and verdict.get("adjusted_confidence", 0) >= 75:
            approved_results.append((sig, verdict))
            send_telegram_alert(sig, verdict)
    return approved_results

def run_scan(mode: str = "swing", limit: int = 500, direction: str = "BOTH"):
    universe_df = load_nifty500().head(limit)
    symbols = universe_df["Symbol"].tolist()
    provider = MarketDataProvider()

    print(f"Scanning {len(symbols)} Nifty 500 stocks | Mode: {mode.upper()} | Direction: {direction}")
    # Keep workers=3 to respect Zerodha Kite 3 requests/sec historical rate limit
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {pool.submit(scan_symbol, provider, sym, mode, direction): sym for sym in symbols}
        for fut in as_completed(futures):
            sym = futures[fut]
            try:
                matches = fut.result()
                for sig, verdict in matches:
                    print(f"[ALERT] {sig.direction} {sig.symbol} | {sig.strategy} | Entry: {sig.entry} | AI Conf: {verdict['adjusted_confidence']}%")
            except Exception as e:
                print(f"[Error {sym}] {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Nifty 500 AI Long/Short Scanner")
    parser.add_argument("--mode", choices=["swing", "intraday"], default="swing")
    parser.add_argument("--direction", choices=["BOTH", "LONG", "SHORT"], default="BOTH")
    parser.add_argument("--limit", type=int, default=500, help="Number of Nifty 500 stocks to scan")
    parser.add_argument("--loop", action="store_true", help="Run continuously every 5 minutes")
    args = parser.parse_args()

    while True:
        run_scan(mode=args.mode, limit=args.limit, direction=args.direction)
        if not args.loop:
            break
        print("Sleeping 5 minutes before next cycle...")
        time.sleep(300)
