import marimo

__generated_with = "0.25.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import os

    import altair as alt
    import duckdb
    import marimo as mo
    import requests
    from dotenv import load_dotenv

    # On my computer the key comes from .env; on Render it comes from the service's settings.
    _found_env_file = load_dotenv()
    return alt, duckdb, mo, os, requests


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Investment Club Portfolio Tracker

    Pick a Babson Investment Club paper portfolio to see what it holds today, what it is worth at the latest real market prices, and whether each holding is up or down. Then ask a question about it in plain English.

    *The members, portfolios and trades are practice data. The prices are real daily closing prices from Yahoo Finance.*
    """)
    return


@app.cell
def _(duckdb, mo):
    DATABASE = mo.notebook_dir() / "db" / "database.duckdb"

    def ask(sql, params=None):
        """Runs one query on the database, read-only, and returns the rows as a polars table."""
        with duckdb.connect(DATABASE, read_only=True) as con:
            return con.execute(sql, params or []).pl()

    return (ask,)


@app.cell
def _(ask, mo):
    # The dropdown lists every portfolio with its owner's name (a join of portfolios and members).
    _portfolios = ask("""
        SELECT p.portfolio_id, p.name, m.first_name, m.last_name
        FROM portfolios p
        JOIN members m ON m.member_id = p.member_id
        ORDER BY p.portfolio_id
    """)

    portfolio_options = {}
    for _row in _portfolios.iter_rows(named=True):
        _label = f"{_row['name']} ({_row['first_name']} {_row['last_name']})"
        portfolio_options[_label] = _row["portfolio_id"]

    portfolio_picker = mo.ui.dropdown(
        options=portfolio_options,
        value=list(portfolio_options.keys())[0],
        label="Portfolio",
    )
    portfolio_picker
    return (portfolio_picker,)


@app.cell
def _(ask):
    # The join, written once and used by both queries below.
    PER_ASSET_SQL = """
        WITH latest AS (
            -- the most recent day each asset has a real closing price
            SELECT asset_id, max(price_date) AS price_date
            FROM closing_prices
            GROUP BY asset_id
        ),
        per_asset AS (
            SELECT
                a.name AS asset,
                a.type,
                sum(CASE WHEN t.side = 'buy' THEN t.quantity ELSE -t.quantity END) AS units_held,
                -- average cost of one unit: everything paid for the buys, fees included,
                -- divided by the number of units bought
                sum(CASE WHEN t.side = 'buy' THEN t.quantity * t.price + t.fee ELSE 0 END)
                    / sum(CASE WHEN t.side = 'buy' THEN t.quantity ELSE 0 END) AS avg_cost,
                cp.close_price AS latest_price,
                cp.price_date AS price_date
            FROM trades t
            JOIN assets a ON a.asset_id = t.asset_id
            JOIN latest l ON l.asset_id = t.asset_id
            JOIN closing_prices cp ON cp.asset_id = l.asset_id AND cp.price_date = l.price_date
            WHERE t.portfolio_id = ?
            GROUP BY a.name, a.type, cp.close_price, cp.price_date
            HAVING sum(CASE WHEN t.side = 'buy' THEN t.quantity ELSE -t.quantity END) > 0
        )
    """

    # One row per asset, rounded for display.
    HOLDINGS_SQL = PER_ASSET_SQL + """
        SELECT
            asset,
            type,
            round(units_held, 4) AS units_held,
            round(avg_cost, 2) AS avg_cost,
            latest_price,
            price_date,
            round(units_held * latest_price, 2) AS market_value,
            round(units_held * avg_cost, 2) AS cost,
            round(units_held * (latest_price - avg_cost), 2) AS gain_loss,
            round(100 * (latest_price - avg_cost) / avg_cost, 1) AS gain_loss_pct
        FROM per_asset
        ORDER BY market_value DESC
    """

    # The portfolio's totals, summed before rounding (summing the rounded rows can be off by a cent).
    TOTALS_SQL = PER_ASSET_SQL + """
        SELECT
            round(sum(units_held * latest_price), 2) AS total_value,
            round(sum(units_held * avg_cost), 2) AS total_cost
        FROM per_asset
    """

    def get_holdings(portfolio_id):
        """What one portfolio holds now, valued at each asset's latest real closing price."""
        return ask(HOLDINGS_SQL, [portfolio_id])

    def get_totals(portfolio_id):
        """The portfolio's value today and what it cost, as one row."""
        return ask(TOTALS_SQL, [portfolio_id]).row(0, named=True)

    return get_holdings, get_totals


@app.cell
def _(get_holdings, get_totals, portfolio_picker):
    holdings = get_holdings(portfolio_picker.value)
    totals = get_totals(portfolio_picker.value)
    return holdings, totals


@app.cell
def _(holdings, mo, totals):
    total_value = totals["total_value"]
    total_cost = totals["total_cost"]
    total_gain = round(total_value - total_cost, 2)

    mo.hstack(
        [
            mo.stat(f"${total_value:,.2f}", label="Value today"),
            mo.stat(f"${total_cost:,.2f}", label="What it cost"),
            mo.stat(
                f"${total_gain:,.2f}",
                label="Gain or loss",
                direction="increase" if total_gain >= 0 else "decrease",
            ),
            mo.stat(str(holdings.height), label="Holdings"),
        ],
        justify="start",
    )
    return total_cost, total_gain, total_value


@app.cell
def _(alt, holdings, mo):
    holdings_chart = (
        alt.Chart(holdings)
        .mark_bar()
        .encode(
            x=alt.X("market_value:Q", title="Value today ($)"),
            y=alt.Y("asset:N", sort="-x", title=None),
            color=alt.Color("type:N", title="Type"),
            tooltip=["asset", "units_held", "latest_price", "market_value", "gain_loss", "gain_loss_pct"],
        )
        .properties(title="Portfolio by asset", height=alt.Step(28))
    )

    mo.vstack(
        [
            mo.ui.table(holdings, selection=None),
            holdings_chart,
            mo.md(
                "Value today = units held × the latest real closing price from Yahoo Finance. "
                "Cost = units held × the average price paid per unit, fees included."
            ),
        ]
    )
    return


@app.cell
def _(ask):
    # Going further (my tester's idea): the portfolio's value on every day since its first purchase.
    VALUE_OVER_TIME_SQL = """
        WITH days AS (
            -- every day with a real price, from the portfolio's first trade on
            SELECT DISTINCT price_date AS day
            FROM closing_prices
            WHERE price_date >= (SELECT min(trade_date) FROM trades WHERE portfolio_id = ?)
        ),
        held AS (
            -- units of each asset held at the end of each day: every trade up to that day
            SELECT d.day, t.asset_id,
                sum(CASE WHEN t.side = 'buy' THEN t.quantity ELSE -t.quantity END) AS units
            FROM days d
            JOIN trades t ON t.trade_date <= d.day
            WHERE t.portfolio_id = ?
            GROUP BY d.day, t.asset_id
        )
        SELECT h.day, round(sum(h.units * cp.close_price), 2) AS portfolio_value
        FROM held h
        -- the asset's most recent closing price on or before that day
        -- (stocks have no price on weekends, so Saturday uses Friday's close)
        JOIN closing_prices cp
            ON cp.asset_id = h.asset_id
            AND cp.price_date = (
                SELECT max(price_date) FROM closing_prices
                WHERE asset_id = h.asset_id AND price_date <= h.day
            )
        WHERE h.units > 0
        GROUP BY h.day
        ORDER BY h.day
    """

    def get_value_over_time(portfolio_id):
        """The portfolio's value on each day, from its first purchase to the latest price."""
        return ask(VALUE_OVER_TIME_SQL, [portfolio_id, portfolio_id])

    return (get_value_over_time,)


@app.cell
def _(alt, get_value_over_time, mo, portfolio_picker):
    value_over_time = get_value_over_time(portfolio_picker.value)

    _chart = (
        alt.Chart(value_over_time)
        .mark_line()
        .encode(
            x=alt.X("day:T", title=None),
            y=alt.Y("portfolio_value:Q", title="Portfolio value ($)"),
            tooltip=["day", "portfolio_value"],
        )
        .properties(title="Portfolio value over time", height=240)
    )
    mo.vstack(
        [
            _chart,
            mo.md(
                "Each day: the units held at the end of that day × that day's real closing price. "
                "The line jumps up on a day the portfolio buys more."
            ),
        ]
    )
    return (value_over_time,)


@app.cell
def _(ask):
    # Added after class feedback: a classmate asked "how is the past performance of the portfolio
    # in the past 6 months?" and the AI could not answer, because it only saw today's numbers.
    PAST_PERFORMANCE_SQL = """
        WITH as_of AS (
            -- the day that is ? months before the latest price
            SELECT CAST(max(price_date) - to_months(?) AS DATE) AS day
            FROM closing_prices
        ),
        held AS (
            -- what the portfolio holds today (same rule as the holdings table)
            SELECT asset_id,
                sum(CASE WHEN side = 'buy' THEN quantity ELSE -quantity END) AS units
            FROM trades
            WHERE portfolio_id = ?
            GROUP BY asset_id
            HAVING sum(CASE WHEN side = 'buy' THEN quantity ELSE -quantity END) > 0
        ),
        back_then AS (
            -- each asset's last price on or before that day
            SELECT cp.asset_id, max(cp.price_date) AS price_date
            FROM closing_prices cp
            JOIN as_of ON cp.price_date <= as_of.day
            GROUP BY cp.asset_id
        ),
        latest AS (
            SELECT asset_id, max(price_date) AS price_date
            FROM closing_prices
            GROUP BY asset_id
        )
        SELECT
            (SELECT day FROM as_of) AS since,
            round(sum(h.units * p_then.close_price), 2) AS value_then,
            round(sum(h.units * p_now.close_price), 2) AS value_now
        FROM held h
        JOIN back_then b ON b.asset_id = h.asset_id
        JOIN closing_prices p_then ON p_then.asset_id = b.asset_id AND p_then.price_date = b.price_date
        JOIN latest l ON l.asset_id = h.asset_id
        JOIN closing_prices p_now ON p_now.asset_id = l.asset_id AND p_now.price_date = l.price_date
    """

    def get_past_performance(portfolio_id, months):
        """Today's holdings valued at prices from `months` ago and at today's prices."""
        return ask(PAST_PERFORMANCE_SQL, [months, portfolio_id]).row(0, named=True)

    return (get_past_performance,)


@app.cell
def _(get_past_performance, mo, portfolio_picker, value_over_time):
    past_performance = []
    for _months in [1, 3, 6]:
        _result = get_past_performance(portfolio_picker.value, _months)
        _change = round(_result["value_now"] - _result["value_then"], 2)
        _change_pct = round(100 * _change / _result["value_then"], 1)

        # The portfolio's real value on that day, from the value-over-time query.
        # If the portfolio had not made its first trade yet, there is no row on or before that day.
        _actual_then = "not started yet"
        for _row in value_over_time.iter_rows(named=True):
            if _row["day"] <= _result["since"]:
                _actual_then = f"${_row['portfolio_value']:,.2f}"

        past_performance.append(
            {
                "period": f"last {_months} month" + ("" if _months == 1 else "s"),
                "since": _result["since"],
                "holdings_value_then": _result["value_then"],
                "holdings_value_now": _result["value_now"],
                "change": _change,
                "change_pct": _change_pct,
                "portfolio_value_then": _actual_then,
            }
        )

    mo.vstack(
        [
            mo.md("### Past performance of today's holdings"),
            mo.ui.table(past_performance, selection=None),
            mo.md(
                "How today's holdings would have done if the portfolio had held them for the whole period: "
                "their value at the real closing prices on the start date, against their value today. "
                "*portfolio_value_then* is what the portfolio was actually worth that day, before any later buys or sells."
            ),
        ]
    )
    return (past_performance,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Ask about this portfolio

    An AI model reads the table above and answers in plain English. It only explains these numbers: it does not calculate new ones or recommend trades.
    """)
    return


@app.cell
def _(mo):
    question_box = mo.ui.text_area(
        value="Which holding is worth the most, and is the portfolio up or down overall?",
        label="Your question",
        full_width=True,
    )
    explain_button = mo.ui.run_button(label="Explain")
    mo.vstack([question_box, explain_button])
    return explain_button, question_box


@app.cell
def _(os, requests):
    def explain_portfolio(question, holdings_text, totals_text, performance_text):
        """Sends the user's question and the SQL results to a model on OpenRouter, returns its answer."""
        # .strip() removes spaces or a line break pasted by accident around the key.
        api_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
        if not api_key:
            return "The AI step is off: OPENROUTER_API_KEY is not set."

        instructions = (
            "You help members of a student investment club understand a practice portfolio. "
            "Answer the member's question in 3 to 5 plain-English sentences, using only the numbers "
            "in the table, totals and past performance you are given. For a question about a time period, "
            "use the past-performance line for the closest period and say which period it covers. "
            "Do not do new calculations beyond reading them, "
            "do not make up numbers, and do not recommend buying or selling anything. "
            "If the table cannot answer the question, say so."
        )
        user_message = (
            f"Holdings table:\n{holdings_text}\n\nTotals:\n{totals_text}\n\n"
            f"Past performance of today's holdings:\n{performance_text}\n\nQuestion: {question}"
        )

        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                # The model the class key is for (from the course's LLM notebook).
                "model": "deepseek/deepseek-v4.1-flash-1017",
                "messages": [
                    {"role": "system", "content": instructions},
                    {"role": "user", "content": user_message},
                ],
                "temperature": 0,
                # Explaining a small table needs no "thinking", which would cost extra tokens.
                "reasoning": {"enabled": False},
                "max_tokens": 400,
            },
            timeout=60,
        )
        if response.status_code == 401:
            return "The AI step failed: OpenRouter did not accept the API key (error 401)."
        if response.status_code != 200:
            return f"The AI step failed (error {response.status_code}: {response.text[:200]}). Try again in a minute."
        return response.json()["choices"][0]["message"]["content"]

    return (explain_portfolio,)


@app.cell
def _(
    explain_button,
    explain_portfolio,
    holdings,
    mo,
    past_performance,
    question_box,
    total_cost,
    total_gain,
    total_value,
):
    # The model is only called when the person clicks Explain, not on every change.
    mo.stop(not explain_button.value, mo.md("*Click **Explain** to get an answer.*"))

    _columns = ["asset", "type", "units_held", "latest_price", "market_value", "cost", "gain_loss", "gain_loss_pct"]
    _lines = [", ".join(_columns)]
    for _row in holdings.iter_rows(named=True):
        _values = []
        for _column in _columns:
            _values.append(str(_row[_column]))
        _lines.append(", ".join(_values))
    _holdings_text = "\n".join(_lines)
    _totals_text = f"value today ${total_value}, cost ${total_cost}, gain or loss ${total_gain}"

    _performance_lines = []
    for _row in past_performance:
        _performance_lines.append(
            f"{_row['period']} (since {_row['since']}): today's holdings were worth ${_row['holdings_value_then']} "
            f"then and ${_row['holdings_value_now']} now, a change of ${_row['change']} ({_row['change_pct']}%). "
            f"The portfolio's actual value that day: {_row['portfolio_value_then']}."
        )
    _performance_text = "\n".join(_performance_lines)

    with mo.status.spinner("Asking the model..."):
        _answer = explain_portfolio(question_box.value, _holdings_text, _totals_text, _performance_text)
    # mo.md reads "$...$" as a math formula, which garbles dollar amounts; "\\$" shows a plain $.
    mo.callout(mo.md(_answer.replace("$", "\\$")), kind="info")
    return


if __name__ == "__main__":
    app.run()
