-- =============================================================================
-- Zippto Night Owl - 01_cleaning_and_views.sql (DuckDB SQL)
-- Creates canonical cleaned views from raw CSVs and cost_sheet.json.
--
-- Key data quality fixes handled deterministically:
--   1. UTC -> IST (+05:30) timestamp conversion for legacy_pos rows ending in 'Z'
--   2. City canonicalization (whitespace, case, aliases: BLR/Bangalore/Bombay/Gurgaon/Hyd)
--   3. Deduplication by order_id (handles cross-system app/legacy_pos duplicates
--      that differ in raw string formatting before normalization)
--   4. Exclusion of synthetic test orders (is_test = TRUE)
--   5. Refund linkage: separate negative rows (order_id ending in '-R') joined
--      to parent DELIVERED order via base_order_id = REPLACE(order_id, '-R', '')
--      (CRITICAL: refund timestamps are logged exactly +6h after parent order!)
--   6. Store-night calendar cross-join for fixed night store cost (Rs 2,300/store-night)
-- =============================================================================

CREATE OR REPLACE VIEW raw_orders AS
SELECT
    CAST(order_id AS VARCHAR)          AS order_id,
    CAST(customer_id AS VARCHAR)       AS customer_id,
    CAST(store_id AS VARCHAR)          AS store_id,
    CAST(rider_id AS VARCHAR)          AS rider_id,
    CAST(city AS VARCHAR)              AS city_raw,
    CAST(created_at AS VARCHAR)        AS created_at_raw,
    CAST(source_system AS VARCHAR)     AS source_system,
    CAST(status AS VARCHAR)            AS status,
    CAST(gmv AS DOUBLE)                AS gmv,
    CAST(discount AS DOUBLE)           AS discount,
    CAST(delivery_fee AS DOUBLE)       AS delivery_fee,
    NULLIF(TRIM(CAST(promo_code AS VARCHAR)), '') AS promo_code,
    CAST(promised_minutes AS INTEGER)  AS promised_minutes,
    CAST(delivered_minutes AS DOUBLE)  AS delivered_minutes,
    CAST(is_test AS BOOLEAN)           AS is_test
FROM read_csv_auto('data/raw/orders.csv', types={'order_id': 'VARCHAR', 'created_at': 'VARCHAR', 'promo_code': 'VARCHAR'});

CREATE OR REPLACE VIEW raw_customers AS
SELECT * FROM read_csv_auto('data/raw/customers.csv');

CREATE OR REPLACE VIEW raw_stores AS
SELECT * FROM read_csv_auto('data/raw/stores.csv');

CREATE OR REPLACE VIEW raw_riders AS
SELECT * FROM read_csv_auto('data/raw/riders.csv');

CREATE OR REPLACE VIEW raw_experiment AS
SELECT * FROM read_csv_auto('data/raw/experiment_assignment.csv');

CREATE OR REPLACE VIEW cost_rider_by_hour AS
SELECT
    CAST(hour AS INTEGER) AS hour_ist,
    CAST(rider_cost_per_order AS DOUBLE) AS rider_cost_per_order
FROM read_csv_auto('data/raw/cost_rider_by_hour.csv');

-- Cost parameters (matching data/raw/cost_sheet.json)
CREATE OR REPLACE VIEW cost_params AS
SELECT
    CAST(gross_margin_on_goods AS DOUBLE) AS gross_margin_on_goods,
    CAST(packaging_cost_per_order AS DOUBLE) AS packaging_cost_per_order,
    CAST(night_store_cost_per_store_per_night_inr AS DOUBLE) AS night_store_cost_per_store_per_night_inr
FROM read_json_auto('data/raw/cost_sheet.json');

-- Step 1: Normalize timestamps to IST and canonicalize city spellings
CREATE OR REPLACE VIEW orders_standardized AS
SELECT
    order_id,
    customer_id,
    store_id,
    rider_id,
    city_raw,
    CASE LOWER(TRIM(city_raw))
        WHEN 'bengaluru' THEN 'Bengaluru'
        WHEN 'bangalore' THEN 'Bengaluru'
        WHEN 'blr'       THEN 'Bengaluru'
        WHEN 'mumbai'    THEN 'Mumbai'
        WHEN 'bombay'    THEN 'Mumbai'
        WHEN 'mum'       THEN 'Mumbai'
        WHEN 'gurugram'  THEN 'Gurugram'
        WHEN 'gurgaon'   THEN 'Gurugram'
        WHEN 'ggn'       THEN 'Gurugram'
        WHEN 'hyderabad' THEN 'Hyderabad'
        WHEN 'hyd'       THEN 'Hyderabad'
        ELSE city_raw
    END AS city,
    created_at_raw,
    (RIGHT(created_at_raw, 1) = 'Z') AS is_utc_raw,
    CASE
        WHEN RIGHT(created_at_raw, 1) = 'Z'
            THEN (STRPTIME(REPLACE(REPLACE(created_at_raw, 'T', ' '), 'Z', ''), '%Y-%m-%d %H:%M:%S') + INTERVAL 330 MINUTE)
        ELSE STRPTIME(created_at_raw, '%Y-%m-%d %H:%M:%S')
    END AS created_at_ist,
    source_system,
    status,
    gmv,
    discount,
    delivery_fee,
    promo_code,
    promised_minutes,
    delivered_minutes,
    is_test
FROM raw_orders;

-- Step 2: Deduplicate on order_id (prefer app/IST deterministically when duplicates span systems)
CREATE OR REPLACE VIEW orders_deduped AS
SELECT * EXCLUDE (rn)
FROM (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY order_id
            ORDER BY CASE WHEN source_system = 'app' THEN 0 ELSE 1 END, created_at_raw
        ) AS rn
    FROM orders_standardized
)
WHERE rn = 1;

-- Step 3: Remove test orders (is_test = TRUE)
CREATE OR REPLACE VIEW orders_clean_all_statuses AS
SELECT *
FROM orders_deduped
WHERE is_test = FALSE;

-- Step 4: Clean refunds aggregated by parent base_order_id
CREATE OR REPLACE VIEW refunds_by_order AS
SELECT
    REPLACE(order_id, '-R', '') AS base_order_id,
    COUNT(*)                    AS refund_count,
    SUM(-gmv)                   AS refund_gmv_pos
FROM orders_clean_all_statuses
WHERE status = 'REFUNDED'
GROUP BY 1;

-- Step 5: Complete store-night calendar since launch (captures store-nights even with 0 orders)
CREATE OR REPLACE VIEW launch_calendar AS
SELECT
    CAST(gs AS DATE) AS order_date_ist,
    9 + CAST(FLOOR(DATEDIFF('day', DATE '2026-09-28', CAST(gs AS DATE)) / 7) AS INTEGER) AS week_num
FROM GENERATE_SERIES(DATE '2026-09-28', DATE '2026-11-22', INTERVAL 1 DAY) AS t(gs);

CREATE OR REPLACE VIEW store_nights_calendar AS
SELECT
    s.store_id,
    s.city,
    c.order_date_ist,
    c.week_num,
    p.night_store_cost_per_store_per_night_inr AS store_night_cost
FROM raw_stores s
CROSS JOIN launch_calendar c
CROSS JOIN cost_params p
WHERE s.night_enabled = TRUE;

-- Count delivered night orders per store-night
CREATE OR REPLACE VIEW store_night_orders AS
SELECT
    store_id,
    CAST(created_at_ist AS DATE) AS order_date_ist,
    COUNT(*) AS store_night_order_count
FROM orders_clean_all_statuses
WHERE status = 'DELIVERED'
  AND created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
  AND EXTRACT('hour' FROM created_at_ist) BETWEEN 0 AND 3
GROUP BY 1, 2;

-- Full store-night allocation table (includes any 0-order store-nights)
CREATE OR REPLACE VIEW store_night_cost_alloc AS
SELECT
    sc.store_id,
    sc.city,
    sc.order_date_ist,
    sc.week_num,
    sc.store_night_cost,
    COALESCE(so.store_night_order_count, 0) AS store_night_order_count,
    CASE
        WHEN COALESCE(so.store_night_order_count, 0) > 0
            THEN sc.store_night_cost / so.store_night_order_count
        ELSE NULL
    END AS allocated_store_cost_per_order
FROM store_nights_calendar sc
LEFT JOIN store_night_orders so
    ON sc.store_id = so.store_id
   AND sc.order_date_ist = so.order_date_ist;

-- Step 6: Master fact view of cleaned DELIVERED orders with refunds, dimensions, and unit economics
-- Note: contribution_margin follows cost_sheet.json:
--   net_revenue = 0.22 * (gmv - discount) + delivery_fee
--   cm = net_revenue - rider_cost - packaging_cost - night_store_cost_alloc
-- We also expose cm_net_of_refunds = cm - (0.22 * refund_gmv_pos) as a conservative sensitivity check.
CREATE OR REPLACE VIEW orders_delivered_enriched AS
SELECT
    o.order_id,
    o.customer_id,
    o.store_id,
    o.rider_id,
    o.city,
    o.created_at_ist,
    CAST(o.created_at_ist AS DATE) AS order_date_ist,
    CAST(EXTRACT('hour' FROM o.created_at_ist) AS INTEGER) AS hour_ist,
    1 + CAST(FLOOR(DATEDIFF('day', DATE '2026-08-03', CAST(o.created_at_ist AS DATE)) / 7) AS INTEGER) AS week_num,
    (o.created_at_ist >= TIMESTAMP '2026-09-28 00:00:00') AS since_launch,
    (EXTRACT('hour' FROM o.created_at_ist) BETWEEN 0 AND 3) AS is_night,
    CASE
        WHEN EXTRACT('hour' FROM o.created_at_ist) BETWEEN 0 AND 3 THEN 'Night'
        ELSE 'Day'
    END AS day_part,
    CASE
        WHEN EXTRACT('hour' FROM o.created_at_ist) BETWEEN 0 AND 1   THEN '00-02 (Midnight)'
        WHEN EXTRACT('hour' FROM o.created_at_ist) BETWEEN 2 AND 3   THEN '02-04 (Late Night)'
        WHEN EXTRACT('hour' FROM o.created_at_ist) BETWEEN 6 AND 11  THEN '06-12 (Morning)'
        WHEN EXTRACT('hour' FROM o.created_at_ist) BETWEEN 12 AND 16 THEN '12-17 (Afternoon)'
        WHEN EXTRACT('hour' FROM o.created_at_ist) BETWEEN 17 AND 21 THEN '17-22 (Evening Peak)'
        WHEN EXTRACT('hour' FROM o.created_at_ist) BETWEEN 22 AND 23 THEN '22-24 (Pre-Midnight)'
        ELSE 'Other'
    END AS hour_band,
    o.source_system,
    o.is_utc_raw,
    o.gmv,
    o.discount,
    o.delivery_fee,
    o.promo_code,
    o.promised_minutes,
    o.delivered_minutes,
    (o.delivered_minutes <= o.promised_minutes) AS is_on_time,
    COALESCE(r.refund_gmv_pos, 0.0) AS refund_gmv,
    (COALESCE(r.refund_count, 0) > 0) AS is_refunded,
    (o.gmv - COALESCE(r.refund_gmv_pos, 0.0)) AS net_gmv,
    s.night_enabled,
    e.experiment_group,
    c.signup_date,
    -- Unit economics per cost_sheet.json
    p.gross_margin_on_goods * (o.gmv - o.discount) + o.delivery_fee AS net_revenue,
    cr.rider_cost_per_order AS rider_cost,
    p.packaging_cost_per_order AS packaging_cost,
    CASE
        WHEN o.created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
         AND EXTRACT('hour' FROM o.created_at_ist) BETWEEN 0 AND 3
            THEN COALESCE(sn.allocated_store_cost_per_order, 0.0)
        ELSE 0.0
    END AS night_store_cost,
    (p.gross_margin_on_goods * (o.gmv - o.discount) + o.delivery_fee)
        - cr.rider_cost_per_order
        - p.packaging_cost_per_order
        - CASE
            WHEN o.created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
             AND EXTRACT('hour' FROM o.created_at_ist) BETWEEN 0 AND 3
                THEN COALESCE(sn.allocated_store_cost_per_order, 0.0)
            ELSE 0.0
          END AS contribution_margin,
    -- Sensitivity: deducting gross margin lost on refunded GMV
    (p.gross_margin_on_goods * (o.gmv - o.discount) + o.delivery_fee)
        - (p.gross_margin_on_goods * COALESCE(r.refund_gmv_pos, 0.0))
        - cr.rider_cost_per_order
        - p.packaging_cost_per_order
        - CASE
            WHEN o.created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
             AND EXTRACT('hour' FROM o.created_at_ist) BETWEEN 0 AND 3
                THEN COALESCE(sn.allocated_store_cost_per_order, 0.0)
            ELSE 0.0
          END AS cm_net_of_refund_margin
FROM orders_clean_all_statuses o
LEFT JOIN refunds_by_order r ON o.order_id = r.base_order_id
LEFT JOIN raw_stores s ON o.store_id = s.store_id
LEFT JOIN raw_experiment e ON o.customer_id = e.customer_id
LEFT JOIN raw_customers c ON o.customer_id = c.customer_id
LEFT JOIN cost_rider_by_hour cr ON CAST(EXTRACT('hour' FROM o.created_at_ist) AS INTEGER) = cr.hour_ist
LEFT JOIN store_night_cost_alloc sn
    ON o.store_id = sn.store_id
   AND CAST(o.created_at_ist AS DATE) = sn.order_date_ist
   AND EXTRACT('hour' FROM o.created_at_ist) BETWEEN 0 AND 3
CROSS JOIN cost_params p
WHERE o.status = 'DELIVERED';
