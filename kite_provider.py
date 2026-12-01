import datetime as dt
import time
import pandas as pd
import yfinance as yf
from kiteconnect import KiteConnect
import config

class MarketDataProvider:
    def __init__(self, api_key: str = None, access_token: str = None):
        self.api_key = api_key or config.KITE_API_KEY
        self.access_token = access_token or config.KITE_ACCESS_TOKEN
        self.kite = None
        self.instruments_map = {}
        self.fno_symbols = set()

        if self.api_key and self.access_token:
            try:
                self.kite = KiteConnect(api_key=self.api_key)
                self.kite.set_access_token(self.access_token)
                self._load_instruments()
            except Exception as e:
                print(f"[Kite Init Warning] {e}")
                self.kite = None

    def _load_instruments(self):
        if not self.kite:
            return
        try:
            nse_inst = self.kite.instruments("NSE")
            for row in nse_inst:
                if row.get("segment") == "NSE":
                    self.instruments_map[row["tradingsymbol"]] = row["instrument_token"]

            nfo_inst = self.kite.instruments("NFO")
            for row in nfo_inst:
                if row.get("instrument_type") == "FUT":
                    self.fno_symbols.add(row["name"])
        except Exception as e:
            print(f"[Instrument Load Warning] {e}")

    def is_fno(self, symbol: str) -> bool:
        if not self.fno_symbols:
            return True  # Allow if NFO master wasn't loaded
        return symbol in self.fno_symbols

    def get_historical(self, symbol: str, interval: str = "day", days: int = 260) -> pd.DataFrame:
        """
        interval: 'day' or '5minute'
        Uses Zerodha Kite Connect when authenticated; falls back to yfinance if unavailable.
        """
        if self.kite and symbol in self.instruments_map:
            try:
                token = self.instruments_map[symbol]
                to_date = dt.datetime.now()
                from_date = to_date - dt.timedelta(days=days)
                records = self.kite.historical_data(
                    instrument_token=token,
                    from_date=from_date,
                    to_date=to_date,
                    interval=interval
                )
                time.sleep(0.34)  # Respect Kite 3 req/sec rate limit
                if records:
                    df = pd.DataFrame(records)
                    df.rename(columns={"date": "Date", "open": "Open", "high": "High",
                                       "low": "Low", "close": "Close", "volume": "Volume"}, inplace=True)
                    df["Date"] = pd.to_datetime(df["Date"])
                    df.set_index("Date", inplace=True)
                    return df
            except Exception as e:
                print(f"[Kite Historical Fallback for {symbol}] {e}")

        # Fallback to Yahoo Finance (.NS)
        yf_interval = "5m" if interval == "5minute" else "1d"
        yf_period = "5d" if interval == "5minute" else "1y"
        try:
            df = yf.download(f"{symbol}.NS", period=yf_period, interval=yf_interval, progress=False, auto_adjust=True)
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            return df.dropna()
        except Exception:
            return pd.DataFrame()

    @staticmethod
    def generate_login_url(api_key: str) -> str:
        kite = KiteConnect(api_key=api_key)
        return kite.login_url()

    @staticmethod
    def exchange_request_token(api_key: str, api_secret: str, request_token: str) -> str:
        kite = KiteConnect(api_key=api_key)
        data = kite.generate_session(request_token, api_secret=api_secret)
        return data["access_token"]
