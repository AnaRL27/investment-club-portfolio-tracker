#  Investment Club Portfolio Tracker

## The Plan

**Who will use it.** Members of the Babson Investment Club who want to understand their educational paper portfolios. My husband will try it as someone outside this course.

**What they choose or type, and what they see.** They choose a sample portfolio and can ask a question such as “Which holding is worth the most?” They see a table of holdings, estimated current values and gains or losses, plus a chart showing the portfolio by asset.

**Real data.** The `closing_prices` table will hold actual historical prices for the assets in the sample portfolios. My Python script will download the prices from [Yahoo Finance](https://finance.yahoo.com/quote/AAPL/history/). The sample members, portfolios and trades are fictional.

**Tables and how they connect.** The product uses `portfolios`, `trades`, `assets` and `closing_prices`. A SQL query joins a portfolio’s trades to its assets and their latest prices to calculate the value of its holdings.

**AI step.** A model will explain the SQL results in plain language to help club members understand their portfolio. It will not calculate the numbers or recommend trades.

## Where the data comes from

- `closing_prices` (real): daily closing prices of AAPL, MSFT, AMZN, GOOGL, TSLA, JPM, XOM, SPY, QQQ, BTC-USD and ETH-USD from 2025-11-08 on, downloaded on 2026-12-13 by `db/get_prices.py` from Yahoo Finance's chart endpoint, `https://query1.finance.yahoo.com/v8/finance/chart/<symbol>` (the same prices as [finance.yahoo.com](https://finance.yahoo.com/quote/AAPL/history/)).
- `members`, `portfolios`, `assets`, `asset_tickers` and `trades` (made up): written by `db/make_data.py`. The trades are placed on real trading days, at prices within 1% of the real close. Northstar Media is a made-up company, so it has no prices and no trades.

To refresh the prices: `uv run python db/get_prices.py`, then `uv run python db/make_data.py`, then `uv run python db/build.py`.

## How to use it

1. Open this folder in a terminal.
2. `uv sync`
3. `uv run marimo run <your-notebook>.py`, with the path to your notebook in place of `<your-notebook>.py`, angle brackets included.
