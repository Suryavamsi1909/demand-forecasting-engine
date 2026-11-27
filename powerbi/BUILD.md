# Build the Power BI (Business Intelligence) report

Run `python -m src.pipeline export` first. It writes the CSV files into this folder.

1. Power BI Desktop > Get data > Text/CSV: load `forecast_vs_actual.csv`, `metrics_breakdown.csv`,
   `inventory_policies.csv`, `inventory_sensitivity.csv`.
2. **Page 1, Forecast vs actual:** two slicers (`item_id`, `store_id`, single select). Line chart: X = `date`,
   Y = sum of `actual`, `q10`, `q50`, `q90`. Style `q10`/`q90` as thin dashed lines (the interval band).
3. **Page 2, Accuracy:** slicers `fold` (select fold3) and `dimension`. Clustered bar: Y = `group`,
   X = average of `wrmsse_subset`, legend = `model`. Matrix: rows `group`, columns `model`, values
   `pinball_mean`, `coverage_80`. Add the note "Subset metric, not leaderboard-comparable".
   Dimensions are department, store and intermittency (the scope has a single category, FOODS).
4. **Page 3, Policy comparison:** bar charts of `total_cost`, `fill_rate`, `avg_inventory_units` by `policy`.
   Matrix from the sensitivity file: rows `holding_pct_per_day`, columns `margin_pct`, value `cost_vs_A_pct`,
   slicer `policy`. Add the text "Simulated under assumed costs".
5. Save as `powerbi/demand_engine.pbix`. Save three screenshots as `reports/figures/powerbi_1.png` to `_3.png`.

The `.pbix` file embeds M5-derived rows, so check the Kaggle competition rules before committing it.
