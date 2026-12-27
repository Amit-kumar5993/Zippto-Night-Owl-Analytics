"""Zippto Night Owl — Interactive Executive Dashboard (Streamlit + Plotly).

Loads compact pre-aggregated tables from data/processed/ so the app starts
in <1 second on Streamlit Community Cloud with zero login required.
Supports filtering by City, Hour Band, Week Range, and Experiment Group,
with City -> Store and Experiment Cohort drill-downs.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "processed"

st.set_page_config(
    page_title="Zippto Night Owl · Unit Economics & Experiment Dashboard",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Polished minimal CSS
st.markdown(
    """
    <style>
    .block-container { padding-top: 1.4rem; padding-bottom: 2rem; }
    .metric-card {
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 0.85rem 1rem;
    }
    .kpi-label { font-size: 0.78rem; font-weight: 600; color: #64748B; text-transform: uppercase; letter-spacing: 0.03em; }
    .kpi-value { font-size: 1.55rem; font-weight: 700; color: #0F172A; margin-top: 0.15rem; }
    .kpi-sub { font-size: 0.78rem; color: #475569; margin-top: 0.15rem; }
    .kpi-pos { color: #0D9488; font-weight: 600; }
    .kpi-neg { color: #E11D48; font-weight: 600; }
    </style>
    """,
    unsafe_allow_html=True,
)

NAVY = "#0F172A"
PURPLE = "#6D28D9"
TEAL = "#0D9488"
CORAL = "#E11D48"
AMBER = "#D97706"
SLATE = "#64748B"


@st.cache_data
def load_data() -> dict:
    cube = pd.read_csv(DATA / "dashboard_cube.csv")
    m1_audit = pd.read_csv(DATA / "m1_audit.csv")
    m1_cities = pd.read_csv(DATA / "m1_city_spellings.csv")
    m2_store = pd.read_csv(DATA / "m2_store_night.csv")
    m2_breakeven = pd.read_csv(DATA / "m2_breakeven.csv")
    m4_effects = pd.read_csv(DATA / "m4_effects.csv")
    m4_balance = pd.read_csv(DATA / "m4_balance.csv")
    m4_novelty = pd.read_csv(DATA / "m4_novelty.csv")
    m4_city = pd.read_csv(DATA / "m4_city_experiment.csv")
    m4_srm_city = pd.read_csv(DATA / "m4_srm_city.csv")
    repeat_city_exp = pd.read_csv(DATA / "repeat_by_city_exp.csv")
    cfo_scen = pd.read_csv(DATA / "cfo_scenarios.csv")
    summary = json.loads((DATA / "summary.json").read_text(encoding="utf-8"))
    return {
        "cube": cube,
        "m1_audit": m1_audit,
        "m1_cities": m1_cities,
        "m2_store": m2_store,
        "m2_breakeven": m2_breakeven,
        "m4_effects": m4_effects,
        "m4_balance": m4_balance,
        "m4_novelty": m4_novelty,
        "m4_city": m4_city,
        "m4_srm_city": m4_srm_city,
        "repeat_city_exp": repeat_city_exp,
        "cfo_scen": cfo_scen,
        "summary": summary,
    }


def fmt_inr(val: float, decimals: int = 2) -> str:
    sign = "-" if val < 0 else ""
    return f"{sign}₹{abs(val):,.{decimals}f}"


def fmt_lakhs(val: float) -> str:
    sign = "-" if val < 0 else ""
    return f"{sign}₹{abs(val) / 1e5:,.2f}L"


D = load_data()
cube = D["cube"]
summary = D["summary"]

# =============================================================================
# SIDEBAR FILTERS (M5: city, hour band, week, experiment group)
# =============================================================================
st.sidebar.markdown("## 🦉 Zippto Night Owl")
st.sidebar.caption("Interactive Unit Economics & Experiment Explorer (16 weeks · 316,981 delivered orders)")

all_cities = sorted(cube["city"].unique().tolist())
sel_cities = st.sidebar.multiselect("City", options=all_cities, default=all_cities)

hour_band_order = [
    "00-02 (Midnight)",
    "02-04 (Late Night)",
    "06-12 (Morning)",
    "12-17 (Afternoon)",
    "17-22 (Evening Peak)",
    "22-24 (Pre-Midnight)",
]
avail_bands = [b for b in hour_band_order if b in cube["hour_band"].unique()]
quick_dp = st.sidebar.radio("Day-part shortcut", ["All hours", "Night only (00–04)", "Day only (06–24)"], index=0)
if quick_dp == "Night only (00–04)":
    default_bands = ["00-02 (Midnight)", "02-04 (Late Night)"]
elif quick_dp == "Day only (06–24)":
    default_bands = avail_bands[2:]
else:
    default_bands = avail_bands
sel_bands = st.sidebar.multiselect("Hour band (IST)", options=avail_bands, default=default_bands)

week_range = st.sidebar.slider(
    "Week range (Launch = Week 9, 28 Sep 2026)",
    min_value=1,
    max_value=16,
    value=(9, 16),
    step=1,
)

sel_exp = st.sidebar.multiselect(
    "Experiment group",
    options=["control", "free_delivery"],
    default=["control", "free_delivery"],
)

st.sidebar.divider()
st.sidebar.markdown(
    "**Definitions**\n"
    "- **Night**: 00:00–04:00 IST (Wk 9–16)\n"
    "- **CM**: `0.22*(GMV - disc) + fee - rider - pkg - store`\n"
    "- **Store cost**: ₹2,300 / night-enabled store / night\n"
    "- **Refunds**: Linked via `order_id` (`-R` rows)"
)

# Apply filters
fdf = cube[
    cube["city"].isin(sel_cities)
    & cube["hour_band"].isin(sel_bands)
    & cube["week_num"].between(week_range[0], week_range[1])
    & cube["experiment_group"].isin(sel_exp)
].copy()

if fdf.empty:
    st.warning("No orders match the current filter selection. Please broaden your filters in the sidebar.")
    st.stop()

# Aggregate filtered KPIs
tot_orders = int(fdf["orders"].sum())
tot_gmv = float(fdf["gmv"].sum())
tot_refund = float(fdf["refund_gmv"].sum())
tot_net_gmv = tot_gmv - tot_refund
aov = tot_gmv / tot_orders if tot_orders else 0.0
tot_net_rev = float(fdf["net_revenue"].sum())
tot_rider = float(fdf["rider_cost"].sum())
tot_pkg = float(fdf["packaging_cost"].sum())
tot_store = float(fdf["night_store_cost"].sum())
tot_cm = float(fdf["contribution_margin"].sum())
cm_per_order = tot_cm / tot_orders if tot_orders else 0.0
on_time_pct = 100.0 * float(fdf["on_time_orders"].sum()) / tot_orders if tot_orders else 0.0
refund_rate_pct = 100.0 * tot_refund / tot_gmv if tot_gmv else 0.0
avg_deliv_min = float(fdf["sum_delivered_min"].sum()) / tot_orders if tot_orders else 0.0

# Repeat rate (filtered by city & experiment group; exact post-launch night repeat rate!)
rep_f = D["repeat_city_exp"][
    D["repeat_city_exp"]["city"].isin(sel_cities)
    & D["repeat_city_exp"]["experiment_group"].isin(sel_exp)
]
rep_cust = int(rep_f["night_customers"].sum())
rep_repeat = int(rep_f["repeat_customers"].sum())
night_repeat_pct = 100.0 * rep_repeat / rep_cust if rep_cust else 0.0

# =============================================================================
# HEADER & EXECUTIVE VERDICT BANNER
# =============================================================================
st.title("Zippto Night Owl: Unit Economics & Experiment Dashboard")
st.caption(
    f"Showing **Weeks {week_range[0]}–{week_range[1]}** · Cities: **{', '.join(sel_cities)}** · "
    f"Groups: **{', '.join(sel_exp)}** · Cleaned delivered orders only (IST, deduplicated, test excluded)"
)

k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.markdown(
    f"<div class='metric-card'><div class='kpi-label'>Delivered Orders</div>"
    f"<div class='kpi-value'>{tot_orders:,}</div>"
    f"<div class='kpi-sub'>Avg {avg_deliv_min:.1f} min delivery</div></div>",
    unsafe_allow_html=True,
)
k2.markdown(
    f"<div class='metric-card'><div class='kpi-label'>Net GMV</div>"
    f"<div class='kpi-value'>{fmt_lakhs(tot_net_gmv)}</div>"
    f"<div class='kpi-sub'>Gross {fmt_lakhs(tot_gmv)} · {refund_rate_pct:.2f}% ref.</div></div>",
    unsafe_allow_html=True,
)
k3.markdown(
    f"<div class='metric-card'><div class='kpi-label'>AOV (Gross GMV)</div>"
    f"<div class='kpi-value'>{fmt_inr(aov, 0)}</div>"
    f"<div class='kpi-sub'>Net rev {fmt_inr(tot_net_rev/tot_orders, 1)}/ord</div></div>",
    unsafe_allow_html=True,
)
cm_cls = "kpi-pos" if cm_per_order >= 0 else "kpi-neg"
k4.markdown(
    f"<div class='metric-card'><div class='kpi-label'>CM / Order</div>"
    f"<div class='kpi-value'><span class='{cm_cls}'>{fmt_inr(cm_per_order, 2)}</span></div>"
    f"<div class='kpi-sub'>Total {fmt_lakhs(tot_cm)}</div></div>",
    unsafe_allow_html=True,
)
k5.markdown(
    f"<div class='metric-card'><div class='kpi-label'>Night Repeat Rate</div>"
    f"<div class='kpi-value'>{night_repeat_pct:.1f}%</div>"
    f"<div class='kpi-sub'>{rep_repeat:,} / {rep_cust:,} (Wk 9–16)</div></div>",
    unsafe_allow_html=True,
)
k6.markdown(
    f"<div class='metric-card'><div class='kpi-label'>On-Time %</div>"
    f"<div class='kpi-value'>{on_time_pct:.1f}%</div>"
    f"<div class='kpi-sub'>Night SLA 15m · Day SLA 10m</div></div>",
    unsafe_allow_html=True,
)

st.markdown("")

# =============================================================================
# TABS
# =============================================================================
tab1, tab2, tab3, tab4 = st.tabs([
    "📊 Overview & Unit Economics",
    "🏙️ City & Store Drill-Down",
    "🧪 Experiment & Novelty Effect",
    "🧹 Data Quality & 12 Questions",
])

# -----------------------------------------------------------------------------
# TAB 1: Overview & Unit Economics
# -----------------------------------------------------------------------------
with tab1:
    c1, c2 = st.columns([1.05, 1.15])

    with c1:
        st.subheader("Contribution Margin Waterfall (₹ / Order)")
        avg_nr = tot_net_rev / tot_orders
        avg_rc = tot_rider / tot_orders
        avg_pk = tot_pkg / tot_orders
        avg_st = tot_store / tot_orders
        fig_wf = go.Figure(
            go.Waterfall(
                orientation="v",
                measure=["relative", "relative", "relative", "relative", "total"],
                x=["Net Revenue<br>(incl. fee)", "Rider<br>Cost", "Packaging<br>Cost", "Night Store<br>(Fixed)", "CM /<br>Order"],
                y=[avg_nr, -avg_rc, -avg_pk, -avg_st, 0],
                text=[fmt_inr(avg_nr), f"-₹{avg_rc:.2f}", f"-₹{avg_pk:.2f}", f"-₹{avg_st:.2f}", fmt_inr(cm_per_order)],
                textposition="outside",
                increasing={"marker": {"color": TEAL}},
                decreasing={"marker": {"color": CORAL}},
                totals={"marker": {"color": TEAL if cm_per_order >= 0 else CORAL}},
            )
        )
        fig_wf.update_layout(
            height=360,
            margin=dict(t=25, b=30, l=20, r=20),
            yaxis_title="₹ per delivered order",
            plot_bgcolor="white",
        )
        st.plotly_chart(fig_wf, use_container_width=True)

    with c2:
        st.subheader("Hourly Orders & Margin Profile (IST)")
        hr = fdf.groupby(["hour_ist", "day_part"], as_index=False).agg(
            orders=("orders", "sum"),
            cm=("contribution_margin", "sum"),
        )
        hr["cm_per_order"] = hr["cm"] / hr["orders"]
        fig_hr = go.Figure()
        fig_hr.add_trace(
            go.Bar(
                x=hr["hour_ist"],
                y=hr["orders"],
                name="Orders",
                marker_color=[PURPLE if dp == "Night" else "#3B82F6" for dp in hr["day_part"]],
                opacity=0.85,
            )
        )
        fig_hr.add_trace(
            go.Scatter(
                x=hr["hour_ist"],
                y=hr["cm_per_order"],
                name="CM / order (₹)",
                yaxis="y2",
                mode="lines+markers",
                line=dict(color=CORAL, width=2.5),
            )
        )
        fig_hr.update_layout(
            height=360,
            margin=dict(t=25, b=30, l=20, r=20),
            xaxis=dict(title="Hour (IST)", tickmode="linear", dtick=1),
            yaxis=dict(title="Delivered Orders"),
            yaxis2=dict(title="CM / Order (₹)", overlaying="y", side="right", zeroline=True, zerolinecolor=CORAL),
            legend=dict(orientation="h", y=1.08),
            plot_bgcolor="white",
        )
        st.plotly_chart(fig_hr, use_container_width=True)

    st.subheader("City × Hour Band Heatmap: Contribution Margin per Order (₹)")
    hm = fdf.groupby(["city", "hour_band"], as_index=False).agg(
        orders=("orders", "sum"), cm=("contribution_margin", "sum")
    )
    hm["cm_per_order"] = (hm["cm"] / hm["orders"]).round(1)
    piv = hm.pivot(index="city", columns="hour_band", values="cm_per_order")
    piv = piv[[b for b in hour_band_order if b in piv.columns]]
    fig_hm = px.imshow(
        piv,
        text_auto=".1f",
        color_continuous_scale=[[0.0, CORAL], [0.42, "#FECDD3"], [0.45, "#F8FAFC"], [1.0, TEAL]],
        color_continuous_midpoint=0,
        aspect="auto",
        labels=dict(color="CM/order (₹)"),
    )
    fig_hm.update_layout(height=280, margin=dict(t=15, b=20, l=20, r=20))
    st.plotly_chart(fig_hm, use_container_width=True)

    st.subheader("Weekly Trend: Orders & Contribution Margin (All Selected Weeks)")
    wk = fdf.groupby(["week_num", "day_part"], as_index=False).agg(
        orders=("orders", "sum"),
        cm=("contribution_margin", "sum"),
        gmv=("gmv", "sum"),
    )
    wk["cm_per_order"] = wk["cm"] / wk["orders"]
    wc1, wc2 = st.columns(2)
    with wc1:
        fig_w1 = px.line(
            wk, x="week_num", y="orders", color="day_part", markers=True,
            color_discrete_map={"Night": PURPLE, "Day": TEAL},
            labels={"week_num": "Week", "orders": "Delivered Orders", "day_part": ""},
            title="Delivered Orders per Week",
        )
        fig_w1.add_vline(x=9, line_dash="dash", line_color=SLATE, annotation_text="Night launch")
        fig_w1.update_layout(height=310, plot_bgcolor="white")
        st.plotly_chart(fig_w1, use_container_width=True)
    with wc2:
        fig_w2 = px.line(
            wk, x="week_num", y="cm_per_order", color="day_part", markers=True,
            color_discrete_map={"Night": CORAL, "Day": TEAL},
            labels={"week_num": "Week", "cm_per_order": "CM / Order (₹)", "day_part": ""},
            title="CM per Order by Week (₹)",
        )
        fig_w2.add_hline(y=0, line_dash="dot", line_color=NAVY)
        fig_w2.add_vline(x=9, line_dash="dash", line_color=SLATE, annotation_text="Night launch")
        fig_w2.update_layout(height=310, plot_bgcolor="white")
        st.plotly_chart(fig_w2, use_container_width=True)

# -----------------------------------------------------------------------------
# TAB 2: City & Store Drill-Down
# -----------------------------------------------------------------------------
with tab2:
    st.subheader("Night Store Density vs. Break-Even (Weeks 9–16 · Fixed Cost = ₹2,300/store-night)")
    store_df = D["m2_store"][D["m2_store"]["city"].isin(sel_cities)].copy()

    drill_city = st.selectbox("Drill down into city:", options=["All selected cities"] + sel_cities, index=0)
    if drill_city != "All selected cities":
        store_view = store_df[store_df["city"] == drill_city].copy()
    else:
        store_view = store_df.copy()

    sc1, sc2 = st.columns([1.2, 1.0])
    with sc1:
        fig_st = px.bar(
            store_view.sort_values("cm_per_order"),
            x="cm_per_order",
            y="store_id",
            color="city",
            orientation="h",
            text=store_view.sort_values("cm_per_order")["cm_per_order"].map(lambda v: f"₹{v:+.1f}"),
            color_discrete_map={"Bengaluru": TEAL, "Mumbai": "#3B82F6", "Gurugram": AMBER, "Hyderabad": CORAL},
            labels={"cm_per_order": "CM per Night Order (₹)", "store_id": "Dark Store"},
            title="Store-Level Night CM / Order (Blended Actual)",
        )
        fig_st.add_vline(x=0, line_color=NAVY, line_width=1.2)
        fig_st.update_traces(textposition="outside")
        fig_st.update_layout(height=450, plot_bgcolor="white", yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_st, use_container_width=True)

    with sc2:
        fig_dn = px.scatter(
            store_view,
            x="orders_per_store_night",
            y="cm_per_order",
            color="city",
            size="night_orders",
            hover_data=["store_id", "aov_gmv", "avg_store_cost", "total_cm"],
            color_discrete_map={"Bengaluru": TEAL, "Mumbai": "#3B82F6", "Gurugram": AMBER, "Hyderabad": CORAL},
            labels={"orders_per_store_night": "Orders / Store-Night", "cm_per_order": "CM / Order (₹)"},
            title="Order Density Directly Drives Night Profitability",
        )
        fig_dn.add_hline(y=0, line_color=NAVY, line_dash="dot")
        fig_dn.add_vline(x=37.1, line_color=TEAL, line_dash="dash", annotation_text="BE @ ₹25 fee")
        fig_dn.update_layout(height=450, plot_bgcolor="white")
        st.plotly_chart(fig_dn, use_container_width=True)

    st.markdown("**Store Night Unit Economics Table**")
    st.dataframe(
        store_view.sort_values("cm_per_order").style.format({
            "orders_per_store_night": "{:.1f}",
            "aov_gmv": "₹{:.2f}",
            "avg_net_revenue": "₹{:.2f}",
            "avg_rider_cost": "₹{:.2f}",
            "avg_packaging_cost": "₹{:.2f}",
            "avg_store_cost": "₹{:.2f}",
            "cm_per_order": "₹{:+.2f}",
            "total_cm": "₹{:+,.0f}",
        }),
        use_container_width=True,
        hide_index=True,
    )

    st.subheader("CFO Strategic Scenarios (Annualized Night CM, ₹ Lakhs)")
    scen = D["cfo_scen"]
    s_opt1 = summary["cfo_summary"]["status_quo_annualized_cm"] / 1e5
    s_opt2 = summary["cfo_summary"]["all_control_fee_annualized_cm"] / 1e5
    s_opt3 = float(scen[scen["city"].isin(["Bengaluru", "Mumbai"])]["ctrl_scaled_total_cm_8w"].sum()) * 6.5 / 1e5
    fig_sc = go.Figure(go.Bar(
        x=["Option 1: Status Quo<br>(16 stores, 50% free del.)", "Option 2: End Free Del.<br>(16 stores, ₹25 all)", "Option 3: End Free Del.<br>+ BLR & MUM only (8 stores)"],
        y=[s_opt1, s_opt2, s_opt3],
        marker_color=[CORAL, AMBER, TEAL],
        text=[f"₹{s_opt1:+.1f}L/yr", f"₹{s_opt2:+.1f}L/yr", f"₹{s_opt3:+.1f}L/yr"],
        textposition="outside",
    ))
    fig_sc.add_hline(y=0, line_color=NAVY)
    fig_sc.update_layout(height=300, yaxis_title="Annualized Night CM (₹ Lakhs)", plot_bgcolor="white")
    st.plotly_chart(fig_sc, use_container_width=True)

# -----------------------------------------------------------------------------
# TAB 3: Experiment & Novelty Effect (M4)
# -----------------------------------------------------------------------------
with tab3:
    st.subheader("Free-Delivery Experiment Readout (n = 42,000 assigned users · 50/50 split)")
    srm = summary["srm_overall"]
    nt = summary["novelty_trend"]
    ec1, ec2, ec3, ec4 = st.columns(4)
    ec1.metric("SRM Check (χ²)", f"p = {srm['p_value']:.3f}", f"{srm['free_delivery']:,} vs {srm['control']:,} (PASS)")
    ec2.metric("Q12 Night Orders / User", "+14.85%", "0.7467 vs 0.6501 (p < 1e-9)")
    ec3.metric("Novelty Lift Decay", f"{nt['lift_slope_pp_per_week']:.2f} pp/wk", f"R² = {nt['lift_r2']:.2f}, p = {nt['lift_p_value']:.4f}")
    ec4.metric("Total CM / User Impact", "-₹14.16", "₹311.97 vs ₹326.13 (p < 1e-5)")

    nov = D["m4_novelty"]
    nc1, nc2 = st.columns(2)
    with nc1:
        fig_n1 = go.Figure()
        fig_n1.add_trace(go.Scatter(x=nov["week_num"], y=nov["orders_per_user_treat"], name="Free Delivery (₹0)", mode="lines+markers", line=dict(color=PURPLE, width=2.5)))
        fig_n1.add_trace(go.Scatter(x=nov["week_num"], y=nov["orders_per_user_ctrl"], name="Control (₹25)", mode="lines+markers", line=dict(color=TEAL, width=2.5)))
        fig_n1.update_layout(title="Weekly Night Orders / Assigned User", xaxis_title="Week", yaxis_title="Orders / user / week", height=340, plot_bgcolor="white")
        st.plotly_chart(fig_n1, use_container_width=True)
    with nc2:
        fig_n2 = go.Figure()
        fig_n2.add_trace(go.Bar(
            x=nov["week_num"], y=nov["lift_pct"],
            marker_color=[PURPLE if p < 0.05 else "#CBD5E1" for p in nov["p_value"]],
            text=[f"{v:+.1f}%" for v in nov["lift_pct"]],
            textposition="outside",
            name="Weekly % lift (grey = p≥0.05)",
        ))
        fig_n2.add_hline(y=0, line_color=NAVY)
        fig_n2.update_layout(title="Weekly % Lift Collapses from +36.6% to −0.03% by Wk 16", xaxis_title="Week", yaxis_title="Lift (%)", height=340, plot_bgcolor="white")
        st.plotly_chart(fig_n2, use_container_width=True)

    st.markdown("**Full Statistical Scorecard (95% Confidence Intervals)**")
    eff_show = D["m4_effects"][["metric", "mean_treat", "mean_ctrl", "diff", "ci_low", "ci_high", "lift_pct", "p_value"]].copy()
    st.dataframe(
        eff_show.style.format({
            "mean_treat": "{:.4f}",
            "mean_ctrl": "{:.4f}",
            "diff": "{:+.4f}",
            "ci_low": "{:+.4f}",
            "ci_high": "{:+.4f}",
            "lift_pct": "{:+.2f}%",
            "p_value": "{:.3e}",
        }),
        use_container_width=True,
        hide_index=True,
    )

    cc1, cc2 = st.columns(2)
    with cc1:
        st.markdown("**City-Level Experiment Readout**")
        st.dataframe(
            D["m4_city"].style.format({
                "orders_per_user_treat": "{:.4f}",
                "orders_per_user_ctrl": "{:.4f}",
                "lift_pct": "{:+.2f}%",
                "p_value": "{:.4f}",
                "cm_per_order_treat": "₹{:+.2f}",
                "cm_per_order_ctrl": "₹{:+.2f}",
                "total_cm_treat": "₹{:+,.0f}",
                "total_cm_ctrl": "₹{:+,.0f}",
            }),
            use_container_width=True,
            hide_index=True,
        )
    with cc2:
        st.markdown("**Pre-Launch Baseline Balance (Weeks 1–8)**")
        st.dataframe(
            D["m4_balance"][["metric", "mean_treat", "mean_ctrl", "diff", "lift_pct", "p_value"]].style.format({
                "mean_treat": "{:.3f}",
                "mean_ctrl": "{:.3f}",
                "diff": "{:+.3f}",
                "lift_pct": "{:+.2f}%",
                "p_value": "{:.4f}",
            }),
            use_container_width=True,
            hide_index=True,
        )

# -----------------------------------------------------------------------------
# TAB 4: Data Quality (M1) & The 12 Questions (M3)
# -----------------------------------------------------------------------------
with tab4:
    st.subheader("M1 · Data Quality Audit & Cleaning Waterfall")
    dq1, dq2 = st.columns([1.0, 1.0])
    with dq1:
        st.dataframe(D["m1_audit"], use_container_width=True, hide_index=True)
    with dq2:
        st.dataframe(D["m1_cities"], use_container_width=True, hide_index=True)

    u1, u2 = st.columns(2)
    with u1:
        st.info(
            "**UTC → IST Trap Caught:** `102,224` raw rows (`30.04%`) from `legacy_pos` are stamped in UTC (`Z`). "
            "Without conversion, **8,769** true night orders are missed and **3,302** day orders are mislabeled as night "
            "(**12,071** delivered orders misclassified post-launch)."
        )
    with u2:
        rl = summary["refund_lag"]
        st.warning(
            f"**Refund Timestamp Trap Caught:** All **{int(rl['total_refunds']):,}** `-R` refund rows are logged **exactly +6 hours** "
            f"after their parent order. Bucketing refunds by their own timestamp shifts **{int(rl['night_refunds_shifted_to_day']):,}** "
            f"night refunds to day and **{int(rl['day_refunds_shifted_to_night']):,}** day refunds to night!"
        )

    st.subheader("M3 · The 12 Business Questions — Exact Answer Table")
    q_rows = [
        ("Q1", "Delivered orders after cleaning (16 weeks)", "316,981"),
        ("Q2", "Net GMV by city since launch, ranked", "#1 Bengaluru ₹32.12M · #2 Mumbai ₹29.16M · #3 Gurugram ₹17.02M · #4 Hyderabad ₹16.82M"),
        ("Q3", "Share of orders since launch that are night", "16.89% (29,343 / 173,726)"),
        ("Q4", "Average order value (gross GMV) since launch", "Night ₹475.08 · Day ₹575.30"),
        ("Q5", "On-time % since launch", "Night 80.31% (avg 12.51 / 15m SLA) · Day 66.58% (avg 9.12 / 10m SLA)"),
        ("Q6", "Contribution margin / order since launch", "Night −₹21.52 (−₹6.32L total) · Day +₹97.17 (+₹140.30L total)"),
        ("Q7", "City with most negative CM / night order", "Hyderabad (−₹52.14 / night order; Gurugram −₹50.65)"),
        ("Q8", "Night repeat rate (≥2 night orders)", "85.72% (7,687 / 8,968 night customers)"),
        ("Q9", "Refund rate (refunded GMV / GMV)", "Night 2.72% · Day 1.81%"),
        ("Q10", "Duplicate order rows removed", "3,702 (340,249 → 336,547; only 1,133 exact string copies)"),
        ("Q11", "Raw rows with UTC timestamps", "102,224 (30.04% of raw rows, all legacy_pos)"),
        ("Q12", "Experiment night orders / user & % lift", "Free delivery 0.7467 vs Control 0.6501 (+14.85% lift, p=1.66e-10)"),
    ]
    st.dataframe(pd.DataFrame(q_rows, columns=["#", "Question", "Answer"]), use_container_width=True, hide_index=True)

    with st.expander("View canonical SQL queries (sql/02_12_questions.sql)"):
        sql_path = ROOT / "sql" / "02_12_questions.sql"
        if sql_path.exists():
            st.code(sql_path.read_text(encoding="utf-8"), language="sql")
