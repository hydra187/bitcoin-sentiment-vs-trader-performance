from pathlib import Path

import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "outputs"
REPORT_PATH = BASE_DIR / "report.md"


SENTIMENT_ORDER = [
    "Extreme Fear",
    "Fear",
    "Neutral",
    "Greed",
    "Extreme Greed",
]


def money(value: float) -> str:
    return f"${value:,.2f}"


def pct(value: float) -> str:
    return f"{100 * value:.1f}%"


def read_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    trades = pd.read_csv(DATA_DIR / "historical_data.csv")
    sentiment = pd.read_csv(DATA_DIR / "fear_greed_index.csv")

    trades["trade_time_ist"] = pd.to_datetime(
        trades["Timestamp IST"], format="%d-%m-%Y %H:%M", errors="coerce"
    )
    trades["date"] = trades["trade_time_ist"].dt.normalize()

    sentiment["date"] = pd.to_datetime(sentiment["date"], errors="coerce")
    sentiment = sentiment.rename(
        columns={"value": "sentiment_value", "classification": "sentiment"}
    )
    sentiment["sentiment"] = pd.Categorical(
        sentiment["sentiment"], categories=SENTIMENT_ORDER, ordered=True
    )
    sentiment = sentiment.sort_values("date")
    sentiment["sentiment_value_lag1"] = sentiment["sentiment_value"].shift(1)
    sentiment["sentiment_lag1"] = sentiment["sentiment"].shift(1)
    sentiment["sentiment_change_1d"] = sentiment["sentiment_value"].diff()

    return trades, sentiment


def enrich_trades(trades: pd.DataFrame, sentiment: pd.DataFrame) -> pd.DataFrame:
    merged = trades.merge(
        sentiment[
            [
                "date",
                "sentiment_value",
                "sentiment",
                "sentiment_value_lag1",
                "sentiment_lag1",
                "sentiment_change_1d",
            ]
        ],
        on="date",
        how="left",
    )

    merged["closed_trade"] = merged["Closed PnL"].ne(0)
    merged["net_pnl"] = merged["Closed PnL"] - merged["Fee"]
    merged["won"] = merged["Closed PnL"].gt(0)
    merged["lost"] = merged["Closed PnL"].lt(0)
    merged["date_str"] = merged["date"].dt.strftime("%Y-%m-%d")
    merged["hour"] = merged["trade_time_ist"].dt.hour
    merged["direction_group"] = np.select(
        [
            merged["Direction"].str.contains("Long", case=False, na=False),
            merged["Direction"].str.contains("Short", case=False, na=False),
        ],
        ["Long", "Short"],
        default="Other",
    )

    return merged


def perf_summary(df: pd.DataFrame, group_cols: list[str]) -> pd.DataFrame:
    grouped = df.groupby(group_cols, observed=True, dropna=False)
    summary = grouped.agg(
        rows=("Closed PnL", "size"),
        active_days=("date", "nunique"),
        accounts=("Account", "nunique"),
        coins=("Coin", "nunique"),
        volume_usd=("Size USD", "sum"),
        gross_pnl=("Closed PnL", "sum"),
        fees=("Fee", "sum"),
        net_pnl=("net_pnl", "sum"),
        avg_pnl_per_row=("Closed PnL", "mean"),
        median_pnl_per_row=("Closed PnL", "median"),
        win_rate=("won", "mean"),
        loss_rate=("lost", "mean"),
        closed_rows=("closed_trade", "sum"),
    ).reset_index()
    summary["closed_wins"] = (
        df[df["Closed PnL"] > 0]
        .groupby(group_cols, observed=True, dropna=False)["Closed PnL"]
        .size()
        .reindex(
            pd.MultiIndex.from_frame(summary[group_cols])
            if len(group_cols) > 1
            else summary[group_cols[0]],
            fill_value=0,
        )
        .to_numpy()
    )

    wins = (
        df[df["Closed PnL"] > 0]
        .groupby(group_cols, observed=True, dropna=False)["Closed PnL"]
        .sum()
        .rename("winning_pnl")
    )
    losses = (
        df[df["Closed PnL"] < 0]
        .groupby(group_cols, observed=True, dropna=False)["Closed PnL"]
        .sum()
        .abs()
        .rename("losing_pnl_abs")
    )
    summary = summary.merge(wins, on=group_cols, how="left").merge(
        losses, on=group_cols, how="left"
    )
    summary["winning_pnl"] = summary["winning_pnl"].fillna(0)
    summary["losing_pnl_abs"] = summary["losing_pnl_abs"].fillna(0)
    summary["profit_factor"] = np.where(
        summary["losing_pnl_abs"] > 0,
        summary["winning_pnl"] / summary["losing_pnl_abs"],
        np.nan,
    )
    summary["roi_on_volume"] = np.where(
        summary["volume_usd"] > 0, summary["net_pnl"] / summary["volume_usd"], np.nan
    )
    summary["closed_row_share"] = summary["closed_rows"] / summary["rows"]
    summary["closed_win_rate"] = np.where(
        summary["closed_rows"] > 0, summary["closed_wins"] / summary["closed_rows"], np.nan
    )
    return summary


def sort_by_sentiment(df: pd.DataFrame, extra_cols=None) -> pd.DataFrame:
    rank = {sentiment: index for index, sentiment in enumerate(SENTIMENT_ORDER)}
    sorted_df = df.assign(_sentiment_rank=df["sentiment"].map(rank))
    sort_cols = ["_sentiment_rank", *(extra_cols or [])]
    sorted_df = sorted_df.sort_values(sort_cols).drop(columns="_sentiment_rank")
    return sorted_df


def daily_summary(df: pd.DataFrame) -> pd.DataFrame:
    daily = perf_summary(df, ["date", "date_str", "sentiment", "sentiment_value"])
    daily = daily.sort_values("date")
    daily["pnl_next_day"] = daily["gross_pnl"].shift(-1)
    daily["pnl_prev_day"] = daily["gross_pnl"].shift(1)
    return daily


def account_sentiment_matrix(df: pd.DataFrame) -> pd.DataFrame:
    account = perf_summary(df, ["Account", "sentiment"])
    pivot = account.pivot(index="Account", columns="sentiment", values="net_pnl").fillna(0)
    pivot["total_net_pnl"] = pivot.sum(axis=1)
    pivot["best_sentiment"] = pivot[SENTIMENT_ORDER].idxmax(axis=1)
    pivot["worst_sentiment"] = pivot[SENTIMENT_ORDER].idxmin(axis=1)
    pivot["sentiment_spread"] = pivot[SENTIMENT_ORDER].max(axis=1) - pivot[
        SENTIMENT_ORDER
    ].min(axis=1)
    pivot = pivot.sort_values("total_net_pnl", ascending=False).reset_index()
    return pivot


def markdown_table(df: pd.DataFrame, columns: list[str], max_rows: int = 10) -> str:
    visible = df.loc[:, columns].head(max_rows).astype(object).copy()
    visible = visible.where(pd.notna(visible), "")
    headers = [str(column) for column in visible.columns]
    rows = [[str(value) for value in row] for row in visible.to_numpy()]

    def clean(value: str) -> str:
        return value.replace("|", "\\|")

    header_line = "| " + " | ".join(clean(value) for value in headers) + " |"
    separator = "| " + " | ".join("---" for _ in headers) + " |"
    body = ["| " + " | ".join(clean(value) for value in row) + " |" for row in rows]
    return "\n".join([header_line, separator, *body])


def build_report(
    trades: pd.DataFrame,
    sentiment: pd.DataFrame,
    merged: pd.DataFrame,
    by_sentiment: pd.DataFrame,
    by_direction: pd.DataFrame,
    daily: pd.DataFrame,
    accounts: pd.DataFrame,
    top_accounts: pd.DataFrame,
) -> str:
    sentiment_report = by_sentiment.copy()
    for col in ["volume_usd", "gross_pnl", "fees", "net_pnl", "avg_pnl_per_row"]:
        sentiment_report[col] = sentiment_report[col].map(money)
    for col in ["win_rate", "closed_win_rate", "roi_on_volume", "closed_row_share"]:
        sentiment_report[col] = sentiment_report[col].map(pct)
    sentiment_report["profit_factor"] = sentiment_report["profit_factor"].map(
        lambda x: f"{x:.2f}" if pd.notna(x) else "n/a"
    )

    direction_report = by_direction.copy()
    for col in ["volume_usd", "gross_pnl", "fees", "net_pnl", "avg_pnl_per_row"]:
        direction_report[col] = direction_report[col].map(money)
    for col in ["win_rate", "closed_win_rate", "roi_on_volume"]:
        direction_report[col] = direction_report[col].map(pct)
    direction_report["profit_factor"] = direction_report["profit_factor"].map(
        lambda x: f"{x:.2f}" if pd.notna(x) else "n/a"
    )

    account_report = top_accounts.copy()
    money_cols = [
        "Extreme Fear",
        "Fear",
        "Neutral",
        "Greed",
        "Extreme Greed",
        "total_net_pnl",
        "sentiment_spread",
    ]
    for col in money_cols:
        account_report[col] = account_report[col].map(money)

    corr_same_day = daily["sentiment_value"].corr(daily["gross_pnl"])
    corr_lag = merged[["sentiment_value_lag1", "Closed PnL"]].corr().iloc[0, 1]
    best_sentiment = by_sentiment.sort_values("net_pnl", ascending=False).iloc[0]
    worst_sentiment = by_sentiment.sort_values("net_pnl", ascending=True).iloc[0]
    best_roi = by_sentiment.sort_values("roi_on_volume", ascending=False).iloc[0]
    pnl_positive = merged["Closed PnL"].gt(0).sum()
    pnl_negative = merged["Closed PnL"].lt(0).sum()
    pnl_zero = merged["Closed PnL"].eq(0).sum()

    top_days = daily.sort_values("gross_pnl", ascending=False).head(5).copy()
    worst_days = daily.sort_values("gross_pnl", ascending=True).head(5).copy()
    for table in [top_days, worst_days]:
        table["gross_pnl"] = table["gross_pnl"].map(money)
        table["volume_usd"] = table["volume_usd"].map(money)

    return f"""# Trader Performance vs Bitcoin Market Sentiment

## Executive Summary

This analysis joins Hyperliquid trade history to the daily Bitcoin Fear & Greed Index using the IST trade date. The data covers **{len(trades):,} trade rows**, **{trades['Account'].nunique():,} accounts**, **{trades['Coin'].nunique():,} instruments**, and **{merged['date'].nunique():,} trading days** from **{merged['date'].min().date()}** to **{merged['date'].max().date()}**.

Key takeaways:

- **{best_sentiment['sentiment']}** produced the highest total net PnL at **{money(best_sentiment['net_pnl'])}**, while **{worst_sentiment['sentiment']}** was weakest at **{money(worst_sentiment['net_pnl'])}**.
- On capital efficiency, **{best_roi['sentiment']}** had the best net PnL per traded dollar at **{pct(best_roi['roi_on_volume'])}**.
- Same-day sentiment score and daily gross PnL have a weak linear relationship (**correlation {corr_same_day:.3f}**); the trade-level one-day lag correlation is also weak (**{corr_lag:.3f}**). Sentiment is more useful as a regime/context feature than as a standalone signal.
- A large share of rows have zero realized PnL because they are opens or position-management events: **{pnl_zero:,} zero-PnL rows**, **{pnl_positive:,} positive rows**, and **{pnl_negative:,} negative rows**.

## Data Preparation

- Parsed `Timestamp IST` as local trade time and derived a daily join key.
- Standardized the Fear & Greed columns to `sentiment_value` and `sentiment`.
- Joined each trade to same-day sentiment, plus one-day lagged sentiment score/classification.
- Defined `net_pnl = Closed PnL - Fee`, `won = Closed PnL > 0`, and grouped directions into Long, Short, and Other.

Unmatched sentiment rows after the join: **{merged['sentiment'].isna().sum():,}**.

## Performance by Sentiment

{markdown_table(sentiment_report, ['sentiment', 'rows', 'active_days', 'accounts', 'volume_usd', 'gross_pnl', 'fees', 'net_pnl', 'closed_win_rate', 'profit_factor', 'roi_on_volume'])}

Interpretation:

- The market regime changes both trade frequency and payoff. Higher row counts do not automatically translate to higher profitability.
- Profit factor and ROI on volume are better strategy-quality metrics than total PnL alone because they control for loss magnitude and traded notional.
- Fees are material enough to track; strategies with thin gross edges can lose meaningful performance after costs.

## Direction and Sentiment

{markdown_table(direction_report, ['sentiment', 'direction_group', 'rows', 'volume_usd', 'net_pnl', 'closed_win_rate', 'profit_factor', 'roi_on_volume'], 15)}

Interpretation:

- Long/short performance should be conditioned on sentiment regime. The same directional behavior can have very different payoff profiles across Fear, Neutral, and Greed regimes.
- Rows classified as `Other` include spot-like events and transitions; they are useful operationally but should not be overinterpreted as directional strategy evidence.

## Account-Level Patterns

Top accounts by net PnL, split by sentiment:

{markdown_table(account_report, ['Account', 'Extreme Fear', 'Fear', 'Neutral', 'Greed', 'Extreme Greed', 'total_net_pnl', 'best_sentiment', 'worst_sentiment'], 10)}

Interpretation:

- The best accounts are not uniformly good across every regime. The `best_sentiment` and `worst_sentiment` columns show where trader behavior appears most regime-sensitive.
- A practical allocation rule would up-weight accounts during their historically strongest sentiment regimes and reduce exposure during their weakest ones.

## Best and Worst Trading Days

Best days by gross PnL:

{markdown_table(top_days, ['date_str', 'sentiment', 'sentiment_value', 'rows', 'accounts', 'volume_usd', 'gross_pnl'], 5)}

Worst days by gross PnL:

{markdown_table(worst_days, ['date_str', 'sentiment', 'sentiment_value', 'rows', 'accounts', 'volume_usd', 'gross_pnl'], 5)}

## Strategy Recommendations

1. Use sentiment as a **regime filter**, not a direct buy/sell trigger. The weak same-day correlation means sentiment alone is insufficient, but regime-specific profitability differences are actionable.
2. Build account-specific routing rules: allocate more capital to accounts in their profitable regimes and cap accounts that historically lose in the current sentiment bucket.
3. Track net PnL after fees and ROI on volume. Total PnL can be dominated by size; ROI and profit factor better reveal repeatable edge.
4. Separate opening/closing rows for modeling. Since many rows have zero realized PnL, supervised models should target closed-trade or daily/account aggregates instead of raw rows only.
5. Add lagged sentiment and sentiment-change features. Trader behavior may respond to yesterday's sentiment and rapid shifts, not only the same-day label.

## Files Produced

- `outputs/trades_with_sentiment.csv`: trade-level enriched dataset.
- `outputs/performance_by_sentiment.csv`: sentiment-regime performance metrics.
- `outputs/performance_by_sentiment_direction.csv`: directional performance inside each sentiment regime.
- `outputs/daily_performance.csv`: daily aggregate performance.
- `outputs/account_sentiment_matrix.csv`: account-level net PnL by sentiment.

"""


def main() -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)

    trades, sentiment = read_data()
    merged = enrich_trades(trades, sentiment)

    matched = merged[merged["sentiment"].notna()].copy()

    by_sentiment = sort_by_sentiment(perf_summary(matched, ["sentiment"]))
    by_direction = sort_by_sentiment(
        perf_summary(matched, ["sentiment", "direction_group"]),
        extra_cols=["direction_group"],
    )
    daily = daily_summary(matched)
    accounts = account_sentiment_matrix(matched)
    top_accounts = accounts.head(10)

    merged.to_csv(OUTPUT_DIR / "trades_with_sentiment.csv", index=False)
    by_sentiment.to_csv(OUTPUT_DIR / "performance_by_sentiment.csv", index=False)
    by_direction.to_csv(
        OUTPUT_DIR / "performance_by_sentiment_direction.csv", index=False
    )
    daily.to_csv(OUTPUT_DIR / "daily_performance.csv", index=False)
    accounts.to_csv(OUTPUT_DIR / "account_sentiment_matrix.csv", index=False)

    report = build_report(
        trades,
        sentiment,
        merged,
        by_sentiment,
        by_direction,
        daily,
        accounts,
        top_accounts,
    )
    REPORT_PATH.write_text(report)


if __name__ == "__main__":
    main()
