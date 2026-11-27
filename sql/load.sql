-- Run after COPY in src/data.py.
CREATE INDEX IF NOT EXISTS ix_sales_series ON sales_long (store_id, item_id, d_num);
ANALYZE calendar;
ANALYZE sell_prices;
ANALYZE sales_long;
