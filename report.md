# Trader Performance vs Bitcoin Market Sentiment

## Executive Summary

This analysis joins Hyperliquid trade history to the daily Bitcoin Fear & Greed Index using the IST trade date. The data covers **211,224 trade rows**, **32 accounts**, **246 instruments**, and **480 trading days** from **2023-05-01** to **2025-05-01**.

Key takeaways:

- **Fear** produced the highest total net PnL at **$3,264,698.49**, while **Extreme Fear** was weakest at **$715,221.61**.
- On capital efficiency, **Extreme Greed** had the best net PnL per traded dollar at **2.2%**.
- Same-day sentiment score and daily gross PnL have a weak linear relationship (**correlation -0.083**); the trade-level one-day lag correlation is also weak (**0.004**). Sentiment is more useful as a regime/context feature than as a standalone signal.
- A large share of rows have zero realized PnL because they are opens or position-management events: **106,816 zero-PnL rows**, **86,869 positive rows**, and **17,539 negative rows**.

## Data Preparation

- Parsed `Timestamp IST` as local trade time and derived a daily join key.
- Standardized the Fear & Greed columns to `sentiment_value` and `sentiment`.
- Joined each trade to same-day sentiment, plus one-day lagged sentiment score/classification.
- Defined `net_pnl = Closed PnL - Fee`, `won = Closed PnL > 0`, and grouped directions into Long, Short, and Other.

Unmatched sentiment rows after the join: **6**.

## Performance by Sentiment

| sentiment | rows | active_days | accounts | volume_usd | gross_pnl | fees | net_pnl | closed_win_rate | profit_factor | roi_on_volume |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Extreme Fear | 21400 | 14 | 32 | $114,484,261.44 | $739,110.25 | $23,888.63 | $715,221.61 | 76.2% | 2.16 | 0.6% |
| Fear | 61837 | 91 | 32 | $483,324,789.79 | $3,357,155.44 | $92,456.95 | $3,264,698.49 | 87.3% | 6.66 | 0.7% |
| Neutral | 37686 | 67 | 31 | $180,242,063.08 | $1,292,920.68 | $39,374.27 | $1,253,546.41 | 82.4% | 4.32 | 0.7% |
| Greed | 50303 | 193 | 31 | $288,582,494.72 | $2,150,129.27 | $63,098.69 | $2,087,030.58 | 76.9% | 3.03 | 0.7% |
| Extreme Greed | 39992 | 114 | 30 | $124,465,164.57 | $2,715,171.31 | $27,030.67 | $2,688,140.65 | 89.2% | 11.02 | 2.2% |

Interpretation:

- The market regime changes both trade frequency and payoff. Higher row counts do not automatically translate to higher profitability.
- Profit factor and ROI on volume are better strategy-quality metrics than total PnL alone because they control for loss magnitude and traded notional.
- Fees are material enough to track; strategies with thin gross edges can lose meaningful performance after costs.

## Direction and Sentiment

| sentiment | direction_group | rows | volume_usd | net_pnl | closed_win_rate | profit_factor | roi_on_volume |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Extreme Fear | Long | 13257 | $85,493,460.35 | $477,383.00 | 84.7% | 3.38 | 0.6% |
| Extreme Fear | Other | 1852 | $2,664,786.67 | $-141,274.43 | 42.2% | 0.11 | -5.3% |
| Extreme Fear | Short | 6291 | $26,326,014.42 | $379,113.04 | 70.6% | 2.42 | 1.4% |
| Fear | Long | 35116 | $325,898,946.37 | $1,394,354.78 | 89.9% | 4.95 | 0.4% |
| Fear | Other | 6613 | $9,781,455.24 | $-13,284.61 | 76.7% | 0.86 | -0.1% |
| Fear | Short | 20108 | $147,644,388.18 | $1,883,628.33 | 86.2% | 13.67 | 1.3% |
| Neutral | Long | 20242 | $124,464,593.93 | $502,139.38 | 86.2% | 3.99 | 0.4% |
| Neutral | Other | 5241 | $8,350,446.37 | $208,301.52 | 77.9% | 7.65 | 2.5% |
| Neutral | Short | 12203 | $47,427,022.78 | $543,105.51 | 77.7% | 4.07 | 1.1% |
| Greed | Long | 16581 | $170,801,712.10 | $675,402.10 | 86.7% | 10.98 | 0.4% |
| Greed | Other | 10735 | $19,127,097.66 | $821,281.77 | 79.1% | 6.95 | 4.3% |
| Greed | Short | 22987 | $98,653,684.96 | $590,346.71 | 68.9% | 1.72 | 0.6% |
| Extreme Greed | Long | 13504 | $57,734,155.39 | $430,737.22 | 88.8% | 18.43 | 0.7% |
| Extreme Greed | Other | 12328 | $21,552,121.32 | $2,079,233.64 | 92.5% | 72.38 | 9.6% |
| Extreme Greed | Short | 14160 | $45,178,887.86 | $178,169.78 | 86.0% | 1.87 | 0.4% |

Interpretation:

- Long/short performance should be conditioned on sentiment regime. The same directional behavior can have very different payoff profiles across Fear, Neutral, and Greed regimes.
- Rows classified as `Other` include spot-like events and transitions; they are useful operationally but should not be overinterpreted as directional strategy evidence.

## Account-Level Patterns

Top accounts by net PnL, split by sentiment:

| Account | Extreme Fear | Fear | Neutral | Greed | Extreme Greed | total_net_pnl | best_sentiment | worst_sentiment |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0xb1231a4a2dd02f2276fa3c5e2a2f3436e6bfed23 | $8,953.61 | $90,425.75 | $398,266.55 | $525,962.20 | $1,103,779.16 | $2,127,387.28 | Extreme Greed | Extreme Fear |
| 0x083384f897ee0f19899168e3b1bec365f52a9012 | $124,625.23 | $1,110,127.70 | $124,348.97 | $275,800.92 | $-42,078.31 | $1,592,824.51 | Fear | Extreme Greed |
| 0xbaaaf6571ab7d571043ff1e313a9609a10637864 | $260,019.90 | $615,230.50 | $56,312.15 | $4.55 | $0.00 | $931,567.10 | Fear | Extreme Greed |
| 0xbee1707d6b44d4d52bfe19e41f8a828645437aab | $29,044.58 | $51,523.20 | $24,007.12 | $241,015.45 | $477,137.31 | $822,727.65 | Extreme Greed | Neutral |
| 0x513b8629fe877bb581bf244e326a047b249c4ff1 | $-71,659.39 | $329,571.05 | $367,919.84 | $138,178.80 | $-12.38 | $763,997.91 | Neutral | Extreme Fear |
| 0x4acb90e786d897ecffb614dc822eb231b4ffb9f4 | $164,735.51 | $293,174.58 | $96,587.23 | $94,932.79 | $20,290.95 | $669,721.06 | Fear | Extreme Greed |
| 0x72743ae2822edd658c0c50608fd7c5c501b2afbd | $33,314.94 | $-58,347.14 | $-10.60 | $453,028.05 | $-181.12 | $427,804.13 | Greed | Fear |
| 0x430f09841d65beb3f27765503d0f850b8bce7713 | $-44.01 | $5,548.82 | $58,748.63 | $227,299.96 | $124,241.45 | $415,794.87 | Greed | Extreme Fear |
| 0x75f7eeb85dc639d5e99c78f95393aa9a5f1170d4 | $25,462.64 | $48,858.15 | $-3,037.15 | $95,212.23 | $210,004.28 | $376,500.15 | Extreme Greed | Neutral |
| 0x72c6a4624e1dffa724e6d00d64ceae698af892a0 | $198,844.45 | $144,451.72 | $-4,540.26 | $20,979.50 | $522.61 | $360,258.01 | Extreme Fear | Neutral |

Interpretation:

- The best accounts are not uniformly good across every regime. The `best_sentiment` and `worst_sentiment` columns show where trader behavior appears most regime-sensitive.
- A practical allocation rule would up-weight accounts during their historically strongest sentiment regimes and reduce exposure during their weakest ones.

## Best and Worst Trading Days

Best days by gross PnL:

| date_str | sentiment | sentiment_value | rows | accounts | volume_usd | gross_pnl |
| --- | --- | --- | --- | --- | --- | --- |
| 2025-03-03 | Fear | 33.0 | 1482 | 14 | $8,244,590.38 | $616,413.03 |
| 2024-12-12 | Extreme Greed | 83.0 | 1932 | 14 | $4,557,189.87 | $599,151.80 |
| 2025-02-04 | Greed | 72.0 | 2512 | 13 | $15,678,409.27 | $416,876.89 |
| 2025-04-12 | Fear | 43.0 | 2109 | 20 | $55,914,617.49 | $410,419.69 |
| 2024-12-22 | Greed | 73.0 | 774 | 8 | $3,087,320.22 | $352,197.16 |

Worst days by gross PnL:

| date_str | sentiment | sentiment_value | rows | accounts | volume_usd | gross_pnl |
| --- | --- | --- | --- | --- | --- | --- |
| 2025-04-23 | Greed | 72.0 | 6159 | 19 | $30,682,443.79 | $-419,020.23 |
| 2024-11-28 | Extreme Greed | 77.0 | 332 | 5 | $1,894,225.15 | $-127,075.40 |
| 2024-08-04 | Fear | 34.0 | 127 | 5 | $1,207,744.07 | $-122,672.00 |
| 2024-12-06 | Greed | 72.0 | 403 | 10 | $3,471,019.22 | $-92,624.64 |
| 2025-03-11 | Extreme Fear | 24.0 | 3286 | 16 | $14,016,952.09 | $-76,880.73 |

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

