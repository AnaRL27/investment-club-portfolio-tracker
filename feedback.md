# Feedback from class

## The input, my prediction, and what my product showed

- **The input:** with the Tech Bets portfolio selected, a classmate typed into the "Your question" box: *"how is the past performance of the portfolio in the past 6 months?"* and clicked **Explain**.
- **My prediction:** I thought the app would answer using the data behind the "Portfolio value over time" chart, since that chart already shows the portfolio's value on every day since its first purchase.
- **What my product showed:** the AI said it could not answer. Its answer was that the table does not show any time period or past-6-month performance figures, only current holdings, latest prices, cost and total gain or loss since purchase (-$23,412.36), with no timeframe for that figure.
- **Why:** my AI step only sends the model the holdings table and the totals. It does not send the daily values from the value-over-time chart, so the model never sees the history. The feedback is correct: the app has the data, but the AI step can't use it yet.

## The questions I was asked

1. How is the past performance of the portfolio in the past 6 months? (asked through the app, above)
2. Is there a way to predict a portfolio's performance?

## Every "I would want" sentence

This is my classmate's suggestion, in my words:

- I would want the AI to answer questions about past performance over a time period, such as the last 6 months, using the value-over-time data the app already has.

## What I would change

To do this, I would also send the model the portfolio's value at a few points in time (for example, 1, 3 and 6 months ago) from the value-over-time query. Predicting future performance is a bigger step: the app only has past prices, and the AI step is meant to explain numbers, not to forecast or give investment advice.
