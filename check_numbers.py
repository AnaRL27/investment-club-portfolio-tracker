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

# 5. A second number: how today's holdings did over the last 6 months (the past-performance table).
# Value today's units at each asset's last closing price on or before the start date.
start_date = app_names["past_performance"][2]["since"].isoformat()  # the "last 6 months" row
price_then = {}
date_then = {}
with open("db/data/closing_prices.csv", newline="") as f:
    for row in csv.DictReader(f):
        asset_id = int(row["asset_id"])
        if row["price_date"] <= start_date:
            if asset_id not in date_then or row["price_date"] > date_then[asset_id]:
                date_then[asset_id] = row["price_date"]
                price_then[asset_id] = float(row["close_price"])

python_value_then = 0
for asset_id in units_held:
    if units_held[asset_id] > 0:
        python_value_then = python_value_then + units_held[asset_id] * price_then[asset_id]
python_value_then = round(python_value_then, 2)
app_value_then = app_names["past_performance"][2]["holdings_value_then"]

print()
print(f"Today's holdings on {start_date}, Python loop: ${python_value_then:,.2f}")
print(f"Today's holdings on {start_date}, app (SQL):  ${app_value_then:,.2f}")
if abs(python_value_then - app_value_then) < 0.01:
    print("They agree.")
else:
    print("They DO NOT agree.")
