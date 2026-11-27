# Retail Demand Forecasting and Inventory Decision Engine

<!-- headline:start -->
_Run the pipeline to generate this section._
<!-- headline:end -->

## Problem

A store must decide how much of each item to reorder before it knows demand. This project forecasts daily
demand as a range (probabilistic, or quantile, forecasts), turns the range into reorder quantities, and
compares the simulated inventory cost with a simple baseline.

## Data and scope

- M5 Forecasting - Accuracy (Walmart) from [Kaggle](https://www.kaggle.com/competitions/m5-forecasting-accuracy).
- California (CA), stores CA_1, CA_2, CA_3, category FOODS: 4,311 item-store series, 1,941 days.
- Forecast horizon 28 days. Three rolling-origin folds; the last one ends on the last day of data.
- No raw or row-level derived data is committed. Download it with your own Kaggle account and check the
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
_Run the pipeline to generate this section._
<!-- results:end -->

<!-- inventory:start -->
_Run the pipeline to generate this section._
<!-- inventory:end -->

<!-- explain:start -->
_Run the pipeline to generate this section._
<!-- explain:end -->

## Limitations

- Subset only: one state, three stores, one category.
- The metric is a subset version and is **not comparable to the M5 leaderboard**.
- Inventory results are simulated under assumed costs, lead time and review period. No real cost data is used.
- One 28-day window is simulated, with the same starting stock for every policy, so early days are similar.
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
