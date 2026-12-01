import io
import requests
import pandas as pd

NIFTY_500_CSV_URL = "https://www.niftyindices.com/IndexConstituent/ind_nifty500list.csv"

FALLBACK_NIFTY_50 = [
    ("RELIANCE", "Energy"), ("TCS", "IT"), ("HDFCBANK", "Financial Services"),
    ("ICICIBANK", "Financial Services"), ("BHARTIARTL", "Telecom"), ("INFY", "IT"),
    ("SBIN", "Financial Services"), ("ITC", "FMCG"), ("HINDUNILVR", "FMCG"),
    ("LT", "Capital Goods"), ("BAJFINANCE", "Financial Services"), ("HCLTECH", "IT"),
    ("MARUTI", "Automobile"), ("SUNPHARMA", "Healthcare"), ("ADANIENT", "Metals & Mining"),
    ("KOTAKBANK", "Financial Services"), ("TITAN", "Consumer Durables"),
    ("ONGC", "Oil & Gas"), ("TATAMOTORS", "Automobile"), ("NTPC", "Power"),
    ("AXISBANK", "Financial Services"), ("ULTRACEMCO", "Construction Materials"),
    ("ADANIPORTS", "Services"), ("WIPRO", "IT"), ("COALINDIA", "Metals & Mining"),
    ("BAJAJFINSV", "Financial Services"), ("POWERGRID", "Power"), ("M&M", "Automobile"),
    ("ASIANPAINT", "Consumer Durables"), ("TATASTEEL", "Metals & Mining"),
    ("JSWSTEEL", "Metals & Mining"), ("TRENT", "Retail"), ("BEL", "Capital Goods"),
    ("HAL", "Capital Goods"), ("VBL", "FMCG"), ("ZOMATO", "Consumer Services"),
    ("DLF", "Realty"), ("INDIGO", "Services"), ("SIEMENS", "Capital Goods"),
    ("ABB", "Capital Goods"), ("CHOLAFIN", "Financial Services"), ("GRASIM", "Construction Materials"),
    ("TECHM", "IT"), ("HINDALCO", "Metals & Mining"), ("CIPLA", "Healthcare"),
    ("DRREDDY", "Healthcare"), ("EICHERMOT", "Automobile"), ("BAJAJ-AUTO", "Automobile"),
    ("DIVISLAB", "Healthcare"), ("APOLLOHOSP", "Healthcare")
]

def load_nifty500() -> pd.DataFrame:
    """Fetches official Nifty 500 constituents from NSE Indices with safe fallback."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    try:
        resp = requests.get(NIFTY_500_CSV_URL, headers=headers, timeout=10)
        if resp.status_code == 200 and "Symbol" in resp.text:
            df = pd.read_csv(io.StringIO(resp.text))
            df = df[["Symbol", "Industry", "Company Name"]].dropna(subset=["Symbol"])
            df["Symbol"] = df["Symbol"].str.strip().str.upper()
            return df
    except Exception:
        pass

    return pd.DataFrame(
        [(sym, ind, sym) for sym, ind in FALLBACK_NIFTY_50],
        columns=["Symbol", "Industry", "Company Name"]
    )
