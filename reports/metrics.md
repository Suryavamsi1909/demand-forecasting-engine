# Evaluation metrics

RMSSE (Root Mean Squared Scaled Error) is computed per item-store series; the weighted value uses revenue weights from the last 28 training days. It is a **subset version** of the M5 WRMSSE (Weighted RMSSE) and is **not comparable** to the official leaderboard. ETS means Error, Trend, Seasonality. Lower is better except coverage (target about 80%).

Tuning used fold1 and fold2; **fold3 was kept out of tuning**. Baseline intervals assume normally distributed errors.

## Held-out fold (fold3)

| Model | Weighted RMSSE (subset) | Mean RMSSE | Pinball 0.1 | Pinball 0.5 | Pinball 0.9 | 80% interval coverage |
|---|---|---|---|---|---|---|
| Seasonal naive | 1.0424 | 1.0080 | 0.2775 | 0.9194 | 0.5962 | 0.9005 |
| ETS | 0.8139 | 0.7819 | 0.2280 | 0.7577 | 0.4648 | 0.8492 |
| LightGBM | 0.8259 | 0.7810 | 0.2319 | 0.7567 | 0.4681 | 0.8502 |

## Average of 3 folds

| Model | Weighted RMSSE (subset) | Mean RMSSE | Pinball 0.1 | Pinball 0.5 | Pinball 0.9 | 80% interval coverage |
|---|---|---|---|---|---|---|
| Seasonal naive | 1.0791 | 0.9880 | 0.2803 | 0.9196 | 0.6031 | 0.9007 |
| ETS | 0.8416 | 0.7664 | 0.2275 | 0.7632 | 0.4666 | 0.8505 |
| LightGBM | 0.8340 | 0.7666 | 0.2270 | 0.7443 | 0.4548 | 0.8520 |

## Every fold

| Fold | Model | Weighted RMSSE (subset) | Mean RMSSE | Pinball 0.1 | Pinball 0.5 | Pinball 0.9 | 80% interval coverage |
|---|---|---|---|---|---|---|---|
| fold1 | Seasonal naive | 1.0934 | 0.9679 | 0.2777 | 0.9079 | 0.6072 | 0.9027 |
| fold1 | ETS | 0.8555 | 0.7614 | 0.2281 | 0.7633 | 0.4751 | 0.8506 |
| fold1 | LightGBM | 0.8534 | 0.7607 | 0.2242 | 0.7419 | 0.4533 | 0.8496 |
| fold2 | Seasonal naive | 1.1016 | 0.9882 | 0.2859 | 0.9316 | 0.6060 | 0.8990 |
| fold2 | ETS | 0.8554 | 0.7560 | 0.2264 | 0.7687 | 0.4599 | 0.8517 |
| fold2 | LightGBM | 0.8228 | 0.7580 | 0.2249 | 0.7342 | 0.4429 | 0.8562 |
| fold3 | Seasonal naive | 1.0424 | 1.0080 | 0.2775 | 0.9194 | 0.5962 | 0.9005 |
| fold3 | ETS | 0.8139 | 0.7819 | 0.2280 | 0.7577 | 0.4648 | 0.8492 |
| fold3 | LightGBM | 0.8259 | 0.7810 | 0.2319 | 0.7567 | 0.4681 | 0.8502 |

## By department (fold3)

| Group | Model | Weighted RMSSE (subset) | Mean RMSSE | Pinball 0.1 | Pinball 0.5 | Pinball 0.9 | 80% interval coverage |
|---|---|---|---|---|---|---|---|
| FOODS_1 | Seasonal naive | 1.0943 | 1.0340 | 0.2573 | 0.9858 | 0.6265 | 0.8994 |
| FOODS_2 | Seasonal naive | 1.0643 | 1.0283 | 0.1840 | 0.6846 | 0.4228 | 0.9043 |
| FOODS_3 | Seasonal naive | 1.0256 | 0.9914 | 0.3280 | 1.0154 | 0.6721 | 0.8990 |
| FOODS_1 | ETS | 0.8105 | 0.8051 | 0.2055 | 0.8103 | 0.5136 | 0.8509 |
| FOODS_2 | ETS | 0.8115 | 0.7900 | 0.1490 | 0.5644 | 0.3274 | 0.8563 |
| FOODS_3 | ETS | 0.8153 | 0.7718 | 0.2721 | 0.8374 | 0.5185 | 0.8454 |
| FOODS_1 | LightGBM | 0.8106 | 0.7956 | 0.2042 | 0.7916 | 0.5456 | 0.8316 |
| FOODS_2 | LightGBM | 0.8149 | 0.7828 | 0.1478 | 0.5440 | 0.3272 | 0.8660 |
| FOODS_3 | LightGBM | 0.8324 | 0.7764 | 0.2798 | 0.8504 | 0.5160 | 0.8474 |

## By store (fold3)

| Group | Model | Weighted RMSSE (subset) | Mean RMSSE | Pinball 0.1 | Pinball 0.5 | Pinball 0.9 | 80% interval coverage |
|---|---|---|---|---|---|---|---|
| CA_1 | Seasonal naive | 1.0098 | 0.9834 | 0.2625 | 0.8815 | 0.5720 | 0.9017 |
| CA_2 | Seasonal naive | 1.1943 | 1.1166 | 0.2655 | 0.8743 | 0.5401 | 0.8864 |
| CA_3 | Seasonal naive | 0.9547 | 0.9241 | 0.3044 | 1.0023 | 0.6765 | 0.9135 |
| CA_1 | ETS | 0.7991 | 0.7715 | 0.2217 | 0.7336 | 0.4527 | 0.8487 |
| CA_2 | ETS | 0.9137 | 0.8584 | 0.2087 | 0.7105 | 0.4377 | 0.8362 |
| CA_3 | ETS | 0.7513 | 0.7157 | 0.2537 | 0.8291 | 0.5041 | 0.8627 |
| CA_1 | LightGBM | 0.7929 | 0.7642 | 0.2192 | 0.7344 | 0.4654 | 0.8527 |
| CA_2 | LightGBM | 0.9316 | 0.8637 | 0.2120 | 0.7094 | 0.4453 | 0.8327 |
| CA_3 | LightGBM | 0.7727 | 0.7152 | 0.2644 | 0.8264 | 0.4936 | 0.8651 |

## By intermittency (fold3)

| Group | Model | Weighted RMSSE (subset) | Mean RMSSE | Pinball 0.1 | Pinball 0.5 | Pinball 0.9 | 80% interval coverage |
|---|---|---|---|---|---|---|---|
| high (>60%) | Seasonal naive | 1.3107 | 1.1167 | 0.1199 | 0.4650 | 0.3269 | 0.8857 |
| low (<30% zeros) | Seasonal naive | 0.9238 | 0.8926 | 0.5737 | 1.6629 | 1.0858 | 0.9221 |
| medium (30-60%) | Seasonal naive | 1.1078 | 0.9938 | 0.2304 | 0.8416 | 0.5245 | 0.8994 |
| high (>60%) | ETS | 0.9941 | 0.8652 | 0.0851 | 0.4024 | 0.2713 | 0.8522 |
| low (<30% zeros) | ETS | 0.7422 | 0.7025 | 0.4929 | 1.3622 | 0.8232 | 0.8587 |
| medium (30-60%) | ETS | 0.8470 | 0.7662 | 0.1873 | 0.6848 | 0.4099 | 0.8422 |
| high (>60%) | LightGBM | 0.9834 | 0.8552 | 0.0764 | 0.3588 | 0.2749 | 0.8593 |
| low (<30% zeros) | LightGBM | 0.7645 | 0.7165 | 0.5345 | 1.4292 | 0.8221 | 0.8372 |
| medium (30-60%) | LightGBM | 0.8530 | 0.7638 | 0.1799 | 0.6774 | 0.4152 | 0.8507 |

## Where LightGBM does not beat the best baseline

- fold2: Mean RMSSE 0.7580 vs best baseline 0.7560
- fold3: Weighted RMSSE (subset) 0.8259 vs best baseline 0.8139
- fold3: Pinball 0.1 0.2319 vs best baseline 0.2280
- fold3: Pinball 0.9 0.4681 vs best baseline 0.4648
- department / FOODS_1: Weighted RMSSE (subset) 0.8106 vs best baseline 0.8105
- department / FOODS_1: Pinball 0.9 0.5456 vs best baseline 0.5136
- department / FOODS_2: Weighted RMSSE (subset) 0.8149 vs best baseline 0.8115
- department / FOODS_3: Weighted RMSSE (subset) 0.8324 vs best baseline 0.8153
- department / FOODS_3: Mean RMSSE 0.7764 vs best baseline 0.7718
- department / FOODS_3: Pinball 0.1 0.2798 vs best baseline 0.2721
- department / FOODS_3: Pinball 0.5 0.8504 vs best baseline 0.8374
- store / CA_1: Pinball 0.5 0.7344 vs best baseline 0.7336
- store / CA_1: Pinball 0.9 0.4654 vs best baseline 0.4527
- store / CA_2: Weighted RMSSE (subset) 0.9316 vs best baseline 0.9137
- store / CA_2: Mean RMSSE 0.8637 vs best baseline 0.8584
- store / CA_2: Pinball 0.1 0.2120 vs best baseline 0.2087
- store / CA_2: Pinball 0.9 0.4453 vs best baseline 0.4377
- store / CA_3: Weighted RMSSE (subset) 0.7727 vs best baseline 0.7513
- store / CA_3: Pinball 0.1 0.2644 vs best baseline 0.2537
- intermittency / high (>60%): Pinball 0.9 0.2749 vs best baseline 0.2713
- intermittency / low (<30% zeros): Weighted RMSSE (subset) 0.7645 vs best baseline 0.7422
- intermittency / low (<30% zeros): Mean RMSSE 0.7165 vs best baseline 0.7025
- intermittency / low (<30% zeros): Pinball 0.1 0.5345 vs best baseline 0.4929
- intermittency / low (<30% zeros): Pinball 0.5 1.4292 vs best baseline 1.3622
- intermittency / medium (30-60%): Weighted RMSSE (subset) 0.8530 vs best baseline 0.8470
- intermittency / medium (30-60%): Pinball 0.9 0.4152 vs best baseline 0.4099
