"""Configuration for the Crypto Signal Bot."""

EXCHANGE_ID = "kraken"  # Any CCXT exchange: kraken, coinbase, binance, bybit, okx
SYMBOLS = ["BTC/USD", "ETH/USD", "SOL/USD"]
TIMEFRAME = "15m"  # Day-trading timeframe (1m, 5m, 15m, 1h, 4h, 1d)
HIGHER_TIMEFRAME = "1h"  # Higher timeframe for trend confirmation
CANDLE_LIMIT = 100
POLL_INTERVAL_SECONDS = 60

# Strategy parameters
EMA_FAST = 9
EMA_SLOW = 21
EMA_TREND = 50
RSI_PERIOD = 14
RSI_OVERSOLD = 35
RSI_OVERBOUGHT = 65
MACD_FAST = 12
MACD_SLOW = 26
MACD_SIGNAL = 9
ADX_PERIOD = 14
ADX_MIN_TREND = 20.0  # Minimum ADX to avoid choppy/sideways markets
VOLUME_MA_PERIOD = 20
MIN_SCORE_THRESHOLD = 4  # High-conviction threshold (out of max ~7)

LOG_FILE = "signals.log"
CSV_FILE = "signals.csv"
