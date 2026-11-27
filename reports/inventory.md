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

## Sensitivity grid

| holding_pct_per_day | margin_pct | policy | total_cost | cost_vs_A_pct |
|---|---|---|---|---|
| 0.0005 | 0.1500 | A: seasonal naive | 16266.4613 | 0.0000 |
| 0.0005 | 0.1500 | B: model 80th | 14615.4119 | -10.1500 |
| 0.0005 | 0.1500 | B: model 90th | 13028.2017 | -19.9076 |
| 0.0005 | 0.1500 | B: model 95th | 12024.9056 | -26.0755 |
| 0.0005 | 0.3000 | A: seasonal naive | 27927.9503 | 0.0000 |
| 0.0005 | 0.3000 | B: model 80th | 25135.0439 | -10.0004 |
| 0.0005 | 0.3000 | B: model 90th | 21742.0602 | -22.1495 |
| 0.0005 | 0.3000 | B: model 95th | 19537.3302 | -30.0438 |
| 0.0005 | 0.5000 | A: seasonal naive | 43476.6023 | 0.0000 |
| 0.0005 | 0.5000 | B: model 80th | 39161.2200 | -9.9258 |
| 0.0005 | 0.5000 | B: model 90th | 33360.5382 | -23.2678 |
| 0.0005 | 0.5000 | B: model 95th | 29553.8962 | -32.0234 |
| 0.0010 | 0.1500 | A: seasonal naive | 20871.4335 | 0.0000 |
| 0.0010 | 0.1500 | B: model 80th | 18711.1918 | -10.3502 |
| 0.0010 | 0.1500 | B: model 90th | 17342.5449 | -16.9077 |
| 0.0010 | 0.1500 | B: model 95th | 16537.3868 | -20.7654 |
| 0.0010 | 0.3000 | A: seasonal naive | 32532.9226 | 0.0000 |
| 0.0010 | 0.3000 | B: model 80th | 29230.8239 | -10.1500 |
| 0.0010 | 0.3000 | B: model 90th | 26056.4034 | -19.9076 |
| 0.0010 | 0.3000 | B: model 95th | 24049.8113 | -26.0755 |
| 0.0010 | 0.5000 | A: seasonal naive | 48081.5746 | 0.0000 |
| 0.0010 | 0.5000 | B: model 80th | 43256.9999 | -10.0341 |
| 0.0010 | 0.5000 | B: model 90th | 37674.8814 | -21.6438 |
| 0.0010 | 0.5000 | B: model 95th | 34066.3773 | -29.1488 |
| 0.0020 | 0.1500 | A: seasonal naive | 30081.3781 | 0.0000 |
| 0.0020 | 0.1500 | B: model 80th | 26902.7517 | -10.5668 |
| 0.0020 | 0.1500 | B: model 90th | 25971.2312 | -13.6634 |
| 0.0020 | 0.1500 | B: model 95th | 25562.3490 | -15.0227 |
| 0.0020 | 0.3000 | A: seasonal naive | 41742.8671 | 0.0000 |
| 0.0020 | 0.3000 | B: model 80th | 37422.3837 | -10.3502 |
| 0.0020 | 0.3000 | B: model 90th | 34685.0897 | -16.9077 |
| 0.0020 | 0.3000 | B: model 95th | 33074.7736 | -20.7654 |
| 0.0020 | 0.5000 | A: seasonal naive | 57291.5191 | 0.0000 |
| 0.0020 | 0.5000 | B: model 80th | 51448.5597 | -10.1986 |
| 0.0020 | 0.5000 | B: model 90th | 46303.5678 | -19.1790 |
| 0.0020 | 0.5000 | B: model 95th | 43091.3396 | -24.7858 |
