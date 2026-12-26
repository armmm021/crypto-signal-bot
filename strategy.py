"""Multi-indicator confluence strategy for BUY / SELL / HOLD signals."""

from dataclasses import dataclass
from typing import List
import pandas as pd


@dataclass
class SignalResult:
    symbol: str
    price: float
    action: str  # "BUY", "SELL", "HOLD"
    score: int  # Positive = bullish, Negative = bearish
    rsi: float
    reasons: List[str]


def evaluate_signal(symbol: str, df: pd.DataFrame, config) -> SignalResult:
    """Evaluate the latest closed/current candle for buy/sell confluence."""
    if len(df) < 2:
        last = df.iloc[-1]
        return SignalResult(symbol, float(last["close"]), "HOLD", 0, float(last.get("rsi", 50.0)), ["Insufficient data"])

    prev = df.iloc[-2]
    curr = df.iloc[-1]

    score = 0
    reasons: List[str] = []

    # 1. EMA Crossover & Trend
    if prev["ema_fast"] <= prev["ema_slow"] and curr["ema_fast"] > curr["ema_slow"]:
        score += 2
        reasons.append(f"EMA {config.EMA_FAST} crossed above EMA {config.EMA_SLOW}")
    elif prev["ema_fast"] >= prev["ema_slow"] and curr["ema_fast"] < curr["ema_slow"]:
        score -= 2
        reasons.append(f"EMA {config.EMA_FAST} crossed below EMA {config.EMA_SLOW}")
    elif curr["ema_fast"] > curr["ema_slow"]:
        score += 1
        reasons.append(f"Bullish EMA alignment ({config.EMA_FAST} > {config.EMA_SLOW})")
    else:
        score -= 1
        reasons.append(f"Bearish EMA alignment ({config.EMA_FAST} < {config.EMA_SLOW})")

    # 2. Price vs Trend EMA (50)
    if curr["close"] > curr["ema_trend"]:
        score += 1
        reasons.append(f"Price above EMA {config.EMA_TREND} trend")
    else:
        score -= 1
        reasons.append(f"Price below EMA {config.EMA_TREND} trend")

    # 3. RSI Momentum
    rsi = float(curr["rsi"]) if pd.notna(curr["rsi"]) else 50.0
    if rsi <= config.RSI_OVERSOLD:
        score += 2
        reasons.append(f"RSI oversold ({rsi:.1f} <= {config.RSI_OVERSOLD})")
    elif rsi >= config.RSI_OVERBOUGHT:
        score -= 2
        reasons.append(f"RSI overbought ({rsi:.1f} >= {config.RSI_OVERBOUGHT})")

    # 4. MACD Crossover
    if prev["macd"] <= prev["macd_signal"] and curr["macd"] > curr["macd_signal"]:
        score += 2
        reasons.append("MACD bullish crossover")
    elif prev["macd"] >= prev["macd_signal"] and curr["macd"] < curr["macd_signal"]:
        score -= 2
        reasons.append("MACD bearish crossover")
    elif curr["macd_hist"] > 0:
        score += 1
    else:
        score -= 1

    # 5. Bollinger Bands
    if pd.notna(curr["bb_lower"]) and curr["close"] <= curr["bb_lower"]:
        score += 1
        reasons.append("Price at/below lower Bollinger Band")
    elif pd.notna(curr["bb_upper"]) and curr["close"] >= curr["bb_upper"]:
        score -= 1
        reasons.append("Price at/above upper Bollinger Band")

    # Decision threshold
    if score >= 3:
        action = "BUY"
    elif score <= -3:
        action = "SELL"
    else:
        action = "HOLD"

    return SignalResult(
        symbol=symbol,
        price=float(curr["close"]),
        action=action,
        score=score,
        rsi=rsi,
        reasons=reasons,
    )
