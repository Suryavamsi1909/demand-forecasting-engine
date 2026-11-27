-- Scope: state CA, stores CA_1/CA_2/CA_3, category FOODS.
CREATE OR REPLACE VIEW v_subset_sales AS
SELECT * FROM sales_long
WHERE state_id = 'CA' AND store_id IN ('CA_1', 'CA_2', 'CA_3') AND cat_id = 'FOODS';

CREATE OR REPLACE VIEW v_weekly_price AS
SELECT store_id, item_id, wm_yr_wk, sell_price
FROM sell_prices
WHERE store_id IN ('CA_1', 'CA_2', 'CA_3') AND item_id LIKE 'FOODS%';

CREATE OR REPLACE VIEW v_item_store_daily AS
SELECT s.item_id, s.dept_id, s.store_id, s.d_num, c.date, c.wm_yr_wk, s.sales, p.sell_price
FROM v_subset_sales s
JOIN calendar c ON c.d = 'd_' || s.d_num
LEFT JOIN v_weekly_price p
  ON p.store_id = s.store_id AND p.item_id = s.item_id AND p.wm_yr_wk = c.wm_yr_wk;
