# Crypto Signal Bot

A signal-only cryptocurrency monitoring bot powered by `ccxt`, `pandas`, and `rich`. It fetches live OHLCV market data from 100+ exchanges and generates **BUY**, **SELL**, or **HOLD** signals using multi-indicator confluence (EMA crossovers, EMA 50 trend filter, RSI, MACD, and Bollinger Bands).

## Setup

```bash
cd /home/antigravity/crypto-signal-bot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

Run a single scan:
```bash
python bot.py --once
```

Run continuously (polls every 60 seconds by default):
```bash
python bot.py
```

Override exchange, timeframe, or symbols:
```bash
python bot.py --exchange coinbase --timeframe 15m --symbols BTC/USD ETH/USD SOL/USD --once
```

## Output
- **Terminal**: Displays a live table with price, signal (`BUY`/`SELL`/`HOLD`), confluence score, RSI, and reasons.
- **Logs**: Actionable `BUY` and `SELL` signals are saved to `signals.log` and `signals.csv`.
