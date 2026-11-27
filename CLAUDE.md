# CLAUDE.md

Retail Demand Forecasting and Inventory Decision Engine (M5 Walmart subset: CA_1/2/3, FOODS).

## Rules (from the project spec)
- No leakage: features for day T use sales up to T-28 only (horizon 28). `tests/test_leakage.py` guards this.
- Rolling-origin validation only (folds in `config.yaml`). Tune on fold1/fold2; fold3 is for final reporting.
- Every number in the README must come from a logged MLflow run. Never claim M5 leaderboard comparability.
- Inventory costs are ASSUMPTIONS; savings are "simulated", never "real".
- Lean: only the models/features listed in the spec. All parameters in `config.yaml`, seed 42.
- Spell out abbreviations on first use in every doc. One commit per phase.
- Never commit raw or row-level derived M5 data (Kaggle rules).

## Commands
- `.venv\Scripts\python -m src.pipeline <stage>` — stages: data, eda, baselines, train, evaluate, inventory, explain, export, all
- `.venv\Scripts\python -m pytest`
- `docker compose up -d db` (Postgres 16), `docker compose --profile tracking up -d mlflow` (UI on :5000)
- `docker compose --profile app up --build` (API on :8000, website on :8080)
