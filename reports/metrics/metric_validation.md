# Metric validation: NAV-computed vs provided

| Check | Value |
|---|---:|
| Median beta vs NIFTY 100 (NAV-computed) | -0.000 |
| Median R-squared vs NIFTY 100 | 0.0003 |
| Median beta (provided table) | 0.96 |
| Correlation: computed vs provided 3yr return | 0.11 |
| Correlation: computed vs provided Sharpe | -0.17 |
| Correlation: NAV score vs provided-metrics score | 0.16 |

**What this means.** The formulas follow the brief (OLS on NIFTY 100 daily returns, alpha = intercept x 252). But the NAV series in `02_nav_history.csv` were simulated independently of the index series in `10_benchmark_indices.csv` (and of each other: average pairwise correlation ~0.00). So NAV-based beta is ~0, R-squared is ~0, and alpha is roughly the fund's own annualised return. The provided `07_scheme_performance.csv` reflects real-world behaviour (beta ~0.9) and does not match the NAV file.

`fund_scorecard.csv` therefore carries both `score` (brief's method, NAV-computed) and `score_provided_metrics` (same weights, provided metrics). With real NAV data both would agree.
