DROP VIEW IF EXISTS v_item_store_daily, v_weekly_price, v_subset_sales;
DROP TABLE IF EXISTS calendar, sell_prices, sales_long;

CREATE TABLE calendar (
    date date PRIMARY KEY, wm_yr_wk int NOT NULL, weekday text, wday int, month int, year int,
    d text UNIQUE NOT NULL,
    event_name_1 text, event_type_1 text, event_name_2 text, event_type_2 text,
    snap_ca int, snap_tx int, snap_wi int
);

CREATE TABLE sell_prices (
    store_id text NOT NULL, item_id text NOT NULL, wm_yr_wk int NOT NULL, sell_price numeric(10,2) NOT NULL,
    PRIMARY KEY (store_id, item_id, wm_yr_wk)
);

-- Long format: the wide sales file has about 1,947 columns, above the PostgreSQL limit of 1,600,
-- so src/data.py reshapes the scoped subset before loading.
CREATE TABLE sales_long (
    item_id text NOT NULL, dept_id text NOT NULL, cat_id text NOT NULL,
    store_id text NOT NULL, state_id text NOT NULL, d_num int NOT NULL, sales int NOT NULL
);
