"""Configuration for the Crypto Signal Bot."""

EXCHANGE_ID = "kraken"  # Any CCXT exchange: kraken, coinbase, binance, bybit, okx
SYMBOLS = ["BTC/USD", "ETH/USD", "SOL/USD"]
TIMEFRAME = "1h"  # 1m, 5m, 15m, 1h, 4h, 1d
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

LOG_FILE = "signals.log"
CSV_FILE = "signals.csv"
