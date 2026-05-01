# Trader Performance vs Market Sentiment

This project analyzes the relationship between Hyperliquid trader performance and the Bitcoin Fear & Greed Index.

## Contents

- `data/historical_data.csv`: downloaded Hyperliquid trade history.
- `data/fear_greed_index.csv`: downloaded Bitcoin Fear & Greed Index.
- `analyze_sentiment_trader_performance.py`: reproducible analysis script.
- `report.md`: final insight report.
- `outputs/`: generated analysis tables.

## Run

```bash
python3 analyze_sentiment_trader_performance.py
```

The script only requires `pandas` and `numpy`.

## Output Tables

- `outputs/trades_with_sentiment.csv`: trade-level data joined to same-day and lagged sentiment.
- `outputs/performance_by_sentiment.csv`: PnL, fees, win rate, profit factor, and ROI by sentiment regime.
- `outputs/performance_by_sentiment_direction.csv`: long/short/other performance inside each regime.
- `outputs/daily_performance.csv`: daily aggregate performance.
- `outputs/account_sentiment_matrix.csv`: account-level net PnL by sentiment bucket.

## Main Finding

Sentiment is not a strong standalone linear signal, but it is useful as a regime filter. Performance varies meaningfully by sentiment bucket and by trader account, so the most actionable strategy is account-specific allocation by sentiment regime, measured using net PnL, profit factor, and ROI on traded volume.
