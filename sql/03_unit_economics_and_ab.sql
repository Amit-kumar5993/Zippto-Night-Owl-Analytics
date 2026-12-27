-- =============================================================================
-- Zippto Night Owl - 03_unit_economics_and_ab.sql (DuckDB SQL)
-- Detailed P&L breakdowns (hour band, city, week) and experiment readout tables.
-- =============================================================================

-- 1. M1 Data Quality Audit Summary
SELECT
    'raw_total' AS metric, COUNT(*) AS row_count FROM raw_orders
UNION ALL SELECT 'raw_utc_rows (legacy_pos)', COUNT(*) FROM orders_standardized WHERE is_utc_raw
UNION ALL SELECT 'raw_non_canonical_city_spelling', COUNT(*) FROM orders_standardized WHERE city_raw <> city
UNION ALL SELECT 'raw_duplicate_order_id_rows', COUNT(*) - COUNT(DISTINCT order_id) FROM raw_orders
UNION ALL SELECT 'after_dedup_unique_order_id', COUNT(*) FROM orders_deduped
UNION ALL SELECT 'removed_test_orders_after_dedup', COUNT(*) FROM orders_deduped WHERE is_test = TRUE
UNION ALL SELECT 'clean_all_statuses', COUNT(*) FROM orders_clean_all_statuses
UNION ALL SELECT 'clean_refund_rows_linked', COUNT(*) FROM orders_clean_all_statuses WHERE status = 'REFUNDED'
UNION ALL SELECT 'clean_cancelled_rows', COUNT(*) FROM orders_clean_all_statuses WHERE status = 'CANCELLED'
UNION ALL SELECT 'clean_delivered_all_16w', COUNT(*) FROM orders_delivered_enriched
UNION ALL SELECT 'clean_delivered_since_launch', COUNT(*) FROM orders_delivered_enriched WHERE since_launch;

-- 2. M2 Unit Economics by Hour Band (Since Launch)
SELECT
    hour_band,
    day_part,
    COUNT(*) AS orders,
    ROUND(AVG(gmv), 2) AS aov_gmv,
    ROUND(AVG(discount), 2) AS avg_discount,
    ROUND(AVG(delivery_fee), 2) AS avg_delivery_fee,
    ROUND(AVG(0.22 * (gmv - discount)), 2) AS avg_goods_margin,
    ROUND(AVG(net_revenue), 2) AS avg_net_revenue,
    ROUND(AVG(rider_cost), 2) AS avg_rider_cost,
    ROUND(AVG(packaging_cost), 2) AS avg_packaging_cost,
    ROUND(AVG(night_store_cost), 2) AS avg_night_store_cost,
    ROUND(AVG(contribution_margin), 2) AS cm_per_order,
    ROUND(SUM(contribution_margin), 2) AS total_cm,
    ROUND(100.0 * AVG(CASE WHEN is_on_time THEN 1.0 ELSE 0.0 END), 2) AS on_time_pct,
    ROUND(100.0 * SUM(refund_gmv) / SUM(gmv), 2) AS refund_rate_pct
FROM orders_delivered_enriched
WHERE since_launch
GROUP BY hour_band, day_part
ORDER BY MIN(hour_ist);

-- 3. M2 Unit Economics by City x Day Part (Since Launch)
SELECT
    city,
    day_part,
    COUNT(*) AS orders,
    ROUND(AVG(gmv), 2) AS aov_gmv,
    ROUND(AVG(discount), 2) AS avg_discount,
    ROUND(AVG(delivery_fee), 2) AS avg_delivery_fee,
    ROUND(AVG(net_revenue), 2) AS avg_net_revenue,
    ROUND(AVG(rider_cost), 2) AS avg_rider_cost,
    ROUND(AVG(packaging_cost), 2) AS avg_packaging_cost,
    ROUND(AVG(night_store_cost), 2) AS avg_night_store_cost,
    ROUND(AVG(contribution_margin), 2) AS cm_per_order,
    ROUND(SUM(contribution_margin), 2) AS total_cm
FROM orders_delivered_enriched
WHERE since_launch
GROUP BY city, day_part
ORDER BY day_part DESC, cm_per_order ASC;

-- 4. M2 Unit Economics by Store (Night Orders Since Launch)
WITH store_night_agg AS (
    SELECT
        city,
        store_id,
        COUNT(*) AS total_nights,
        SUM(store_night_cost) AS total_store_cost
    FROM store_night_cost_alloc
    GROUP BY city, store_id
)
SELECT
    sn.city,
    sn.store_id,
    COUNT(d.order_id) AS night_orders,
    sn.total_nights,
    ROUND(COUNT(d.order_id) * 1.0 / sn.total_nights, 2) AS orders_per_store_night,
    ROUND(AVG(d.gmv), 2) AS aov_gmv,
    ROUND(AVG(d.net_revenue), 2) AS avg_net_revenue,
    ROUND(AVG(d.rider_cost), 2) AS avg_rider_cost,
    ROUND(AVG(d.packaging_cost), 2) AS avg_packaging_cost,
    ROUND(sn.total_store_cost / NULLIF(COUNT(d.order_id), 0), 2) AS avg_store_cost,
    ROUND((SUM(d.net_revenue - d.rider_cost - d.packaging_cost) - sn.total_store_cost) / NULLIF(COUNT(d.order_id), 0), 2) AS cm_per_order,
    ROUND(SUM(d.net_revenue - d.rider_cost - d.packaging_cost) - sn.total_store_cost, 2) AS total_cm
FROM store_night_agg sn
LEFT JOIN orders_delivered_enriched d
    ON sn.store_id = d.store_id
   AND d.since_launch AND d.is_night
GROUP BY sn.city, sn.store_id, sn.total_nights, sn.total_store_cost
ORDER BY cm_per_order ASC;

-- 5. M4 Weekly Experiment Cohort & Novelty Check (Weeks 9-16)
WITH assigned AS (
    SELECT customer_id, experiment_group FROM raw_experiment
),
weeks AS (
    SELECT DISTINCT week_num FROM launch_calendar ORDER BY week_num
),
wk_orders AS (
    SELECT
        customer_id,
        week_num,
        COUNT(*) AS night_orders,
        SUM(gmv) AS night_gmv,
        SUM(contribution_margin) AS night_cm
    FROM orders_delivered_enriched
    WHERE since_launch AND is_night
    GROUP BY 1, 2
)
SELECT
    w.week_num,
    a.experiment_group,
    COUNT(*) AS assigned_users,
    SUM(CASE WHEN COALESCE(o.night_orders, 0) > 0 THEN 1 ELSE 0 END) AS active_night_users,
    ROUND(100.0 * AVG(CASE WHEN COALESCE(o.night_orders, 0) > 0 THEN 1.0 ELSE 0.0 END), 3) AS conversion_pct,
    SUM(COALESCE(o.night_orders, 0)) AS night_orders,
    ROUND(AVG(COALESCE(o.night_orders, 0)), 5) AS night_orders_per_user,
    ROUND(SUM(COALESCE(o.night_gmv, 0)) / NULLIF(SUM(COALESCE(o.night_orders, 0)), 0), 2) AS aov_gmv,
    ROUND(SUM(COALESCE(o.night_cm, 0)) / NULLIF(SUM(COALESCE(o.night_orders, 0)), 0), 2) AS cm_per_order,
    ROUND(SUM(COALESCE(o.night_cm, 0)) / COUNT(*), 4) AS cm_per_user
FROM assigned a
CROSS JOIN weeks w
LEFT JOIN wk_orders o
    ON a.customer_id = o.customer_id AND w.week_num = o.week_num
GROUP BY w.week_num, a.experiment_group
ORDER BY w.week_num, a.experiment_group;
