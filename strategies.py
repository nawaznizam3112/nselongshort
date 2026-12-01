from dataclasses import dataclass, asdict
import pandas as pd
from indicators import add_indicators, add_intraday_vwap

@dataclass
class TradeSignal:
    symbol: str
    direction: str          # "LONG" or "SHORT"
    mode: str               # "SWING" or "INTRADAY"
    strategy: str
    entry: float
    stop_loss: float
    target_1: float
    target_2: float
    rvol: float
    rsi: float
    adx: float
    confidence: int
    notes: str

    def to_dict(self):
        return asdict(self)

def _weekly_trend(daily_df: pd.DataFrame) -> str:
    weekly = daily_df.resample("W-FRI").agg({
        "Open": "first", "High": "max", "Low": "min", "Close": "last", "Volume": "sum"
    }).dropna()
    if len(weekly) < 25:
        return "NEUTRAL"
    weekly = add_indicators(weekly)
    last = weekly.iloc[-1]
    if last["Close"] > last["EMA_21"] and last["RSI"] > 50:
        return "BULLISH"
    if last["Close"] < last["EMA_21"] and last["RSI"] < 50:
        return "BEARISH"
    return "NEUTRAL"

def evaluate_swing(symbol: str, daily_df: pd.DataFrame, is_fno: bool = True) -> list[TradeSignal]:
    signals = []
    if daily_df.empty or len(daily_df) < 210:
        return signals

    df = add_indicators(daily_df)
    w_trend = _weekly_trend(daily_df)
    last = df.iloc[-1]
    prev = df.iloc[-2]
    recent_squeeze = df["SQUEEZE_ON"].iloc[-6:-1].any()

    close = float(last["Close"])
    atr = float(last["ATR"])
    rvol = float(last["RVOL"])
    rsi = float(last["RSI"])
    adx = float(last["ADX"])

    # --- LONG SWING 1: VCP / TTM Squeeze Breakout ---
    high_20 = float(df["High"].iloc[-21:-1].max())
    if (w_trend == "BULLISH" and recent_squeeze and close > high_20
            and rvol >= 1.5 and last["SUPERTREND_DIR"] == 1 and 55 <= rsi <= 75):
        sl = round(close - 1.5 * atr, 2)
        risk = close - sl
        signals.append(TradeSignal(
            symbol=symbol, direction="LONG", mode="SWING",
            strategy="TTM Squeeze + 20D Breakout",
            entry=round(close, 2), stop_loss=sl,
            target_1=round(close + 2.0 * risk, 2),
            target_2=round(close + 3.0 * risk, 2),
            rvol=round(rvol, 2), rsi=round(rsi, 1), adx=round(adx, 1),
            confidence=84,
            notes="Weekly uptrend + Volatility Squeeze release on high volume."
        ))

    # --- LONG SWING 2: Stage-2 Institutional 21-EMA Pullback ---
    ema_aligned_bull = last["EMA_21"] > last["EMA_50"] > last["EMA_200"]
    touched_21_bull = last["Low"] <= last["EMA_21"] * 1.005 and close > last["EMA_21"] and close > last["Open"]
    if w_trend == "BULLISH" and ema_aligned_bull and touched_21_bull and adx >= 22 and 48 <= rsi <= 65:
        sl = round(min(last["Low"], last["EMA_21"] - 1.2 * atr), 2)
        risk = max(close - sl, 0.5 * atr)
        signals.append(TradeSignal(
            symbol=symbol, direction="LONG", mode="SWING",
            strategy="Stage-2 21-EMA Pullback",
            entry=round(close, 2), stop_loss=sl,
            target_1=round(close + 2.0 * risk, 2),
            target_2=round(close + 3.0 * risk, 2),
            rvol=round(rvol, 2), rsi=round(rsi, 1), adx=round(adx, 1),
            confidence=80,
            notes="21>50>200 EMA stack with bullish bounce off 21 EMA."
        ))

    # --- SHORT SWING (F&O / Positional Breakdown): Squeeze Breakdown & 21-EMA Rejection ---
    if is_fno and w_trend == "BEARISH":
        low_20 = float(df["Low"].iloc[-21:-1].min())
        if recent_squeeze and close < low_20 and rvol >= 1.5 and last["SUPERTREND_DIR"] == -1 and 25 <= rsi <= 45:
            sl = round(close + 1.5 * atr, 2)
            risk = sl - close
            signals.append(TradeSignal(
                symbol=symbol, direction="SHORT", mode="SWING",
                strategy="Bearish Squeeze + 20D Breakdown",
                entry=round(close, 2), stop_loss=sl,
                target_1=round(close - 2.0 * risk, 2),
                target_2=round(close - 3.0 * risk, 2),
                rvol=round(rvol, 2), rsi=round(rsi, 1), adx=round(adx, 1),
                confidence=83,
                notes="Weekly downtrend + Volatility Squeeze breakdown below 20D low."
            ))

        ema_aligned_bear = last["EMA_21"] < last["EMA_50"] < last["EMA_200"]
        rejected_21_bear = last["High"] >= last["EMA_21"] * 0.995 and close < last["EMA_21"] and close < last["Open"]
        if ema_aligned_bear and rejected_21_bear and adx >= 22 and 35 <= rsi <= 52:
            sl = round(max(last["High"], last["EMA_21"] + 1.2 * atr), 2)
            risk = max(sl - close, 0.5 * atr)
            signals.append(TradeSignal(
                symbol=symbol, direction="SHORT", mode="SWING",
                strategy="Stage-4 21-EMA Bearish Rejection",
                entry=round(close, 2), stop_loss=sl,
                target_1=round(close - 2.0 * risk, 2),
                target_2=round(close - 3.0 * risk, 2),
                rvol=round(rvol, 2), rsi=round(rsi, 1), adx=round(adx, 1),
                confidence=79,
                notes="21<50<200 EMA downtrend stack with bearish rejection at 21 EMA."
            ))

    return signals

def evaluate_intraday(symbol: str, df_5m: pd.DataFrame, daily_df: pd.DataFrame) -> list[TradeSignal]:
    signals = []
    if df_5m.empty or len(df_5m) < 25 or daily_df.empty or len(daily_df) < 55:
        return signals

    d_ind = add_indicators(daily_df)
    d_last = d_ind.iloc[-1]
    daily_bull = d_last["Close"] > d_last["EMA_21"] > d_last["EMA_50"]
    daily_bear = d_last["Close"] < d_last["EMA_21"] < d_last["EMA_50"]

    df = add_intraday_vwap(add_indicators(df_5m))
    latest_date = df.index[-1].date()
    today_df = df[df.index.date == latest_date]
    if len(today_df) < 7:
        return signals

    # First 6 candles of 5m = 30-minute Opening Range (9:15 - 9:45 AM)
    orb_slice = today_df.iloc[:6]
    orb_high = float(orb_slice["High"].max())
    orb_low = float(orb_slice["Low"].min())

    last = today_df.iloc[-1]
    close = float(last["Close"])
    vwap = float(last["VWAP"])
    atr = float(last["ATR"])
    rvol = float(last["RVOL"])
    rsi = float(last["RSI"])
    adx = float(last["ADX"])

    # --- INTRADAY LONG: 30-Min ORB + VWAP + Supertrend ---
    if (daily_bull and close > orb_high and close > vwap
            and last["EMA_9"] > last["EMA_21"] and last["SUPERTREND_DIR"] == 1
            and rvol >= 1.8 and 58 <= rsi <= 76):
        sl = round(max(vwap - 0.5 * atr, close - 1.5 * atr), 2)
        risk = max(close - sl, 0.5 * atr)
        signals.append(TradeSignal(
            symbol=symbol, direction="LONG", mode="INTRADAY",
            strategy="30m ORB + VWAP Surge (Long)",
            entry=round(close, 2), stop_loss=sl,
            target_1=round(close + 1.8 * risk, 2),
            target_2=round(close + 2.8 * risk, 2),
            rvol=round(rvol, 2), rsi=round(rsi, 1), adx=round(adx, 1),
            confidence=85,
            notes=f"Breakout above 30m ORB High ({orb_high:.2f}) & VWAP ({vwap:.2f}) with {rvol:.1f}x RVOL."
        ))

    # --- INTRADAY SHORT: 30-Min ORB Breakdown + Below VWAP + Bearish Supertrend ---
    if (daily_bear and close < orb_low and close < vwap
            and last["EMA_9"] < last["EMA_21"] and last["SUPERTREND_DIR"] == -1
            and rvol >= 1.8 and 24 <= rsi <= 42):
        sl = round(min(vwap + 0.5 * atr, close + 1.5 * atr), 2)
        risk = max(sl - close, 0.5 * atr)
        signals.append(TradeSignal(
            symbol=symbol, direction="SHORT", mode="INTRADAY",
            strategy="30m ORB + VWAP Breakdown (Short)",
            entry=round(close, 2), stop_loss=sl,
            target_1=round(close - 1.8 * risk, 2),
            target_2=round(close - 2.8 * risk, 2),
            rvol=round(rvol, 2), rsi=round(rsi, 1), adx=round(adx, 1),
            confidence=85,
            notes=f"Breakdown below 30m ORB Low ({orb_low:.2f}) & VWAP ({vwap:.2f}) with {rvol:.1f}x RVOL."
        ))

    return signals
