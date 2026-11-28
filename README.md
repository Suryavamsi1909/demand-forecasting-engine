# Retail Demand Forecasting and Inventory Decision Engine

<!-- headline:start -->
**Simulated under stated assumptions:** inventory cost with the model's 90th percentile policy was 19.9% lower than the seasonal-naive policy, with a fill rate of 92.8% versus 90.3% (+2.5 percentage points). Against stronger baseline safety factors the saving was at least 12.6%.
<!-- headline:end -->

## Problem

A store must decide how much of each item to reorder before it knows demand. This project forecasts daily
demand as a range (probabilistic, or quantile, forecasts), turns the range into reorder quantities, and
compares the simulated inventory cost with a simple baseline.

## Data and scope

- M5 Forecasting - Accuracy (Walmart) from [Kaggle](https://www.kaggle.com/competitions/m5-forecasting-accuracy).
- California (CA), stores CA_1, CA_2, CA_3, category FOODS: 4,311 item-store series, 1,941 days.
- Forecast horizon 28 days. Three rolling-origin folds; the last one ends on the last day of data.
- No raw data files are committed. The Power BI report (`powerbi/demand_engine.pbix`) does embed item-level
  data derived from the competition files. Download the raw data with your own Kaggle account and check the
  competition rules before publishing anything derived from it.
- Data checks: [reports/data_quality.md](reports/data_quality.md).

## Method

1. PostgreSQL 16 load with SQL (Structured Query Language) views; sales reshaped to long format in Python
   because the wide file exceeds the PostgreSQL column limit.
2. Baselines: seasonal naive (same weekday last week) and per-series ETS (Error, Trend, Seasonality).
3. Leakage-safe features: calendar, price, sales lags of 28, 35 and 42 days, rolling statistics shifted by 28
   days. `tests/test_leakage.py` proves day T never sees sales after day T-28. Calendar events and prices in
   the forecast window are treated as known in advance.
4. LightGBM point model (Tweedie objective) and quantile models at 0.1, 0.5, 0.9. Light tuning on folds 1 and
   2 using a 25% row sample; quantiles sorted so they never cross.
5. Inventory: periodic-review order-up-to policies covering lead time plus review period (14 days).
6. Serving: stateless FastAPI service with a versioned model bundle, and a React website.

<!-- eda:start -->
## Exploratory findings

- **Weekends drive demand:** average Saturday and Sunday sales are +34.8% versus the Monday to Friday average.
- **SNAP (Supplemental Nutrition Assistance Program) days:** FOODS demand is +10.6% versus non-SNAP days.
- **Event days:** average demand is -0.8% versus days with no event (Christmas excluded); event types differ, see the figure.
- **Season:** August is the strongest month and November the weakest, a gap of 12.8% (all years pooled).
- **Intermittency:** the median series has no sales on 48.1% of days after its first sale, and 47.0% of series are zero on more than half of days.

Figures: [trend](reports/figures/eda_trend.png), [weekday](reports/figures/eda_weekday.png), [month](reports/figures/eda_month.png), [events](reports/figures/eda_events.png), [snap](reports/figures/eda_snap.png), [intermittency](reports/figures/eda_intermittency.png)
<!-- eda:end -->

<!-- results:start -->
## Forecast results

Held-out fold (fold3), logged in MLflow. Subset metric, not leaderboard-comparable. Full tables: [reports/metrics.md](reports/metrics.md).

| Model | Weighted RMSSE (subset) | Mean RMSSE | Pinball 0.1 | Pinball 0.5 | Pinball 0.9 | 80% interval coverage |
|---|---|---|---|---|---|---|
| Seasonal naive | 1.0424 | 1.0080 | 0.2775 | 0.9194 | 0.5962 | 0.9005 |
| ETS | 0.8139 | 0.7819 | 0.2280 | 0.7577 | 0.4648 | 0.8492 |
| LightGBM | 0.8259 | 0.7810 | 0.2319 | 0.7567 | 0.4681 | 0.8502 |

- Weighted RMSSE (subset): LightGBM is worse than the best baseline (ETS), 0.8259 vs 0.8139.
- Mean RMSSE: LightGBM is better than the best baseline (ETS), 0.7810 vs 0.7819.
- Pinball 0.1: LightGBM is worse than the best baseline (ETS), 0.2319 vs 0.2280.
- Pinball 0.5: LightGBM is better than the best baseline (ETS), 0.7567 vs 0.7577.
- Pinball 0.9: LightGBM is worse than the best baseline (ETS), 0.4681 vs 0.4648.

LightGBM is worse than the best baseline in 26 fold, group and metric combinations; each one is listed in the metrics report.
<!-- results:end -->

<!-- inventory:start -->
## Inventory simulation

**Simulated under stated assumptions:** inventory cost with the model's 90th percentile policy was 19.9% lower than the seasonal-naive policy, with a fill rate of 92.8% versus 90.3% (+2.5 percentage points).

| policy | total_cost | holding_cost | lost_sale_cost | fill_rate | stockout_rate | avg_inventory_units | cost_vs_A_pct |
|---|---|---|---|---|---|---|---|
| A: seasonal naive | 32532.9226 | 9209.9445 | 23322.9780 | 0.9026 | 0.0736 | 27.4609 | 0.0000 |
| B: model 80th | 29230.8239 | 8191.5598 | 21039.2640 | 0.9131 | 0.0511 | 24.5841 | -10.1500 |
| B: model 90th | 26056.4034 | 8628.6864 | 17427.7170 | 0.9278 | 0.0409 | 25.9051 | -19.9076 |
| B: model 95th | 24049.8113 | 9024.9623 | 15024.8490 | 0.9375 | 0.0343 | 27.0998 | -26.0755 |

Sensitivity: the headline policy was cheaper than Policy A in 9 of 9 cost settings (change ranged from -23.3% to -13.7%).

Assumptions (not real cost data): lead time 7 days, review every 7 days, holding cost 0.10% of price per unit per day, lost-sale cost 30% of price, Policy A safety factor 0.5, starting stock equal to Policy A's first order-up-to level, nothing on order at the start, unmet demand lost, days independent when combining daily quantiles. Historical sales are censored by past stockouts.

**Baseline fairness check:** the gap depends on the safety factor assumed for Policy A (same starting stock in each row):

| safety_factor | policy_a_cost | policy_a_fill_rate | model_cost_vs_A_pct |
|---|---|---|---|
| 0.5000 | 32532.9226 | 0.9026 | -19.9076 |
| 0.7500 | 30070.9479 | 0.9209 | -13.3502 |
| 1.0000 | 29816.0566 | 0.9301 | -12.6095 |
| 1.5000 | 31019.0633 | 0.9416 | -15.9987 |

![Cost versus service level](reports/figures/inventory_cost_vs_service.png)
<!-- inventory:end -->

<!-- explain:start -->
## Explainability

SHAP (SHapley Additive exPlanations) values are on the log scale of the Tweedie point model.

- Top features by share of mean absolute SHAP value: roll_mean_28 (23%), item_id (22%), roll_mean_7 (9%), weekday (9%), store_id (7%).
- Past-sales features (lags and rolling statistics) account for 47% of the total. This makes business sense: an item's recent selling rate is the natural starting point.
- Calendar, SNAP (Supplemental Nutrition Assistance Program) and price features adjust that base rate. SHAP describes what the model uses, not cause and effect.
- FOODS_3_090 at CA_3 (high volume): largest drivers are item_id (+2.22), roll_mean_28 (+0.80), roll_mean_7 (+0.58).
- FOODS_2_370 at CA_1 (slow moving): largest drivers are roll_mean_28 (-0.41), weekday (+0.18), item_id (-0.07).

![SHAP summary](reports/figures/shap_summary.png)

Single-series examples: [high volume](reports/figures/shap_high_volume.png), [slow moving](reports/figures/shap_slow_moving.png).
<!-- explain:end -->

## Limitations

- Subset only: one state, three stores, one category.
- The metric is a subset version and is **not comparable to the M5 leaderboard**.
- Inventory results are simulated under assumed costs, lead time and review period. No real cost data is used.
- One 28-day window is simulated, with the same starting stock for every policy, so early days are similar.
- The inventory gap depends on the assumed baseline safety factor (see the fairness check), and the baseline is
  seasonal naive, not the stronger ETS forecast.
- Combining daily quantiles assumes independent days.
- Recorded sales are censored by past stockouts, so true demand may be higher.
- Baseline intervals assume normally distributed errors.
- The served model is the fold3 model (trained to day 1913), so as-of dates run from that day to day 1941.

## How to run

Needs Python 3.11, Docker, Node.js 22 (only for website development), a Kaggle token with the competition
rules accepted, and about 8 GB of memory. Commands are for Windows PowerShell.

```powershell
.\make.ps1 setup
.\scripts\save_token.ps1
.\make.ps1 all
```

`all` downloads the data, loads PostgreSQL and runs every stage (data, eda, baselines, train, evaluate,
inventory, explain, export). Expect a few hours on a laptop. Then start the API and website:

```powershell
.\make.ps1 up
```

- Website: http://localhost:8080
- API documentation: http://localhost:8000/docs (`/health`, `/forecast`, `/reorder`)
- Experiment tracking (MLflow): `docker compose --profile tracking up -d mlflow`, then http://localhost:5000
- Tests: `.\make.ps1 test`
- Power BI dashboard steps: [powerbi/BUILD.md](powerbi/BUILD.md)

## Repository structure

| Path | Contents |
|---|---|
| `config.yaml` | every parameter, seed and cost assumption |
| `src/` | pipeline stages and the API |
| `sql/` | schema, load and views |
| `tests/` | unit, leakage and API tests (synthetic data, no Kaggle needed) |
| `web/` | React website |
| `docker/`, `docker-compose.yml` | containers |
| `reports/` | figures and metric tables |
| `powerbi/` | dashboard build guide and exports |
