## Explainability

SHAP (SHapley Additive exPlanations) values are on the log scale of the Tweedie point model.

- Top features by share of mean absolute SHAP value: roll_mean_28 (23%), item_id (22%), roll_mean_7 (9%), weekday (9%), store_id (7%).
- Past-sales features (lags and rolling statistics) account for 47% of the total. This makes business sense: an item's recent selling rate is the natural starting point.
- Calendar, SNAP (Supplemental Nutrition Assistance Program) and price features adjust that base rate. SHAP describes what the model uses, not cause and effect.
- FOODS_3_090 at CA_3 (high volume): largest drivers are item_id (+2.22), roll_mean_28 (+0.80), roll_mean_7 (+0.58).
- FOODS_2_370 at CA_1 (slow moving): largest drivers are roll_mean_28 (-0.41), weekday (+0.18), item_id (-0.07).

![SHAP summary](reports/figures/shap_summary.png)

Single-series examples: [high volume](reports/figures/shap_high_volume.png), [slow moving](reports/figures/shap_slow_moving.png).
