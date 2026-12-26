"""Multi-indicator, multi-timeframe confluence strategy for high-conviction BUY / SELL / HOLD signals."""

from dataclasses import dataclass
from typing import List, Optional
import pandas as pd


@dataclass
class SignalResult:
    symbol: str
    price: float
    action: str  # "BUY", "SELL", "HOLD"
    score: int  # Positive = bullish, Negative = bearish
    confidence: int  # 0-95%
    rsi: float
    adx: float
    stop_loss: Optional[float]
    take_profit: Optional[float]
    hold_guidance: str
    closes: List[float]
    reasons: List[str]


def evaluate_signal(
    symbol: str,
    df: pd.DataFrame,
    config,
    htf_df: Optional[pd.DataFrame] = None,
) -> SignalResult:
    """Evaluate the latest candle with ADX, volume, and higher-timeframe confirmation."""
    if len(df) < 2:
        last = df.iloc[-1]
        return SignalResult(
            symbol,
            float(last["close"]),
            "HOLD",
            0,
            0,
            float(last.get("rsi", 50.0)),
            float(last.get("adx", 0.0)),
            ["Insufficient data"],
        )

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
        reasons.append(f"Bullish EMA ({config.EMA_FAST} > {config.EMA_SLOW})")
    else:
        score -= 1
        reasons.append(f"Bearish EMA ({config.EMA_FAST} < {config.EMA_SLOW})")

    # 2. Price vs Trend EMA (50)
    if curr["close"] > curr["ema_trend"]:
        score += 1
        reasons.append(f"Price > EMA {config.EMA_TREND}")
    else:
        score -= 1
        reasons.append(f"Price < EMA {config.EMA_TREND}")

    # 3. RSI Momentum
    rsi = float(curr["rsi"]) if pd.notna(curr["rsi"]) else 50.0
    if rsi <= config.RSI_OVERSOLD:
        score += 2
        reasons.append(f"RSI oversold ({rsi:.1f})")
    elif rsi >= config.RSI_OVERBOUGHT:
        score -= 2
        reasons.append(f"RSI overbought ({rsi:.1f})")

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
        reasons.append("At lower Bollinger Band")
    elif pd.notna(curr["bb_upper"]) and curr["close"] >= curr["bb_upper"]:
        score -= 1
        reasons.append("At upper Bollinger Band")

    # 6. ADX Trend Strength Filter
    adx = float(curr["adx"]) if pd.notna(curr["adx"]) else 0.0
    weak_trend = adx < config.ADX_MIN_TREND
    if weak_trend:
        reasons.append(f"Weak trend (ADX {adx:.1f} < {config.ADX_MIN_TREND})")

    # 7. Volume Confirmation
    vol_ok = True
    if pd.notna(curr["volume_ma"]) and curr["volume_ma"] > 0:
        if curr["volume"] < curr["volume_ma"]:
            vol_ok = False
            reasons.append("Low volume (< 20-MA)")
        else:
            reasons.append("Volume confirmed")

    # 8. Higher Timeframe (HTF) Trend Alignment
    htf_bullish = None
    if htf_df is not None and len(htf_df) > 0:
        htf_last = htf_df.iloc[-1]
        htf_bullish = bool(htf_last["close"] > htf_last["ema_trend"])
        reasons.append(f"{config.HIGHER_TIMEFRAME} {'uptrend' if htf_bullish else 'downtrend'}")

    # Final High-Conviction Decision
    threshold = getattr(config, "MIN_SCORE_THRESHOLD", 4)
    action = "HOLD"

    if not weak_trend and vol_ok:
        if score >= threshold and (htf_bullish is None or htf_bullish):
            action = "BUY"
        elif score <= -threshold and (htf_bullish is None or not htf_bullish):
            action = "SELL"

    confidence = min(95, max(10, int((abs(score) / 7.0) * 100))) if action != "HOLD" else int((abs(score) / 7.0) * 50)

    atr = float(curr["atr"]) if pd.notna(curr.get("atr")) else float(curr["close"]) * 0.01
    price = float(curr["close"])
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None

    if action == "BUY":
        stop_loss = price - (1.5 * atr)
        take_profit = price + (3.0 * atr)
        hold_guidance = "Hold until TP hit, SL hit, or signal flips SELL"
    elif action == "SELL":
        stop_loss = price + (1.5 * atr)
        take_profit = price - (3.0 * atr)
        hold_guidance = "Exit long / Short until TP, SL, or BUY"
    else:
        hold_guidance = "Wait for high-conviction setup"

    closes = [float(x) for x in df["close"].tail(24).tolist()]

    return SignalResult(
        symbol=symbol,
        price=price,
        action=action,
        score=score,
        confidence=confidence,
        rsi=rsi,
        adx=adx,
        stop_loss=stop_loss,
        take_profit=take_profit,
        hold_guidance=hold_guidance,
        closes=closes,
        reasons=reasons,
    )
