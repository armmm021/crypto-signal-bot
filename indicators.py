"""Technical indicators implemented with pandas."""

import pandas as pd


def add_indicators(df: pd.DataFrame, config) -> pd.DataFrame:
    """Compute EMA, RSI, MACD, Bollinger Bands, ADX, and Volume MA on an OHLCV DataFrame."""
    df = df.copy()

    # Exponential Moving Averages
    df["ema_fast"] = df["close"].ewm(span=config.EMA_FAST, adjust=False).mean()
    df["ema_slow"] = df["close"].ewm(span=config.EMA_SLOW, adjust=False).mean()
    df["ema_trend"] = df["close"].ewm(span=config.EMA_TREND, adjust=False).mean()

    # Relative Strength Index (RSI)
    delta = df["close"].diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / config.RSI_PERIOD, min_periods=config.RSI_PERIOD, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / config.RSI_PERIOD, min_periods=config.RSI_PERIOD, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, float("nan"))
    df["rsi"] = 100 - (100 / (1 + rs))

    # MACD
    ema_macd_fast = df["close"].ewm(span=config.MACD_FAST, adjust=False).mean()
    ema_macd_slow = df["close"].ewm(span=config.MACD_SLOW, adjust=False).mean()
    df["macd"] = ema_macd_fast - ema_macd_slow
    df["macd_signal"] = df["macd"].ewm(span=config.MACD_SIGNAL, adjust=False).mean()
    df["macd_hist"] = df["macd"] - df["macd_signal"]

    # Bollinger Bands (20, 2)
    sma_20 = df["close"].rolling(window=20).mean()
    std_20 = df["close"].rolling(window=20).std()
    df["bb_upper"] = sma_20 + 2 * std_20
    df["bb_lower"] = sma_20 - 2 * std_20

    # ADX (Average Directional Index) for trend strength
    high_diff = df["high"].diff()
    low_diff = -df["low"].diff()
    plus_dm = high_diff.where((high_diff > low_diff) & (high_diff > 0), 0.0)
    minus_dm = low_diff.where((low_diff > high_diff) & (low_diff > 0), 0.0)

    tr1 = df["high"] - df["low"]
    tr2 = (df["high"] - df["close"].shift(1)).abs()
    tr3 = (df["low"] - df["close"].shift(1)).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

    atr = tr.ewm(alpha=1 / config.ADX_PERIOD, min_periods=config.ADX_PERIOD, adjust=False).mean()
    df["atr"] = atr
    plus_di = 100 * (plus_dm.ewm(alpha=1 / config.ADX_PERIOD, min_periods=config.ADX_PERIOD, adjust=False).mean() / atr.replace(0, float("nan")))
    minus_di = 100 * (minus_dm.ewm(alpha=1 / config.ADX_PERIOD, min_periods=config.ADX_PERIOD, adjust=False).mean() / atr.replace(0, float("nan")))
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, float("nan"))
    df["adx"] = dx.ewm(alpha=1 / config.ADX_PERIOD, min_periods=config.ADX_PERIOD, adjust=False).mean()

    # Volume Moving Average
    df["volume_ma"] = df["volume"].rolling(window=config.VOLUME_MA_PERIOD).mean()

    return df
