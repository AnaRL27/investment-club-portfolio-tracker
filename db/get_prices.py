"""Downloads real daily closing prices from Yahoo Finance into db/data/closing_prices.csv.

Run with: uv run python db/get_prices.py
Run it again whenever you want newer prices, then run make_data.py and build.py.
"""

import csv
import os
from datetime import date, datetime, timezone

import requests

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(SCRIPT_DIR, "data")

START = date(2025, 11, 8)
TODAY = date.today()

# asset_id in our database -> the symbol Yahoo Finance uses for it.
# Northstar Media (asset_id 12) is a made-up company, so Yahoo has no prices for it.
YAHOO_SYMBOLS = {
    1: "AAPL",
    2: "MSFT",
    3: "AMZN",
    4: "GOOGL",
    5: "TSLA",
    6: "JPM",
    7: "XOM",
    8: "SPY",
    9: "QQQ",
    10: "BTC-USD",
    11: "ETH-USD",
}


def to_unix_seconds(day):
    # Yahoo wants dates as seconds since 1 January 1970, in UTC.
    return int(datetime(day.year, day.month, day.day, tzinfo=timezone.utc).timestamp())


def download_closes(symbol, start, end):
    """Returns a list of (date, close) for one symbol, from Yahoo's chart endpoint."""
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
    params = {
        "period1": to_unix_seconds(start),
        "period2": to_unix_seconds(end),
        "interval": "1d",
    }
    # Yahoo refuses requests that do not look like they come from a browser.
    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(url, params=params, headers=headers, timeout=30)
    response.raise_for_status()

    result = response.json()["chart"]["result"][0]
    timestamps = result["timestamp"]
    closes = result["indicators"]["quote"][0]["close"]

    rows = []
    skipped = 0
    for i in range(len(timestamps)):
        day = datetime.fromtimestamp(timestamps[i], tz=timezone.utc).date()
        close = closes[i]
        # Yahoo sometimes has a day with no close, and today's bar is not finished yet.
        if close is None or day >= end:
            skipped += 1
            continue
        rows.append((day, round(close, 2)))
    return rows, skipped


def save_closing_prices():
    all_rows = []
    for asset_id, symbol in YAHOO_SYMBOLS.items():
        rows, skipped = download_closes(symbol, START, TODAY)
        print(f"{symbol}: {len(rows)} days, skipped {skipped}")
        for day, close in rows:
            all_rows.append([asset_id, day, close])

    path = os.path.join(DATA_DIR, "closing_prices.csv")
    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["asset_id", "price_date", "close_price"])
        for row in all_rows:
            writer.writerow(row)
    print(f"wrote {len(all_rows)} rows to closing_prices.csv")


if __name__ == "__main__":
    save_closing_prices()
