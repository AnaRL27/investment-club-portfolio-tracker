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

**Open it here: https://investment-club-portfolio-tracker.onrender.com** (on the free plan it sleeps when nobody has used it for a while, so the first visit can take up to a minute to wake up).

Pick a portfolio from the dropdown. You see what it is worth today at real market prices, what it cost, and whether each holding is up or down, in a table and a chart. Type a question at the bottom, such as "Which holding lost the most?", and click **Explain** for a plain-English answer.

Walkthrough video: *(link to be added by 12/17)*

To run it on your own computer instead: `uv sync`, then `uv run python db/build.py`, then `uv run marimo run app.py`. The AI step needs `OPENROUTER_API_KEY` in a `.env` file.

## The person who tried it

My husband, who works in Finance, opened the live link and picked a portfolio. He said it worked perfectly. To test what the AI step could do, he asked:

1. **"What's my biggest winner?"** For Tech Bets, the model answered Apple Inc, up 2.7% (a gain of $271.80), with Amazon.com Inc the only other holding up, at 0.5%. I checked both against the table, and they match.
2. **"How can I rebalance my portfolio?"** The model did not recommend any trades. It said the table has no target allocation or rebalancing rules, so it can't say how to rebalance, and described what the portfolio holds instead. That is the behavior I wanted: the AI step explains the numbers and does not give investment advice.

He suggested a line chart of the portfolio's value from its first purchase to today. I built it as my Going further feature.

## How I know these numbers are right

I took the number at the top of the app, **Value today** for Tech Bets (Ana Rivera), and computed it again in [`check_numbers.py`](https://github.com/AnaRL27/investment-club-portfolio-tracker/blob/main/check_numbers.py) with plain Python loops straight from the CSV files: add up the buys and subtract the sells of each asset, find each asset's latest closing price, and multiply. Then it runs the app and compares.

```
$ uv run python check_numbers.py
Value today, Python loop: $121,348.69
Value today, app (SQL):  $121,348.69
They agree.
```

The first time the check was run, they did not agree: Python gave $121,348.69 and the app showed $121,348.68 (see section 6).

## My SQL join and my AI step

**The join** ([`app.py`, the cell with `PER_ASSET_SQL`](https://github.com/AnaRL27/investment-club-portfolio-tracker/blob/main/app.py#L73)). 
My query matches each trade to its asset's name and latest real price, then adds up what the chosen portfolio still owns and what it paid. I checked that all 240 trades were there after the join and none disappeared.

**The AI step** ([`app.py`, `explain_portfolio`](https://github.com/AnaRL27/investment-club-portfolio-tracker/blob/main/app.py#L374)). 
When the person clicks Explain, the app sends their question, the holdings table and the totals to a model (DeepSeek, through OpenRouter), with instructions to answer in a few sentences using only those numbers, without new calculations and without recommending trades. The product needs it because a club member who is not used to reading a table of units, average costs and percentages can ask what they actually want to know ("Am I up or down? What hurt most?") and get an answer in words. Therefore, Yahoo Finance gets the real prices and the AI explains the table.

## The verification question

Following my plan, I had the agent recompute Tech Bets' value in plain Python and compare it with the app. They differed by one cent, $121,348.69 vs $121,348.68, because the app rounded each holding before adding. I approved the fix in commit 9772c3c (https://github.com/AnaRL27/investment-club-portfolio-tracker/commit/9772c3c), then ran check_numbers.py myself to confirm both now say $121,348.69.

I also questioned the value-over-time chart, because the line went up even though most portfolios lost money. When I checked, the dates read correctly from left to right. The line rises because the club kept buying more over time, not because the investments gained value.

## Going further

My tester asked to see how the portfolio's value changed over time, so I added a **Portfolio value over time** line chart under the holdings ([`app.py`, the going-further cells](https://github.com/AnaRL27/investment-club-portfolio-tracker/blob/main/app.py#L195)). For every day from the portfolio's first purchase to the latest price, a SQL query works out how many units of each asset the portfolio held at the end of that day (every trade up to that day), multiplies by that day's real closing price, and adds them up. Stocks have no price on weekends, so a weekend day uses Friday's close. The last point on the line is the same as **Value today** at the top ($121,348.69 for Tech Bets), which is a second check that the numbers agree. The line jumps up on the days the portfolio buys more.



**After class feedback.** In class, a classmate asked the app "how is the past performance of the portfolio in the past 6 months?" and the AI could not answer, because it only received today's numbers (see [`feedback.md`](feedback.md)). I added a **Past performance of today's holdings** table ([`app.py`, the past-performance cells](https://github.com/AnaRL27/investment-club-portfolio-tracker/blob/main/app.py#L262)): for the last 1, 3 and 6 months, a SQL query values today's holdings at the real closing prices on the start date and compares that with their value today. The AI step now receives this table too, so it can answer questions about a time period. I checked the 6-month number in `check_numbers.py` with a plain Python loop: both give $143,178.21 for Tech Bets on 2026-06-12.
