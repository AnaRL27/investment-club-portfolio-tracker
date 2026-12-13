"""Checks one number the app shows: a portfolio's value today.

It computes the value again with plain Python loops, straight from the CSV files,
and compares it with the total the app's SQL query gives.
Run with: uv run python check_numbers.py
"""

import csv

PORTFOLIO_ID = 1  # Tech Bets (Ana Rivera)

# 1. Units held of each asset: add the buys, subtract the sells.
units_held = {}
with open("db/data/trades.csv", newline="") as f:
    for row in csv.DictReader(f):
        if int(row["portfolio_id"]) != PORTFOLIO_ID:
            continue
        asset_id = int(row["asset_id"])
        quantity = float(row["quantity"])
        if row["side"] == "sell":
            quantity = -quantity
        units_held[asset_id] = units_held.get(asset_id, 0) + quantity

# 2. The latest closing price of each asset (ISO dates compare correctly as text).
latest_date = {}
latest_price = {}
with open("db/data/closing_prices.csv", newline="") as f:
    for row in csv.DictReader(f):
        asset_id = int(row["asset_id"])
        if asset_id not in latest_date or row["price_date"] > latest_date[asset_id]:
            latest_date[asset_id] = row["price_date"]
            latest_price[asset_id] = float(row["close_price"])

# 3. Value today = units held x latest price, for every asset still held.
python_value = 0
for asset_id in units_held:
    if units_held[asset_id] > 0:
        python_value = python_value + units_held[asset_id] * latest_price[asset_id]
python_value = round(python_value, 2)

# 4. The same number from the app itself: run app.py and read the total it shows.
# The app opens on the first portfolio, Tech Bets, so this is the number on its screen.
from app import app

_, app_names = app.run()
sql_value = app_names["total_value"]

print(f"Value today, Python loop: ${python_value:,.2f}")
print(f"Value today, app (SQL):  ${sql_value:,.2f}")
if abs(python_value - sql_value) < 0.01:
    print("They agree.")
else:
    print("They DO NOT agree.")
