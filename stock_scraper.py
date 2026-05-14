#!/usr/bin/env python3
"""
Stock Data Scraper
Fetches real-time stock data from Tencent Finance API.
Supports batch stock codes, exports to CSV, and prints price change alerts.

Usage:
    python stock_scraper.py              # fetch default watchlist
    python stock_scraper.py 002115 000977  # fetch specific stocks
    python stock_scraper.py --export      # save to CSV
"""

import sys
import csv
import argparse
from datetime import datetime
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError

# Default watchlist: [code, name]
DEFAULT_WATCHLIST = [
    ("sz002115", "三维通信"),
    ("sz000977", "浪潮信息"),
    ("sh600111", "北方稀土"),
    ("sh688110", "东芯股份"),
    ("sz002008", "大族激光"),
    ("sh000001", "上证指数"),
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Referer": "https://finance.qq.com",
}


def fetch_stock_data(codes: list[str]) -> list[dict]:
    """
    Fetch real-time data for a list of stock codes.
    API: Tencent Finance qt.gtimg.cn
    Returns a list of dicts with stock info.
    """
    if not codes:
        return []

    query = ",".join(codes)
    url = f"https://qt.gtimg.cn/q={query}"

    try:
        req = Request(url, headers=HEADERS)
        with urlopen(req, timeout=10) as response:
            raw = response.read().decode("gb2312", errors="replace")
    except (URLError, HTTPError) as e:
        print(f"[ERROR] Failed to fetch data: {e}")
        return []

    results = []
    for line in raw.strip().split("\n"):
        line = line.strip()
        if not line or "=\"~" not in line:
            continue

        # Parse: v_sz002115="51~Name~code~price~yd_close~open~vol~..."
        try:
            inner = line.split('="')[1].rstrip('";')
            parts = inner.split("~")
            if len(parts) < 10:
                continue

            code = parts[2]
            name = parts[1]
            price = float(parts[3])
            yd_close = float(parts[4])
            open_price = float(parts[5])
            vol = int(parts[6])  # Volume in shares
            amount = float(parts[37]) if parts[37] else 0  # Amount in 1000s CNY

            change = price - yd_close
            change_pct = (change / yd_close * 100) if yd_close != 0 else 0

            results.append({
                "code": code,
                "name": name,
                "price": price,
                "yd_close": yd_close,
                "open": open_price,
                "change": change,
                "change_pct": change_pct,
                "volume": vol,
                "amount": amount,
                "fetch_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            })
        except (IndexError, ValueError):
            continue

    return results


def print_report(stocks: list[dict]):
    """Print a formatted table of stock data."""
    if not stocks:
        print("No data to display.")
        return

    print(f"\n{'='*60}")
    print(f"  Stock Monitor Report — {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"{'='*60}")
    print(f"{'Name':<10} {'Code':<10} {'Price':>8} {'Chg%':>8} {'Volume':>12}")
    print(f"{'-'*60}")

    for s in stocks:
        flag = "🔴" if s["change_pct"] < -2 else ("🟢" if s["change_pct"] > 2 else "⚪")
        print(
            f"{s['name']:<8} {s['code']:<10} "
            f"{s['price']:>8.2f} {s['change_pct']:>+7.2f}% {flag} "
            f"{s['volume']:>10,}"
        )

    print(f"{'='*60}\n")


def export_to_csv(stocks: list[dict], filename: str = "stock_data.csv"):
    """Export stock data to CSV file."""
    if not stocks:
        print("[WARN] No data to export.")
        return

    fieldnames = ["fetch_time", "code", "name", "price", "yd_close",
                   "change", "change_pct", "open", "volume", "amount"]

    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(stocks)

    print(f"[OK] Data exported to {filename}")


def main():
    parser = argparse.ArgumentParser(description="Stock Data Scraper")
    parser.add_argument("codes", nargs="*", help="Stock codes (e.g. sz002115 sh000001)")
    parser.add_argument("--export", action="store_true", help="Export data to CSV")
    args = parser.parse_args()

    # Use provided codes or default watchlist
    if args.codes:
        codes = args.codes
    else:
        codes = [item[0] for item in DEFAULT_WATCHLIST]

    stocks = fetch_stock_data(codes)
    print_report(stocks)

    if args.export:
        export_to_csv(stocks)


if __name__ == "__main__":
    main()
