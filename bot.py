"""Crypto Signal Bot - fetches market data via CCXT and prints BUY/SELL/HOLD signals."""

import argparse
import csv
import logging
import os
import time
from datetime import datetime, timezone

import ccxt
import pandas as pd
from rich.console import Console
from rich.table import Table

import config
from indicators import add_indicators
from strategy import SignalResult, evaluate_signal

console = Console()


def setup_logging(log_file: str) -> None:
    logging.basicConfig(
        filename=log_file,
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )


def append_csv(csv_file: str, timestamp: str, result: SignalResult) -> None:
    file_exists = os.path.isfile(csv_file)
    with open(csv_file, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["timestamp", "symbol", "price", "action", "score", "rsi", "reasons"])
        writer.writerow([
            timestamp,
            result.symbol,
            f"{result.price:.4f}",
            result.action,
            result.score,
            f"{result.rsi:.2f}",
            "; ".join(result.reasons),
        ])


def fetch_ohlcv(exchange: ccxt.Exchange, symbol: str, timeframe: str, limit: int) -> pd.DataFrame:
    ohlcv = exchange.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
    df = pd.DataFrame(ohlcv, columns=["timestamp", "open", "high", "low", "close", "volume"])
    df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms", utc=True)
    return df


def make_sparkline(prices: list[float]) -> str:
    """Render a compact Unicode sparkline chart for recent closing prices."""
    if not prices:
        return ""
    blocks = "▁▂▃▄▅▆▇█"
    lo, hi = min(prices), max(prices)
    span = hi - lo if hi != lo else 1e-9
    chars = [blocks[min(7, int(((p - lo) / span) * 7))] for p in prices]
    color = "green" if prices[-1] >= prices[0] else "red"
    return f"[{color}]{''.join(chars)}[/{color}]"


def render_table(exchange_id: str, timeframe: str, results: list[SignalResult]) -> None:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    table = Table(title=f"Day-Trading Signal Bot ({exchange_id.upper()} | {timeframe}) - {now}")
    table.add_column("Symbol", style="cyan", no_wrap=True)
    table.add_column("Price", justify="right", style="white")
    table.add_column("24-Candle Chart", no_wrap=True)
    table.add_column("Signal", justify="center", style="bold")
    table.add_column("Conf %", justify="right")
    table.add_column("TP / SL", justify="right")
    table.add_column("Hold / Exit Guidance", style="dim")

    for res in results:
        if res.action == "BUY":
            action_str = "[bold green]BUY[/bold green]"
        elif res.action == "SELL":
            action_str = "[bold red]SELL[/bold red]"
        else:
            action_str = "[yellow]HOLD[/yellow]"

        if res.take_profit is not None and res.stop_loss is not None:
            fmt = ",.4f" if res.price < 10 else ",.2f"
            tp_sl_str = f"[green]${res.take_profit:{fmt}}[/green] / [red]${res.stop_loss:{fmt}}[/red]"
        else:
            tp_sl_str = "-"

        table.add_row(
            res.symbol,
            f"${res.price:,.4f}" if res.price < 10 else f"${res.price:,.2f}",
            make_sparkline(res.closes),
            action_str,
            f"{res.confidence}%",
            tp_sl_str,
            res.hold_guidance,
        )

    console.print(table)


def run_scan(exchange: ccxt.Exchange, symbols: list[str], timeframe: str) -> None:
    results: list[SignalResult] = []
    timestamp = datetime.now(timezone.utc).isoformat()

    for symbol in symbols:
        try:
            df = fetch_ohlcv(exchange, symbol, timeframe, config.CANDLE_LIMIT)
            df = add_indicators(df, config)

            htf_df = fetch_ohlcv(exchange, symbol, config.HIGHER_TIMEFRAME, config.CANDLE_LIMIT)
            htf_df = add_indicators(htf_df, config)

            res = evaluate_signal(symbol, df, config, htf_df=htf_df)
            results.append(res)

            if res.action in ("BUY", "SELL"):
                msg = f"{res.action} {res.symbol} @ {res.price:.4f} (score={res.score:+d}, rsi={res.rsi:.1f}) - {', '.join(res.reasons)}"
                logging.info(msg)
                append_csv(config.CSV_FILE, timestamp, res)
        except Exception as exc:
            console.print(f"[red]Error fetching {symbol}: {exc}[/red]")
            logging.error("Error fetching %s: %s", symbol, exc)

    if results:
        render_table(exchange.id, timeframe, results)


def main() -> None:
    parser = argparse.ArgumentParser(description="Crypto Signal Bot (Signal-Only)")
    parser.add_argument("--exchange", default=config.EXCHANGE_ID, help="CCXT exchange ID (e.g. binance, coinbase, kraken)")
    parser.add_argument("--timeframe", default=config.TIMEFRAME, help="Candle timeframe (e.g. 15m, 1h, 4h)")
    parser.add_argument("--symbols", nargs="+", default=config.SYMBOLS, help="Trading pairs (e.g. BTC/USDT ETH/USDT)")
    parser.add_argument("--once", action="store_true", help="Run a single scan and exit")
    args = parser.parse_args()

    setup_logging(config.LOG_FILE)
    exchange_cls = getattr(ccxt, args.exchange)
    exchange = exchange_cls({"enableRateLimit": True})

    console.print(f"[bold green]Starting Crypto Signal Bot[/bold green] on [cyan]{args.exchange}[/cyan] ({args.timeframe})...")

    if args.once:
        run_scan(exchange, args.symbols, args.timeframe)
        return

    try:
        while True:
            run_scan(exchange, args.symbols, args.timeframe)
            console.print(f"[dim]Next scan in {config.POLL_INTERVAL_SECONDS}s... (Ctrl+C to stop)[/dim]\n")
            time.sleep(config.POLL_INTERVAL_SECONDS)
    except KeyboardInterrupt:
        console.print("\n[yellow]Bot stopped by user.[/yellow]")


if __name__ == "__main__":
    main()
