-- =============================================================================
-- Zippto Night Owl - 02_12_questions.sql (DuckDB SQL)
-- Exact, auditable queries for all 12 business questions (run after 01_cleaning_and_views.sql).
-- =============================================================================

-- Q1: How many delivered orders are there after cleaning (all 16 weeks)?
SELECT COUNT(*) AS delivered_orders_all_16_weeks
FROM orders_delivered_enriched;

-- Q2: Net GMV (GMV minus refunds) by city since launch, ranked.
SELECT
    RANK() OVER (ORDER BY SUM(net_gmv) DESC) AS city_rank,
    city,
    COUNT(*) AS orders,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(refund_gmv), 2) AS refunded_gmv,
    ROUND(SUM(net_gmv), 2) AS net_gmv
FROM orders_delivered_enriched
WHERE since_launch
GROUP BY city
ORDER BY city_rank;

-- Q3: Share of orders since launch that are night orders (%).
SELECT
    SUM(CASE WHEN is_night THEN 1 ELSE 0 END) AS night_orders,
    COUNT(*) AS total_orders_since_launch,
    ROUND(100.0 * SUM(CASE WHEN is_night THEN 1 ELSE 0 END) / COUNT(*), 4) AS night_order_share_pct
FROM orders_delivered_enriched
WHERE since_launch;

-- Q4: Average order value (GMV) of night and of day orders since launch.
SELECT
    day_part,
    COUNT(*) AS orders,
    ROUND(AVG(gmv), 2) AS aov_gross_gmv,
    ROUND(AVG(net_gmv), 2) AS aov_net_gmv
FROM orders_delivered_enriched
WHERE since_launch
GROUP BY day_part
ORDER BY day_part DESC;

-- Q5: On-time % (delivered within promised minutes) for night and day orders since launch.
SELECT
    day_part,
    COUNT(*) AS orders,
    SUM(CASE WHEN is_on_time THEN 1 ELSE 0 END) AS on_time_orders,
    ROUND(100.0 * AVG(CASE WHEN is_on_time THEN 1.0 ELSE 0.0 END), 2) AS on_time_pct,
    ROUND(AVG(delivered_minutes), 2) AS avg_delivered_min,
    ROUND(AVG(promised_minutes), 2) AS avg_promised_min
FROM orders_delivered_enriched
WHERE since_launch
GROUP BY day_part
ORDER BY day_part DESC;

-- Q6: Contribution margin per order for night and day orders since launch
-- (net revenue after discounts, minus rider, packaging, and night store cost incl. 0-order store-nights).
WITH night_store_total AS (
    SELECT
        COUNT(*) AS total_store_nights,
        SUM(CASE WHEN store_night_order_count = 0 THEN 1 ELSE 0 END) AS zero_order_store_nights,
        SUM(store_night_cost) AS total_night_store_cost
    FROM store_night_cost_alloc
)
SELECT
    d.day_part,
    COUNT(*) AS orders,
    ROUND(AVG(d.net_revenue), 2) AS avg_net_revenue,
    ROUND(AVG(d.rider_cost), 2) AS avg_rider_cost,
    ROUND(AVG(d.packaging_cost), 2) AS avg_packaging_cost,
    ROUND(
        CASE WHEN d.day_part = 'Night' THEN n.total_night_store_cost / COUNT(*) ELSE 0.0 END,
        2
    ) AS avg_night_store_cost_incl_zero_nights,
    ROUND(
        (SUM(d.net_revenue - d.rider_cost - d.packaging_cost)
            - CASE WHEN d.day_part = 'Night' THEN n.total_night_store_cost ELSE 0.0 END) / COUNT(*),
        2
    ) AS cm_per_order,
    ROUND(
        SUM(d.net_revenue - d.rider_cost - d.packaging_cost)
            - CASE WHEN d.day_part = 'Night' THEN n.total_night_store_cost ELSE 0.0 END,
        2
    ) AS total_cm,
    ROUND(
        (SUM(d.cm_net_of_refund_margin)) / COUNT(*),
        2
    ) AS cm_per_order_net_of_refund_margin
FROM orders_delivered_enriched d
CROSS JOIN night_store_total n
WHERE d.since_launch
GROUP BY d.day_part, n.total_night_store_cost
ORDER BY d.day_part DESC;

-- Q7: Which city has the most negative contribution margin per night order?
WITH city_store_cost AS (
    SELECT
        city,
        COUNT(*) AS total_store_nights,
        SUM(store_night_cost) AS total_night_store_cost
    FROM store_night_cost_alloc
    GROUP BY city
)
SELECT
    d.city,
    COUNT(*) AS night_orders,
    ROUND(AVG(d.gmv), 2) AS aov_gmv,
    ROUND(AVG(d.net_revenue), 2) AS avg_net_revenue,
    ROUND(AVG(d.rider_cost), 2) AS avg_rider_cost,
    ROUND(AVG(d.packaging_cost), 2) AS avg_packaging_cost,
    ROUND(cs.total_night_store_cost / COUNT(*), 2) AS avg_night_store_cost,
    ROUND(
        (SUM(d.net_revenue - d.rider_cost - d.packaging_cost) - cs.total_night_store_cost) / COUNT(*),
        2
    ) AS cm_per_night_order,
    ROUND(
        SUM(d.net_revenue - d.rider_cost - d.packaging_cost) - cs.total_night_store_cost,
        2
    ) AS total_night_cm
FROM orders_delivered_enriched d
JOIN city_store_cost cs ON d.city = cs.city
WHERE d.since_launch AND d.is_night
GROUP BY d.city, cs.total_night_store_cost
ORDER BY cm_per_night_order ASC;

-- Q8: Night repeat rate: of customers with >=1 night order since launch, what % placed 2+?
WITH cust_night AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM orders_delivered_enriched
    WHERE since_launch AND is_night
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS night_customers,
    SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) AS repeat_night_customers,
    ROUND(100.0 * SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_repeat_rate_pct
FROM cust_night;

-- Q9: Refund rate (refunded GMV as % of GMV) for night and day orders since launch.
SELECT
    day_part,
    COUNT(*) AS orders,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(refund_gmv), 2) AS refunded_gmv,
    ROUND(100.0 * SUM(refund_gmv) / SUM(gmv), 2) AS refund_rate_pct,
    ROUND(100.0 * AVG(CASE WHEN is_refunded THEN 1.0 ELSE 0.0 END), 2) AS refunded_order_pct
FROM orders_delivered_enriched
WHERE since_launch
GROUP BY day_part
ORDER BY day_part DESC;

-- Q10: How many duplicate order rows did you remove?
SELECT
    (SELECT COUNT(*) FROM raw_orders) - (SELECT COUNT(*) FROM orders_deduped) AS duplicate_order_rows_removed,
    (SELECT COUNT(*) FROM raw_orders) AS raw_rows,
    (SELECT COUNT(*) FROM orders_deduped) AS unique_order_id_rows;

-- Q11: How many raw rows have timestamps stamped in UTC?
SELECT
    COUNT(*) AS raw_utc_rows,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM raw_orders), 2) AS pct_of_raw_rows
FROM orders_standardized
WHERE is_utc_raw;

-- Q12: Experiment: night orders per assigned user in free_delivery vs control since launch, and % lift.
WITH assigned AS (
    SELECT
        e.customer_id,
        e.experiment_group,
        COALESCE(o.night_orders, 0) AS night_orders
    FROM raw_experiment e
    LEFT JOIN (
        SELECT customer_id, COUNT(*) AS night_orders
        FROM orders_delivered_enriched
        WHERE since_launch AND is_night
        GROUP BY customer_id
    ) o ON e.customer_id = o.customer_id
),
grp AS (
    SELECT
        experiment_group,
        COUNT(*) AS assigned_users,
        SUM(night_orders) AS total_night_orders,
        AVG(night_orders) AS night_orders_per_user
    FROM assigned
    GROUP BY experiment_group
)
SELECT
    f.assigned_users AS free_delivery_users,
    f.total_night_orders AS free_delivery_night_orders,
    ROUND(f.night_orders_per_user, 6) AS free_delivery_orders_per_user,
    c.assigned_users AS control_users,
    c.total_night_orders AS control_night_orders,
    ROUND(c.night_orders_per_user, 6) AS control_orders_per_user,
    ROUND(100.0 * (f.night_orders_per_user - c.night_orders_per_user) / c.night_orders_per_user, 2) AS pct_lift
FROM grp f
CROSS JOIN grp c
WHERE f.experiment_group = 'free_delivery'
  AND c.experiment_group = 'control';
