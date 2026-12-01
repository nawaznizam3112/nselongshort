import numpy as np
import pandas as pd

def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty or len(df) < 30:
        return df
    df = df.copy()

    # EMAs
    for span in (9, 21, 50, 200):
        df[f"EMA_{span}"] = df["Close"].ewm(span=span, adjust=False).mean()

    # RSI (14)
    delta = df["Close"].diff()
    gain = delta.clip(lower=0).ewm(alpha=1/14, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    df["RSI"] = 100 - (100 / (1 + rs))

    # ATR (14)
    high_low = df["High"] - df["Low"]
    high_close = (df["High"] - df["Close"].shift()).abs()
    low_close = (df["Low"] - df["Close"].shift()).abs()
    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    df["ATR"] = tr.ewm(alpha=1/14, adjust=False).mean()

    # Relative Volume (20)
    df["VOL_SMA20"] = df["Volume"].rolling(20).mean()
    df["RVOL"] = df["Volume"] / df["VOL_SMA20"].replace(0, np.nan)

    # Bollinger Bands (20, 2) & Keltner Channels (20, 1.5) for TTM Squeeze
    sma20 = df["Close"].rolling(20).mean()
    std20 = df["Close"].rolling(20).std()
    df["BB_UPPER"] = sma20 + 2 * std20
    df["BB_LOWER"] = sma20 - 2 * std20
    df["KC_UPPER"] = df["EMA_21"] + 1.5 * df["ATR"]
    df["KC_LOWER"] = df["EMA_21"] - 1.5 * df["ATR"]
    df["SQUEEZE_ON"] = (df["BB_UPPER"] < df["KC_UPPER"]) & (df["BB_LOWER"] > df["KC_LOWER"])

    # ADX (14)
    up_move = df["High"].diff()
    down_move = -df["Low"].diff()
    plus_dm = np.where((up_move > down_move) & (up_move > 0), up_move, 0.0)
    minus_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0.0)
    plus_di = 100 * pd.Series(plus_dm, index=df.index).ewm(alpha=1/14, adjust=False).mean() / df["ATR"]
    minus_di = 100 * pd.Series(minus_dm, index=df.index).ewm(alpha=1/14, adjust=False).mean() / df["ATR"]
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)
    df["ADX"] = dx.ewm(alpha=1/14, adjust=False).mean()

    # Supertrend (10, 3)
    hl2 = (df["High"] + df["Low"]) / 2
    atr10 = tr.ewm(alpha=1/10, adjust=False).mean()
    upper_band = hl2 + 3.0 * atr10
    lower_band = hl2 - 3.0 * atr10
    st_dir = np.ones(len(df), dtype=int)
    final_upper = upper_band.copy()
    final_lower = lower_band.copy()

    for i in range(1, len(df)):
        if upper_band.iloc[i] < final_upper.iloc[i - 1] or df["Close"].iloc[i - 1] > final_upper.iloc[i - 1]:
            final_upper.iloc[i] = upper_band.iloc[i]
        else:
            final_upper.iloc[i] = final_upper.iloc[i - 1]

        if lower_band.iloc[i] > final_lower.iloc[i - 1] or df["Close"].iloc[i - 1] < final_lower.iloc[i - 1]:
            final_lower.iloc[i] = lower_band.iloc[i]
        else:
            final_lower.iloc[i] = final_lower.iloc[i - 1]

        if st_dir[i - 1] == 1 and df["Close"].iloc[i] < final_lower.iloc[i]:
            st_dir[i] = -1
        elif st_dir[i - 1] == -1 and df["Close"].iloc[i] > final_upper.iloc[i]:
            st_dir[i] = 1
        else:
            st_dir[i] = st_dir[i - 1]

    df["SUPERTREND_DIR"] = st_dir
    return df

def add_intraday_vwap(df_5m: pd.DataFrame) -> pd.DataFrame:
    if df_5m.empty:
        return df_5m
    df = df_5m.copy()
    tp = (df["High"] + df["Low"] + df["Close"]) / 3
    session_date = df.index.date
    df["PV"] = tp * df["Volume"]
    df["CUM_PV"] = df.groupby(session_date)["PV"].cumsum()
    df["CUM_VOL"] = df.groupby(session_date)["Volume"].cumsum().replace(0, np.nan)
    df["VWAP"] = df["CUM_PV"] / df["CUM_VOL"]
    return df
