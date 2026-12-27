"""Master reproducible analytics pipeline for Zippto Night Owl.

Runs canonical DuckDB SQL files (sql/01_cleaning_and_views.sql, sql/02_12_questions.sql,
sql/03_unit_economics_and_ab.sql), performs full statistical testing for M4 (SRM,
covariate balance, ITT treatment effects with Welch t-test / z-test / 95% CIs,
weekly novelty trend regression, day-order cannibalization check, habit formation),
prints verified results, and exports compact CSV/JSON artifacts to data/processed/
for the dashboard, notebook, and PDF report.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = ROOT / "sql"
OUT_DIR = ROOT / "data" / "processed"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def welch_diff(x_t: np.ndarray, x_c: np.ndarray, label: str, unit: str = "") -> dict:
    """Two-sample Welch t-test for treatment minus control difference + 95% CI."""
    n_t, n_c = len(x_t), len(x_c)
    m_t, m_c = float(np.mean(x_t)), float(np.mean(x_c))
    v_t, v_c = float(np.var(x_t, ddof=1)), float(np.var(x_c, ddof=1))
    diff = m_t - m_c
    se = math.sqrt(v_t / n_t + v_c / n_c)
    # Welch-Satterthwaite degrees of freedom
    df_num = (v_t / n_t + v_c / n_c) ** 2
    df_den = ((v_t / n_t) ** 2) / (n_t - 1) + ((v_c / n_c) ** 2) / (n_c - 1)
    df = df_num / df_den if df_den > 0 else n_t + n_c - 2
    t_stat = diff / se if se > 0 else 0.0
    p_val = float(2 * stats.t.sf(abs(t_stat), df))
    t_crit = float(stats.t.ppf(0.975, df))
    ci_lo, ci_hi = diff - t_crit * se, diff + t_crit * se
    lift_pct = (100.0 * diff / m_c) if m_c != 0 else float("nan")
    return {
        "metric": label,
        "unit": unit,
        "n_treat": n_t,
        "n_ctrl": n_c,
        "mean_treat": round(m_t, 6),
        "mean_ctrl": round(m_c, 6),
        "diff": round(diff, 6),
        "se": round(se, 6),
        "ci_low": round(ci_lo, 6),
        "ci_high": round(ci_hi, 6),
        "lift_pct": round(lift_pct, 2) if not math.isnan(lift_pct) else None,
        "t_stat": round(t_stat, 4),
        "p_value": p_val,
    }


def prop_diff(k_t: int, n_t: int, k_c: int, n_c: int, label: str) -> dict:
    """Two-proportion z-test (unpooled SE for CI, pooled SE for z/p)."""
    p_t, p_c = k_t / n_t, k_c / n_c
    diff = p_t - p_c
    p_pool = (k_t + k_c) / (n_t + n_c)
    se_pool = math.sqrt(p_pool * (1 - p_pool) * (1 / n_t + 1 / n_c))
    se_unpool = math.sqrt(p_t * (1 - p_t) / n_t + p_c * (1 - p_c) / n_c)
    z = diff / se_pool if se_pool > 0 else 0.0
    p_val = float(2 * stats.norm.sf(abs(z)))
    z_crit = float(stats.norm.ppf(0.975))
    return {
        "metric": label,
        "unit": "proportion",
        "n_treat": n_t,
        "n_ctrl": n_c,
        "k_treat": int(k_t),
        "k_ctrl": int(k_c),
        "mean_treat": round(p_t, 6),
        "mean_ctrl": round(p_c, 6),
        "diff": round(diff, 6),
        "ci_low": round(diff - z_crit * se_unpool, 6),
        "ci_high": round(diff + z_crit * se_unpool, 6),
        "lift_pct": round(100.0 * diff / p_c, 2) if p_c > 0 else None,
        "z_stat": round(z, 4),
        "p_value": p_val,
    }


def split_sql_statements(sql_text: str) -> list[str]:
    """Split a SQL script into individual statements, stripping pure comment blocks."""
    stmts = []
    for chunk in sql_text.split(";"):
        lines = [ln for ln in chunk.splitlines() if ln.strip() and not ln.strip().startswith("--")]
        if lines:
            stmts.append(chunk.strip())
    return stmts


def main() -> None:
    con = duckdb.connect(database=":memory:")

    # 1. Load cleaning & canonical views directly from SQL file
    sql_01 = (SQL_DIR / "01_cleaning_and_views.sql").read_text(encoding="utf-8")
    con.execute(sql_01)
    print("[OK] Executed sql/01_cleaning_and_views.sql")

    # 2. Execute all 12 questions directly from sql/02_12_questions.sql
    sql_02 = (SQL_DIR / "02_12_questions.sql").read_text(encoding="utf-8")
    q_stmts = split_sql_statements(sql_02)
    assert len(q_stmts) == 12, f"Expected 12 SQL statements, got {len(q_stmts)}"

    q_results = {}
    print("\n================ THE 12 QUESTIONS ================")
    for i, stmt in enumerate(q_stmts, start=1):
        df = con.execute(stmt).fetchdf()
        q_results[f"Q{i}"] = df.to_dict(orient="records")
        print(f"\n--- Q{i} ---")
        print(df.to_string(index=False))

    # 3. Execute sql/03_unit_economics_and_ab.sql
    sql_03 = (SQL_DIR / "03_unit_economics_and_ab.sql").read_text(encoding="utf-8")
    s3_stmts = split_sql_statements(sql_03)
    m1_audit = con.execute(s3_stmts[0]).fetchdf()
    m2_hour_band = con.execute(s3_stmts[1]).fetchdf()
    m2_city_daypart = con.execute(s3_stmts[2]).fetchdf()
    m2_store_night = con.execute(s3_stmts[3]).fetchdf()
    m4_weekly = con.execute(s3_stmts[4]).fetchdf()

    m1_audit.to_csv(OUT_DIR / "m1_audit.csv", index=False)
    m2_hour_band.to_csv(OUT_DIR / "m2_hour_band.csv", index=False)
    m2_city_daypart.to_csv(OUT_DIR / "m2_city_daypart.csv", index=False)
    m2_store_night.to_csv(OUT_DIR / "m2_store_night.csv", index=False)
    m4_weekly.to_csv(OUT_DIR / "m4_weekly_experiment.csv", index=False)

    # Extra M1 diagnostics (city spelling breakdown, duplicate overlap, UTC misclassification, refund lag)
    city_spellings = con.execute("""
        SELECT city_raw, city AS city_canonical, COUNT(*) AS raw_rows,
               ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM raw_orders), 2) AS pct
        FROM orders_standardized
        GROUP BY 1, 2
        ORDER BY 2, 3 DESC
    """).fetchdf()
    city_spellings.to_csv(OUT_DIR / "m1_city_spellings.csv", index=False)

    dup_breakdown = con.execute("""
        WITH dup_raw AS (
            SELECT *,
                   ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY CASE WHEN source_system = 'app' THEN 0 ELSE 1 END, created_at_raw) AS rn
            FROM orders_standardized
        )
        SELECT status, is_test, source_system, COUNT(*) AS dup_rows_removed
        FROM dup_raw WHERE rn > 1
        GROUP BY 1, 2, 3 ORDER BY 1, 2, 3
    """).fetchdf()
    dup_breakdown.to_csv(OUT_DIR / "m1_dup_breakdown.csv", index=False)

    utc_impact = con.execute("""
        WITH post AS (
            SELECT
                (EXTRACT('hour' FROM created_at_ist) BETWEEN 0 AND 3) AS ist_is_night,
                (EXTRACT('hour' FROM STRPTIME(REPLACE(REPLACE(created_at_raw, 'T', ' '), 'Z', ''), '%Y-%m-%d %H:%M:%S')) BETWEEN 0 AND 3) AS raw_is_night,
                is_utc_raw
            FROM orders_clean_all_statuses
            WHERE status = 'DELIVERED'
              AND created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
        )
        SELECT raw_is_night, ist_is_night, COUNT(*) AS delivered_orders
        FROM post
        GROUP BY 1, 2 ORDER BY 1, 2
    """).fetchdf()

    refund_lag = con.execute("""
        SELECT
            COUNT(*) AS total_refunds,
            MIN(DATEDIFF('minute', o.created_at_ist, r.created_at_ist)) AS min_lag_min,
            MAX(DATEDIFF('minute', o.created_at_ist, r.created_at_ist)) AS max_lag_min,
            SUM(CASE WHEN EXTRACT('hour' FROM o.created_at_ist) BETWEEN 0 AND 3 THEN 1 ELSE 0 END) AS parent_night_refunds,
            SUM(CASE WHEN EXTRACT('hour' FROM r.created_at_ist) BETWEEN 0 AND 3 THEN 1 ELSE 0 END) AS naive_refund_ts_night_rows,
            SUM(CASE WHEN (EXTRACT('hour' FROM o.created_at_ist) BETWEEN 0 AND 3) AND NOT (EXTRACT('hour' FROM r.created_at_ist) BETWEEN 0 AND 3) THEN 1 ELSE 0 END) AS night_refunds_shifted_to_day,
            SUM(CASE WHEN NOT (EXTRACT('hour' FROM o.created_at_ist) BETWEEN 0 AND 3) AND (EXTRACT('hour' FROM r.created_at_ist) BETWEEN 0 AND 3) THEN 1 ELSE 0 END) AS day_refunds_shifted_to_night
        FROM orders_clean_all_statuses r
        JOIN orders_clean_all_statuses o ON REPLACE(r.order_id, '-R', '') = o.order_id AND o.status = 'DELIVERED'
        WHERE r.status = 'REFUNDED'
    """).fetchdf()

    # Compact dashboard cube (city x week x hour_band x day_part x experiment_group)
    # Plus store-level drill-down cube and customer repeat summary!
    dash_cube = con.execute("""
        SELECT
            city,
            week_num,
            since_launch,
            day_part,
            hour_band,
            hour_ist,
            experiment_group,
            COUNT(*) AS orders,
            COUNT(DISTINCT customer_id) AS unique_customers,
            SUM(gmv) AS gmv,
            SUM(discount) AS discount,
            SUM(delivery_fee) AS delivery_fee,
            SUM(refund_gmv) AS refund_gmv,
            SUM(CASE WHEN is_refunded THEN 1 ELSE 0 END) AS refunded_orders,
            SUM(CASE WHEN is_on_time THEN 1 ELSE 0 END) AS on_time_orders,
            SUM(delivered_minutes) AS sum_delivered_min,
            SUM(net_revenue) AS net_revenue,
            SUM(rider_cost) AS rider_cost,
            SUM(packaging_cost) AS packaging_cost,
            SUM(night_store_cost) AS night_store_cost,
            SUM(contribution_margin) AS contribution_margin,
            SUM(cm_net_of_refund_margin) AS cm_net_of_refund_margin
        FROM orders_delivered_enriched
        GROUP BY 1, 2, 3, 4, 5, 6, 7
    """).fetchdf()
    dash_cube.to_csv(OUT_DIR / "dashboard_cube.csv", index=False)

    # Hourly curve (since launch)
    hourly_curve = con.execute("""
        SELECT
            hour_ist,
            day_part,
            COUNT(*) AS orders,
            ROUND(AVG(gmv), 2) AS aov_gmv,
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
        GROUP BY 1, 2
        ORDER BY 1
    """).fetchdf()
    hourly_curve.to_csv(OUT_DIR / "m2_hourly_curve.csv", index=False)

    # Weekly trend (all 16 weeks, Day vs Night)
    weekly_all = con.execute("""
        SELECT
            week_num,
            since_launch,
            day_part,
            COUNT(*) AS orders,
            ROUND(SUM(gmv), 2) AS gross_gmv,
            ROUND(SUM(net_gmv), 2) AS net_gmv,
            ROUND(AVG(gmv), 2) AS aov_gmv,
            ROUND(AVG(contribution_margin), 2) AS cm_per_order,
            ROUND(SUM(contribution_margin), 2) AS total_cm,
            ROUND(100.0 * AVG(CASE WHEN is_on_time THEN 1.0 ELSE 0.0 END), 2) AS on_time_pct,
            ROUND(100.0 * SUM(refund_gmv) / SUM(gmv), 2) AS refund_rate_pct
        FROM orders_delivered_enriched
        GROUP BY 1, 2, 3
        ORDER BY 1, 3
    """).fetchdf()
    weekly_all.to_csv(OUT_DIR / "weekly_trend_all16w.csv", index=False)

    # Repeat rate by city & experiment group (since launch, night) for dashboard drill-down
    repeat_by_city_exp = con.execute("""
        WITH cust AS (
            SELECT
                city,
                experiment_group,
                customer_id,
                COUNT(*) AS night_orders
            FROM orders_delivered_enriched
            WHERE since_launch AND is_night
            GROUP BY 1, 2, 3
        )
        SELECT
            city,
            experiment_group,
            COUNT(*) AS night_customers,
            SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) AS repeat_customers,
            ROUND(100.0 * SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS repeat_rate_pct
        FROM cust
        GROUP BY 1, 2
        ORDER BY 1, 2
    """).fetchdf()
    repeat_by_city_exp.to_csv(OUT_DIR / "repeat_by_city_exp.csv", index=False)

    # Repeat rate overall by city (note: a customer ordering in multiple cities? Check!)
    multi_city_cust = con.execute("""
        SELECT COUNT(*) AS cnt FROM (
            SELECT customer_id FROM orders_delivered_enriched GROUP BY 1 HAVING COUNT(DISTINCT city) > 1
        )
    """).fetchone()[0]
    print(f"\n[CHECK] Customers ordering from >1 city: {multi_city_cust}")

    # Store-night order count distribution + check zero-order store-nights
    store_night_stats = con.execute("""
        SELECT
            COUNT(*) AS total_store_nights,
            SUM(CASE WHEN store_night_order_count = 0 THEN 1 ELSE 0 END) AS zero_order_store_nights,
            SUM(store_night_cost) AS total_night_store_cost,
            MIN(store_night_order_count) AS min_orders,
            MEDIAN(store_night_order_count) AS median_orders,
            MAX(store_night_order_count) AS max_orders,
            ROUND(AVG(store_night_order_count), 2) AS mean_orders
        FROM store_night_cost_alloc
    """).fetchdf()
    print("\n--- STORE-NIGHT COVERAGE ---")
    print(store_night_stats.to_string(index=False))

    # Break-even orders per store-night calculation (at control ₹25 fee vs free_delivery ₹0 fee)
    breakeven = con.execute("""
        SELECT
            experiment_group,
            city,
            COUNT(*) AS night_orders,
            ROUND(AVG(gmv), 2) AS aov_gmv,
            ROUND(AVG(discount), 2) AS avg_discount,
            ROUND(AVG(delivery_fee), 2) AS avg_fee,
            ROUND(AVG(net_revenue - rider_cost - packaging_cost), 2) AS var_cm_per_order,
            ROUND(CASE WHEN AVG(net_revenue - rider_cost - packaging_cost) > 0
                  THEN 2300.0 / AVG(net_revenue - rider_cost - packaging_cost)
                  ELSE NULL END, 1) AS breakeven_orders_per_store_night,
            ROUND(COUNT(*) / 224.0, 1) AS actual_orders_per_store_night
        FROM orders_delivered_enriched
        WHERE since_launch AND is_night
        GROUP BY 1, 2
        ORDER BY 2, 1
    """).fetchdf()
    breakeven.to_csv(OUT_DIR / "m2_breakeven.csv", index=False)
    print("\n--- BREAK-EVEN VARIABLE CM BY CITY x EXPERIMENT ---")
    print(breakeven.to_string(index=False))

    # Also overall variable CM (before fixed store cost) by experiment group & fee
    var_cm_overall = con.execute("""
        SELECT
            experiment_group,
            COUNT(*) AS night_orders,
            ROUND(AVG(gmv), 2) AS aov_gmv,
            ROUND(AVG(discount), 2) AS avg_discount,
            ROUND(AVG(delivery_fee), 2) AS avg_fee,
            ROUND(AVG(net_revenue), 2) AS avg_net_rev,
            ROUND(AVG(rider_cost), 2) AS avg_rider,
            ROUND(AVG(packaging_cost), 2) AS avg_pkg,
            ROUND(AVG(net_revenue - rider_cost - packaging_cost), 2) AS var_cm_per_order,
            ROUND(AVG(night_store_cost), 2) AS avg_store_cost,
            ROUND(AVG(contribution_margin), 2) AS cm_per_order
        FROM orders_delivered_enriched
        WHERE since_launch AND is_night
        GROUP BY 1
        ORDER BY 1
    """).fetchdf()
    print("\n--- NIGHT UNIT ECONOMICS BY EXPERIMENT GROUP ---")
    print(var_cm_overall.to_string(index=False))

    # Check Cancelled night orders sensitivity
    cancel_stats = con.execute("""
        SELECT
            (created_at_ist >= TIMESTAMP '2026-09-28 00:00:00') AS since_launch,
            CASE WHEN EXTRACT('hour' FROM created_at_ist) BETWEEN 0 AND 3 THEN 'Night' ELSE 'Day' END AS day_part,
            COUNT(*) AS cancelled_orders
        FROM orders_clean_all_statuses
        WHERE status = 'CANCELLED'
        GROUP BY 1, 2 ORDER BY 1, 2
    """).fetchdf()
    print("\n--- CANCELLED ORDERS ---")
    print(cancel_stats.to_string(index=False))

    # =========================================================================
    # M4: RIGOROUS EXPERIMENT ANALYSIS
    # =========================================================================
    print("\n================ M4 EXPERIMENT READOUT ================")
    user_df = con.execute("""
        WITH pre AS (
            SELECT
                customer_id,
                COUNT(*) AS pre_orders,
                SUM(gmv) AS pre_gmv,
                SUM(discount) AS pre_discount,
                SUM(refund_gmv) AS pre_refund_gmv,
                SUM(CASE WHEN promo_code IS NOT NULL THEN 1 ELSE 0 END) AS pre_promo_orders
            FROM orders_delivered_enriched
            WHERE NOT since_launch
            GROUP BY 1
        ),
        post_night AS (
            SELECT
                customer_id,
                COUNT(*) AS post_night_orders,
                SUM(gmv) AS post_night_gmv,
                SUM(refund_gmv) AS post_night_refund_gmv,
                SUM(contribution_margin) AS post_night_cm,
                SUM(net_revenue - rider_cost - packaging_cost) AS post_night_var_cm,
                SUM(net_revenue) AS post_night_net_rev,
                SUM(CASE WHEN is_on_time THEN 1 ELSE 0 END) AS post_night_on_time,
                SUM(CASE WHEN week_num BETWEEN 9 AND 10 THEN 1 ELSE 0 END) AS wk9_10_night_orders,
                SUM(CASE WHEN week_num BETWEEN 13 AND 16 THEN 1 ELSE 0 END) AS wk13_16_night_orders
            FROM orders_delivered_enriched
            WHERE since_launch AND is_night
            GROUP BY 1
        ),
        post_day AS (
            SELECT
                customer_id,
                COUNT(*) AS post_day_orders,
                SUM(gmv) AS post_day_gmv,
                SUM(contribution_margin) AS post_day_cm,
                SUM(CASE WHEN week_num BETWEEN 13 AND 16 THEN 1 ELSE 0 END) AS wk13_16_day_orders
            FROM orders_delivered_enriched
            WHERE since_launch AND NOT is_night
            GROUP BY 1
        )
        SELECT
            e.customer_id,
            e.experiment_group,
            c.city,
            DATEDIFF('day', CAST(c.signup_date AS DATE), DATE '2026-09-28') AS tenure_days,
            COALESCE(p.pre_orders, 0) AS pre_orders,
            COALESCE(p.pre_gmv, 0.0) AS pre_gmv,
            COALESCE(p.pre_discount, 0.0) AS pre_discount,
            COALESCE(p.pre_refund_gmv, 0.0) AS pre_refund_gmv,
            COALESCE(p.pre_promo_orders, 0) AS pre_promo_orders,
            COALESCE(n.post_night_orders, 0) AS post_night_orders,
            COALESCE(n.post_night_gmv, 0.0) AS post_night_gmv,
            COALESCE(n.post_night_refund_gmv, 0.0) AS post_night_refund_gmv,
            COALESCE(n.post_night_cm, 0.0) AS post_night_cm,
            COALESCE(n.post_night_var_cm, 0.0) AS post_night_var_cm,
            COALESCE(n.post_night_net_rev, 0.0) AS post_night_net_rev,
            COALESCE(n.post_night_on_time, 0) AS post_night_on_time,
            COALESCE(n.wk9_10_night_orders, 0) AS wk9_10_night_orders,
            COALESCE(n.wk13_16_night_orders, 0) AS wk13_16_night_orders,
            COALESCE(d.post_day_orders, 0) AS post_day_orders,
            COALESCE(d.post_day_gmv, 0.0) AS post_day_gmv,
            COALESCE(d.post_day_cm, 0.0) AS post_day_cm,
            COALESCE(d.wk13_16_day_orders, 0) AS wk13_16_day_orders
        FROM raw_experiment e
        JOIN raw_customers c ON e.customer_id = c.customer_id
        LEFT JOIN pre p ON e.customer_id = p.customer_id
        LEFT JOIN post_night n ON e.customer_id = n.customer_id
        LEFT JOIN post_day d ON e.customer_id = d.customer_id
    """).fetchdf()

    order_night_df = con.execute("""
        SELECT
            order_id, customer_id, city, experiment_group, week_num,
            gmv, discount, delivery_fee, net_revenue, rider_cost, packaging_cost,
            night_store_cost, contribution_margin, refund_gmv,
            (net_revenue - rider_cost - packaging_cost) AS var_cm,
            CAST(is_on_time AS INT) AS is_on_time
        FROM orders_delivered_enriched
        WHERE since_launch AND is_night
    """).fetchdf()

    treat = user_df[user_df["experiment_group"] == "free_delivery"]
    ctrl = user_df[user_df["experiment_group"] == "control"]

    # 1. SRM chi-square test (50/50 split)
    obs = np.array([len(treat), len(ctrl)])
    srm_chi2, srm_p = stats.chisquare(obs)
    print(f"SRM overall: free_delivery={len(treat)}, control={len(ctrl)}, chi2={srm_chi2:.4f}, p={srm_p:.4f}")

    # SRM by city
    srm_city_rows = []
    for city, g in user_df.groupby("city"):
        nt = (g["experiment_group"] == "free_delivery").sum()
        nc = (g["experiment_group"] == "control").sum()
        chi2, pv = stats.chisquare([nt, nc])
        srm_city_rows.append({"city": city, "free_delivery": int(nt), "control": int(nc), "pct_treat": round(100 * nt / (nt + nc), 2), "chi2": round(float(chi2), 4), "p_value": round(float(pv), 4)})
    srm_city_df = pd.DataFrame(srm_city_rows)
    srm_city_df.to_csv(OUT_DIR / "m4_srm_city.csv", index=False)
    print("\nSRM by city:")
    print(srm_city_df.to_string(index=False))

    # City independence chi-square
    ct_city = pd.crosstab(user_df["city"], user_df["experiment_group"])
    chi2_city, p_city, _, _ = stats.chi2_contingency(ct_city)
    print(f"City distribution balance: chi2={chi2_city:.4f}, p={p_city:.4f}")

    # 2. Pre-launch baseline covariate balance (Weeks 1-8)
    balance_rows = [
        welch_diff(treat["tenure_days"].to_numpy(), ctrl["tenure_days"].to_numpy(), "Signup tenure (days)", "days"),
        welch_diff(treat["pre_orders"].to_numpy(), ctrl["pre_orders"].to_numpy(), "Pre-launch orders / user", "orders"),
        welch_diff(treat["pre_gmv"].to_numpy(), ctrl["pre_gmv"].to_numpy(), "Pre-launch GMV / user", "INR"),
        welch_diff(treat["pre_discount"].to_numpy(), ctrl["pre_discount"].to_numpy(), "Pre-launch discount / user", "INR"),
        welch_diff(treat["pre_refund_gmv"].to_numpy(), ctrl["pre_refund_gmv"].to_numpy(), "Pre-launch refund GMV / user", "INR"),
        welch_diff(treat["pre_promo_orders"].to_numpy(), ctrl["pre_promo_orders"].to_numpy(), "Pre-launch promo orders / user", "orders"),
    ]
    balance_df = pd.DataFrame(balance_rows)
    balance_df.to_csv(OUT_DIR / "m4_balance.csv", index=False)
    print("\nPre-launch baseline balance:")
    print(balance_df[["metric", "mean_treat", "mean_ctrl", "diff", "lift_pct", "p_value"]].to_string(index=False))

    # 3. Primary & Secondary Treatment Effects (ITT + Conditional Order-level)
    treat_ord = order_night_df[order_night_df["experiment_group"] == "free_delivery"]
    ctrl_ord = order_night_df[order_night_df["experiment_group"] == "control"]

    treat_active = treat[treat["post_night_orders"] > 0]
    ctrl_active = ctrl[ctrl["post_night_orders"] > 0]

    effects = [
        # ITT user-level
        prop_diff((treat["post_night_orders"] > 0).sum(), len(treat), (ctrl["post_night_orders"] > 0).sum(), len(ctrl), "Night conversion (≥1 order)"),
        welch_diff(treat["post_night_orders"].to_numpy(), ctrl["post_night_orders"].to_numpy(), "Night orders / assigned user (Q12)", "orders"),
        welch_diff(treat["post_night_gmv"].to_numpy(), ctrl["post_night_gmv"].to_numpy(), "Night GMV / assigned user", "INR"),
        welch_diff(treat["post_night_cm"].to_numpy(), ctrl["post_night_cm"].to_numpy(), "Night CM / assigned user", "INR"),
        welch_diff(treat["post_night_var_cm"].to_numpy(), ctrl["post_night_var_cm"].to_numpy(), "Night variable CM / assigned user", "INR"),
        # Day spillover / cannibalization & Total
        welch_diff(treat["post_day_orders"].to_numpy(), ctrl["post_day_orders"].to_numpy(), "Day orders / assigned user (spillover)", "orders"),
        welch_diff((treat["post_day_orders"] + treat["post_night_orders"]).to_numpy(), (ctrl["post_day_orders"] + ctrl["post_night_orders"]).to_numpy(), "Total orders / assigned user", "orders"),
        welch_diff((treat["post_day_cm"] + treat["post_night_cm"]).to_numpy(), (ctrl["post_day_cm"] + ctrl["post_night_cm"]).to_numpy(), "Total CM / assigned user (Day+Night)", "INR"),
        # Habit / Repeat among night triers
        prop_diff((treat_active["post_night_orders"] >= 2).sum(), len(treat_active), (ctrl_active["post_night_orders"] >= 2).sum(), len(ctrl_active), "Night repeat rate (cond. ≥1 night)"),
        welch_diff(treat_active["post_night_orders"].to_numpy(), ctrl_active["post_night_orders"].to_numpy(), "Night orders / night buyer", "orders"),
        # Order-level (night orders)
        welch_diff(treat_ord["gmv"].to_numpy(), ctrl_ord["gmv"].to_numpy(), "Night AOV (GMV / order)", "INR"),
        welch_diff(treat_ord["var_cm"].to_numpy(), ctrl_ord["var_cm"].to_numpy(), "Night variable CM / order", "INR"),
        welch_diff(treat_ord["contribution_margin"].to_numpy(), ctrl_ord["contribution_margin"].to_numpy(), "Night CM / order", "INR"),
        welch_diff(treat_ord["is_on_time"].to_numpy(), ctrl_ord["is_on_time"].to_numpy(), "Night on-time rate", "proportion"),
    ]
    effects_df = pd.DataFrame(effects)
    effects_df.to_csv(OUT_DIR / "m4_effects.csv", index=False)
    print("\nTreatment effects (free_delivery vs control):")
    print(effects_df[["metric", "mean_treat", "mean_ctrl", "diff", "ci_low", "ci_high", "lift_pct", "p_value"]].to_string(index=False))

    # 4. Also check Mann-Whitney U on night orders/user (non-parametric robustness!)
    mw_u, mw_p = stats.mannwhitneyu(treat["post_night_orders"], ctrl["post_night_orders"], alternative="two-sided")
    print(f"\nMann-Whitney U (night orders/user): U={mw_u:.1f}, p={mw_p:.3e}")

    # 5. Weekly novelty effect analysis (lift % and absolute diff per week, linear trend!)
    wk_pivot = m4_weekly.pivot(index="week_num", columns="experiment_group", values=["night_orders_per_user", "conversion_pct", "aov_gmv", "cm_per_order", "cm_per_user"])
    novelty_rows = []
    for wk in sorted(m4_weekly["week_num"].unique()):
        t_row = m4_weekly[(m4_weekly["week_num"] == wk) & (m4_weekly["experiment_group"] == "free_delivery")].iloc[0]
        c_row = m4_weekly[(m4_weekly["week_num"] == wk) & (m4_weekly["experiment_group"] == "control")].iloc[0]
        # Exact user-level t-test within week
        wk_u = con.execute(f"""
            SELECT e.experiment_group, COALESCE(o.n, 0) AS n
            FROM raw_experiment e
            LEFT JOIN (
                SELECT customer_id, COUNT(*) AS n
                FROM orders_delivered_enriched
                WHERE since_launch AND is_night AND week_num = {wk}
                GROUP BY 1
            ) o ON e.customer_id = o.customer_id
        """).fetchdf()
        wd = welch_diff(
            wk_u.loc[wk_u["experiment_group"] == "free_delivery", "n"].to_numpy(),
            wk_u.loc[wk_u["experiment_group"] == "control", "n"].to_numpy(),
            f"wk_{wk}"
        )
        novelty_rows.append({
            "week_num": int(wk),
            "orders_per_user_treat": float(t_row["night_orders_per_user"]),
            "orders_per_user_ctrl": float(c_row["night_orders_per_user"]),
            "diff": wd["diff"],
            "ci_low": wd["ci_low"],
            "ci_high": wd["ci_high"],
            "lift_pct": wd["lift_pct"],
            "p_value": wd["p_value"],
            "conv_pct_treat": float(t_row["conversion_pct"]),
            "conv_pct_ctrl": float(c_row["conversion_pct"]),
            "aov_treat": float(t_row["aov_gmv"]),
            "aov_ctrl": float(c_row["aov_gmv"]),
            "cm_per_order_treat": float(t_row["cm_per_order"]),
            "cm_per_order_ctrl": float(c_row["cm_per_order"]),
            "cm_per_user_treat": float(t_row["cm_per_user"]),
            "cm_per_user_ctrl": float(c_row["cm_per_user"]),
        })
    novelty_df = pd.DataFrame(novelty_rows)
    novelty_df.to_csv(OUT_DIR / "m4_novelty.csv", index=False)
    print("\nWeekly Novelty Readout (Weeks 9-16):")
    print(novelty_df[["week_num", "orders_per_user_treat", "orders_per_user_ctrl", "lift_pct", "p_value", "aov_treat", "aov_ctrl", "cm_per_order_treat", "cm_per_order_ctrl"]].to_string(index=False))

    # Linear regression trend on weekly lift %
    slope_lift, intercept_lift, r_lift, p_lift, se_lift = stats.linregress(novelty_df["week_num"], novelty_df["lift_pct"])
    slope_ctrl, _, _, p_ctrl, _ = stats.linregress(novelty_df["week_num"], novelty_df["orders_per_user_ctrl"])
    slope_treat, _, _, p_treat, _ = stats.linregress(novelty_df["week_num"], novelty_df["orders_per_user_treat"])
    print(f"\nNovelty trend (lift % vs week): slope={slope_lift:.3f} pp/week, R²={r_lift**2:.3f}, p={p_lift:.4f}")
    print(f"Control orders/user trend: slope={slope_ctrl:.5f}/week, p={p_ctrl:.4f}")
    print(f"Treatment orders/user trend: slope={slope_treat:.5f}/week, p={p_treat:.4f}")

    # 6. Check Growth's habit hypothesis: Week 9-10 night triers vs Week 13-16 orders!
    early_triers_t = treat[treat["wk9_10_night_orders"] > 0]
    early_triers_c = ctrl[ctrl["wk9_10_night_orders"] > 0]
    habit_check = {
        "wk9_10_triers_treat": int(len(early_triers_t)),
        "wk9_10_triers_ctrl": int(len(early_triers_c)),
        "pct_still_night_wk13_16_treat": round(100.0 * (early_triers_t["wk13_16_night_orders"] > 0).mean(), 2),
        "pct_still_night_wk13_16_ctrl": round(100.0 * (early_triers_c["wk13_16_night_orders"] > 0).mean(), 2),
        "all_post_day_orders_diff_p": round(float(effects_df.loc[effects_df["metric"].str.contains("spillover"), "p_value"].iloc[0]), 4),
    }
    print("\nHabit check (Wk 9-10 night triers returning in Wk 13-16):", habit_check)

    # 7. City-level experiment lift
    city_exp = []
    for city in sorted(user_df["city"].unique()):
        ct_u = user_df[user_df["city"] == city]
        wd = welch_diff(
            ct_u.loc[ct_u["experiment_group"] == "free_delivery", "post_night_orders"].to_numpy(),
            ct_u.loc[ct_u["experiment_group"] == "control", "post_night_orders"].to_numpy(),
            city,
        )
        t_ord_c = order_night_df[(order_night_df["city"] == city) & (order_night_df["experiment_group"] == "free_delivery")]
        c_ord_c = order_night_df[(order_night_df["city"] == city) & (order_night_df["experiment_group"] == "control")]
        city_exp.append({
            "city": city,
            "orders_per_user_treat": wd["mean_treat"],
            "orders_per_user_ctrl": wd["mean_ctrl"],
            "lift_pct": wd["lift_pct"],
            "p_value": wd["p_value"],
            "cm_per_order_treat": round(float(t_ord_c["contribution_margin"].mean()), 2),
            "cm_per_order_ctrl": round(float(c_ord_c["contribution_margin"].mean()), 2),
            "total_cm_treat": round(float(t_ord_c["contribution_margin"].sum()), 2),
            "total_cm_ctrl": round(float(c_ord_c["contribution_margin"].sum()), 2),
        })
    city_exp_df = pd.DataFrame(city_exp)
    city_exp_df.to_csv(OUT_DIR / "m4_city_experiment.csv", index=False)
    print("\nCity-level experiment readout:")
    print(city_exp_df.to_string(index=False))

    # 8. Did free_delivery LOWER night AOV or attract smaller baskets? Also check promo_code interaction
    aov_check = order_night_df.groupby("experiment_group")["gmv"].describe().round(2)
    print("\nNight AOV distribution by experiment group:")
    print(aov_check.to_string())

    # 9. Scenario modeling for CFO memo:
    # Scenario A: Status quo (keep 50% free delivery + all 16 stores)
    # Scenario B: Stop free delivery (charge ₹25 everywhere; scale control CM/user to 42k users)
    # Scenario C: Charge ₹25 + keep only top stores / shut night in worst cities (or raise fee/MIN basket!)
    night_all = order_night_df.copy()
    status_quo_8w_cm = float(night_all["contribution_margin"].sum())
    # Control-rate scaling: if ALL 42,000 users had control economics (same ₹25 fee & control volume per user)
    # Careful with fixed store cost! Store cost stays 896 * 2300 = ₹2,060,800 if all 16 stores stay open!
    total_fixed_store_cost_8w = 896 * 2300.0
    ctrl_orders_scaled = len(ctrl_ord) * (len(user_df) / len(ctrl))
    ctrl_var_cm_per_ord = float(ctrl_ord["var_cm"].mean())
    scenario_b_8w_cm = ctrl_orders_scaled * ctrl_var_cm_per_ord - total_fixed_store_cost_8w
    # Scenario C: Charge ₹25 everywhere + close night in cities with negative variable CM or low total CM
    # Calculate what each city contributes in control-scaled scenario!
    city_scen = []
    for city in sorted(user_df["city"].unique()):
        n_c_users = (ctrl["city"] == city).sum()
        n_all_users = (user_df["city"] == city).sum()
        c_city = ctrl_ord[ctrl_ord["city"] == city]
        scaled_ords = len(c_city) * (n_all_users / n_c_users)
        var_cm_sum = scaled_ords * float(c_city["var_cm"].mean())
        fixed_city = 224 * 2300.0
        city_scen.append({
            "city": city,
            "ctrl_scaled_orders_8w": round(scaled_ords, 0),
            "ctrl_var_cm_per_ord": round(float(c_city["var_cm"].mean()), 2),
            "ctrl_scaled_var_cm_8w": round(var_cm_sum, 0),
            "fixed_store_cost_8w": round(fixed_city, 0),
            "ctrl_scaled_total_cm_8w": round(var_cm_sum - fixed_city, 0),
            "ctrl_scaled_cm_per_ord": round((var_cm_sum - fixed_city) / scaled_ords, 2),
        })
    city_scen_df = pd.DataFrame(city_scen)
    city_scen_df.to_csv(OUT_DIR / "cfo_scenarios.csv", index=False)
    print("\n--- CFO SCENARIO: IF ALL USERS ON ₹25 FEE (CONTROL ECONOMICS) ---")
    print(city_scen_df.to_string(index=False))
    print(f"Status quo 8w night CM: ₹{status_quo_8w_cm:,.0f} (annualized ₹{status_quo_8w_cm * 52/8:,.0f})")
    print(f"All-₹25 fee 8w night CM (all 16 stores): ₹{scenario_b_8w_cm:,.0f} (annualized ₹{scenario_b_8w_cm * 52/8:,.0f})")

    # Save summary JSON for notebook, report & dashboard
    summary = {
        "questions": q_results,
        "utc_impact": utc_impact.to_dict(orient="records"),
        "refund_lag": refund_lag.to_dict(orient="records")[0],
        "store_night_stats": store_night_stats.to_dict(orient="records")[0],
        "cancelled_stats": cancel_stats.to_dict(orient="records"),
        "var_cm_overall": var_cm_overall.to_dict(orient="records"),
        "multi_city_customers": int(multi_city_cust),
        "srm_overall": {
            "free_delivery": int(len(treat)),
            "control": int(len(ctrl)),
            "chi2": round(float(srm_chi2), 4),
            "p_value": round(float(srm_p), 4),
        },
        "city_balance": {"chi2": round(float(chi2_city), 4), "p_value": round(float(p_city), 4)},
        "mann_whitney": {"u_stat": float(mw_u), "p_value": float(mw_p)},
        "novelty_trend": {
            "lift_slope_pp_per_week": round(float(slope_lift), 3),
            "lift_r2": round(float(r_lift ** 2), 3),
            "lift_p_value": round(float(p_lift), 4),
            "ctrl_slope_per_week": round(float(slope_ctrl), 5),
            "ctrl_p_value": round(float(p_ctrl), 4),
            "treat_slope_per_week": round(float(slope_treat), 5),
            "treat_p_value": round(float(p_treat), 4),
        },
        "habit_check": habit_check,
        "cfo_summary": {
            "status_quo_8w_cm": round(status_quo_8w_cm, 2),
            "status_quo_annualized_cm": round(status_quo_8w_cm * 52 / 8, 2),
            "all_control_fee_8w_cm": round(scenario_b_8w_cm, 2),
            "all_control_fee_annualized_cm": round(scenario_b_8w_cm * 52 / 8, 2),
            "total_fixed_store_cost_8w": total_fixed_store_cost_8w,
        },
    }
    (OUT_DIR / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\n[OK] Wrote all processed artifacts to {OUT_DIR}")


if __name__ == "__main__":
    main()
