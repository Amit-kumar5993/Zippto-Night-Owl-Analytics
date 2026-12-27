"""Generate publication-grade matplotlib PNG charts for the PDF & Markdown report."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "processed"
FIG = ROOT / "reports" / "figures"
FIG.mkdir(parents=True, exist_ok=True)

# Clean cohesive Zippto executive palette
NAVY = "#0F172A"
SLATE = "#475569"
MUTED = "#94A3B8"
GRID = "#E2E8F0"
PURPLE = "#6D28D9"   # Night Owl accent
TEAL = "#0D9488"     # Positive / Day / Good
CORAL = "#E11D48"    # Negative / Loss / Risk
AMBER = "#D97706"    # Warning / Store cost

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9.5,
    "axes.titlesize": 11.5,
    "axes.titleweight": "bold",
    "axes.titlecolor": NAVY,
    "axes.labelsize": 9.5,
    "axes.labelcolor": SLATE,
    "axes.edgecolor": GRID,
    "axes.linewidth": 0.8,
    "xtick.color": SLATE,
    "ytick.color": SLATE,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.dpi": 200,
    "savefig.bbox": "tight",
})


def chart_1_cm_waterfall() -> None:
    """Side-by-side waterfall: Night vs Day Contribution Margin per order."""
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2), sharey=False)

    # Night waterfall
    n_labels = ["Net Rev\n(incl. fee)", "Rider\ncost", "Pack-\naging", "Night store\n(fixed)", "Night CM\n/ order"]
    n_vals = [113.71, -58.00, -7.00, -70.23, -21.52]
    n_bottoms = [0, 55.71, 48.71, -21.52, -21.52]
    n_heights = [113.71, 58.00, 7.00, 70.23, 21.52]
    n_colors = [TEAL, AMBER, MUTED, CORAL, CORAL]

    ax = axes[0]
    bars = ax.bar(n_labels, n_heights, bottom=n_bottoms, color=n_colors, width=0.58, edgecolor="white", linewidth=0.8)
    ax.axhline(0, color=NAVY, linewidth=0.9)
    ax.grid(axis="y", color=GRID, linestyle="--", linewidth=0.6, alpha=0.8)
    ax.set_axisbelow(True)
    ax.set_title("Night Orders (00:00–04:00 IST) · n = 29,343", pad=10)
    ax.set_ylabel("INR per delivered order (₹)")
    ax.set_ylim(-40, 140)
    for i, (b, h, v) in enumerate(zip(n_bottoms, n_heights, n_vals)):
        y = b + h + 3 if v >= 0 and i == 0 else (b - 4 if v < 0 and i == 4 else b + h + 3)
        va = "bottom" if not (v < 0 and i == 4) else "top"
        txt = f"₹{v:+.2f}" if i == 4 else (f"₹{v:.2f}" if i == 0 else f"-₹{abs(v):.2f}")
        ax.text(i, y, txt, ha="center", va=va, fontsize=8.5, fontweight="bold",
                color=CORAL if i == 4 else NAVY)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Day waterfall
    d_labels = ["Net Rev\n(incl. fee)", "Rider\ncost", "Pack-\naging", "Night store\n(fixed)", "Day CM\n/ order"]
    d_vals = [138.99, -34.81, -7.00, 0.0, 97.17]
    d_bottoms = [0, 104.18, 97.18, 97.18, 0]
    d_heights = [138.99, 34.81, 7.00, 0.4, 97.17]
    d_colors = [TEAL, AMBER, MUTED, MUTED, NAVY]

    ax = axes[1]
    ax.bar(d_labels, d_heights, bottom=d_bottoms, color=d_colors, width=0.58, edgecolor="white", linewidth=0.8)
    ax.axhline(0, color=NAVY, linewidth=0.9)
    ax.grid(axis="y", color=GRID, linestyle="--", linewidth=0.6, alpha=0.8)
    ax.set_axisbelow(True)
    ax.set_title("Day Orders (06:00–24:00 IST) · n = 144,383", pad=10)
    ax.set_ylim(-40, 165)
    for i, (b, h, v) in enumerate(zip(d_bottoms, d_heights, d_vals)):
        txt = f"₹{v:+.2f}" if i == 4 else (f"₹{v:.2f}" if i == 0 else (f"₹0.00" if i == 3 else f"-₹{abs(v):.2f}"))
        y = h + 3 if i in (0, 4) else b + h + 3
        ax.text(i, y, txt, ha="center", va="bottom", fontsize=8.5, fontweight="bold",
                color=TEAL if i == 4 else NAVY)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    fig.suptitle("Unit Economics Waterfall: Night vs Day Contribution Margin per Order (Since Launch)",
                 fontsize=12.5, fontweight="bold", color=NAVY, y=1.02)
    plt.tight_layout()
    fig.savefig(FIG / "fig1_cm_waterfall.png")
    plt.close(fig)


def chart_2_city_density_cm() -> None:
    """City-level Night CM/order (Control vs Free Delivery vs Blended) + orders/store-night."""
    city_dp = pd.read_csv(DATA / "m2_city_daypart.csv")
    city_exp = pd.read_csv(DATA / "m4_city_experiment.csv")
    night_c = city_dp[city_dp["day_part"] == "Night"].merge(city_exp, on="city")
    night_c["orders_per_sn"] = night_c["orders"] / 224.0
    night_c = night_c.sort_values("cm_per_order")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))

    y = np.arange(len(night_c))
    h = 0.26
    ax1.barh(y - h, night_c["cm_per_order_treat"], height=h, color=CORAL, label="Free Delivery (₹0 fee)")
    ax1.barh(y, night_c["cm_per_order"], height=h, color=PURPLE, label="Blended Actual")
    ax1.barh(y + h, night_c["cm_per_order_ctrl"], height=h, color=TEAL, label="Control (₹25 fee)")
    ax1.axvline(0, color=NAVY, linewidth=1.0)
    ax1.set_yticks(y)
    ax1.set_yticklabels(night_c["city"], fontweight="bold")
    ax1.set_xlabel("Contribution Margin per Night Order (₹)")
    ax1.set_title("Night CM/Order by City & Fee Group", pad=10)
    ax1.set_xlim(-82, 26)
    ax1.grid(axis="x", color=GRID, linestyle="--", linewidth=0.6)
    ax1.set_axisbelow(True)
    ax1.legend(loc="lower right", frameon=True, fontsize=8)
    for i, row in enumerate(night_c.itertuples()):
        ax1.text(row.cm_per_order_ctrl + 1.2, i + h, f"₹{row.cm_per_order_ctrl:+.1f}", va="center", fontsize=7.5, color=TEAL, fontweight="bold")
        ax1.text(row.cm_per_order_treat - 1.2, i - h, f"₹{row.cm_per_order_treat:+.1f}", va="center", ha="right", fontsize=7.5, color=CORAL, fontweight="bold")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Orders per store-night vs break-even threshold (at ₹25 fee = ~37 orders/store-night)
    colors_sn = [CORAL if v < 37 else TEAL for v in night_c["orders_per_sn"]]
    ax2.barh(night_c["city"], night_c["orders_per_sn"], color=colors_sn, height=0.52)
    ax2.axvline(37.1, color=NAVY, linestyle="--", linewidth=1.4, label="Break-even @ ₹25 fee (~37)")
    ax2.axvline(61.7, color=CORAL, linestyle=":", linewidth=1.4, label="Break-even @ ₹0 fee (~62)")
    ax2.set_xlabel("Delivered Orders per Store-Night (4 stores/city, 56 nights)")
    ax2.set_title("Night Store Density vs. Break-Even", pad=10)
    ax2.set_xlim(0, 72)
    ax2.grid(axis="x", color=GRID, linestyle="--", linewidth=0.6)
    ax2.set_axisbelow(True)
    for i, row in enumerate(night_c.itertuples()):
        ax2.text(row.orders_per_sn + 1.0, i, f"{row.orders_per_sn:.1f}", va="center", fontsize=8.5, fontweight="bold", color=NAVY)
    ax2.legend(loc="lower right", frameon=True, fontsize=7.8)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.suptitle("Why Night Owl Loses Money: Low Store Density in Hyderabad & Gurugram + ₹0 Fee Waiver",
                 fontsize=12, fontweight="bold", color=NAVY, y=1.02)
    plt.tight_layout()
    fig.savefig(FIG / "fig2_city_density_cm.png")
    plt.close(fig)


def chart_3_novelty_effect() -> None:
    """Weekly experiment readout: Orders/user + Lift % decaying to zero by Week 16."""
    nov = pd.read_csv(DATA / "m4_novelty.csv")
    wks = nov["week_num"].to_numpy()

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))

    # Left: orders/user/week
    ax1.plot(wks, nov["orders_per_user_treat"], marker="o", linewidth=2.2, color=PURPLE, label="Free Delivery (₹0 fee)")
    ax1.plot(wks, nov["orders_per_user_ctrl"], marker="s", linewidth=2.2, color=TEAL, label="Control (₹25 fee)")
    ax1.fill_between(wks, nov["orders_per_user_ctrl"], nov["orders_per_user_treat"],
                     where=(nov["orders_per_user_treat"] >= nov["orders_per_user_ctrl"]),
                     color=PURPLE, alpha=0.12)
    ax1.set_title("Weekly Night Orders per Assigned User", pad=10)
    ax1.set_xlabel("Week (Launch = Week 9, 28 Sep 2026)")
    ax1.set_ylabel("Night orders / assigned user / week")
    ax1.set_xticks(wks)
    ax1.set_ylim(0.065, 0.12)
    ax1.grid(color=GRID, linestyle="--", linewidth=0.6)
    ax1.legend(frameon=True, fontsize=8.5)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Right: % lift with linear trend
    bar_colors = [PURPLE if p < 0.05 else MUTED for p in nov["p_value"]]
    ax2.bar(wks, nov["lift_pct"], color=bar_colors, width=0.58, label="Weekly % lift (grey = p ≥ 0.05)")
    z = np.polyfit(wks, nov["lift_pct"], 1)
    ax2.plot(wks, np.polyval(z, wks), color=CORAL, linestyle="--", linewidth=1.8,
             label=f"Trend: {z[0]:.2f} pp/wk (R²=0.81, p=0.002)")
    ax2.axhline(0, color=NAVY, linewidth=0.9)
    for w, l, p in zip(wks, nov["lift_pct"], nov["p_value"]):
        lbl = f"{l:+.2f}%" if abs(l) < 0.5 else f"{l:+.1f}%"
        ax2.text(w, l + (1.2 if l >= 0 else -1.8), lbl, ha="center",
                 va="bottom" if l >= 0 else "top", fontsize=7.5, fontweight="bold",
                 color=NAVY if p < 0.05 else SLATE)
    ax2.set_title("Free-Delivery % Lift Decay (Novelty Effect)", pad=10)
    ax2.set_xlabel("Week (Launch = Week 9)")
    ax2.set_ylabel("Lift vs. Control (%)")
    ax2.set_xticks(wks)
    ax2.set_ylim(-6, 44)
    ax2.grid(axis="y", color=GRID, linestyle="--", linewidth=0.6)
    ax2.set_axisbelow(True)
    ax2.legend(loc="upper right", frameon=True, fontsize=7.8)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.suptitle("Experiment Readout: +36.6% Launch Spike Fades Completely to −0.03% by Week 16",
                 fontsize=12, fontweight="bold", color=NAVY, y=1.02)
    plt.tight_layout()
    fig.savefig(FIG / "fig3_novelty_effect.png")
    plt.close(fig)


def chart_4_hourly_profile() -> None:
    """Hourly order volume + CM/order across 24 hours IST (since launch)."""
    hr = pd.read_csv(DATA / "m2_hourly_curve.csv")
    all_h = pd.DataFrame({"hour_ist": list(range(24))})
    hr = all_h.merge(hr, on="hour_ist", how="left")

    fig, ax1 = plt.subplots(figsize=(10.5, 3.8))
    colors = [PURPLE if h < 4 else (MUTED if h in (4, 5) else "#3B82F6") for h in hr["hour_ist"]]
    ax1.bar(hr["hour_ist"], hr["orders"].fillna(0), color=colors, width=0.72, alpha=0.88, label="Delivered Orders (bars)")
    ax1.set_xlabel("Hour of Day (IST)")
    ax1.set_ylabel("Delivered Orders (8 weeks since launch)")
    ax1.set_xticks(range(24))
    ax1.set_xticklabels([f"{h:02d}" for h in range(24)], fontsize=8.5)
    ax1.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    ax1.grid(axis="y", color=GRID, linestyle="--", linewidth=0.6)
    ax1.set_axisbelow(True)
    ax1.spines["top"].set_visible(False)

    ax2 = ax1.twinx()
    valid = hr.dropna(subset=["cm_per_order"])
    # Break line across closed hours 4-5
    night_h = valid[valid["hour_ist"] < 4]
    day_h = valid[valid["hour_ist"] >= 6]
    ax2.plot(night_h["hour_ist"], night_h["cm_per_order"], color=CORAL, marker="o", linewidth=2.2, label="CM / order (₹)")
    ax2.plot(day_h["hour_ist"], day_h["cm_per_order"], color=TEAL, marker="o", linewidth=2.2, label="Day CM / order (₹)")
    ax2.axhline(0, color=CORAL, linestyle=":", linewidth=1.0, alpha=0.7)
    ax2.set_ylabel("Contribution Margin per Order (₹)", color=NAVY)
    ax2.set_ylim(-40, 125)
    ax2.spines["top"].set_visible(False)

    # Shaded closed window
    ax1.axvspan(3.5, 5.5, color="#F1F5F9", alpha=0.9, zorder=0)
    ax1.text(4.5, 6500, "Closed\n04–06", ha="center", va="center", fontsize=7.5, color=SLATE, fontweight="bold")

    # Combined legend (placed cleanly above plot)
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper center", bbox_to_anchor=(0.5, 1.02), frameon=True, fontsize=8, ncol=3)
    ax1.set_title("Hourly Demand & Unit Economics Profile (IST, Weeks 9–16)", pad=12, fontsize=12, fontweight="bold", color=NAVY)
    plt.tight_layout()
    fig.savefig(FIG / "fig4_hourly_profile.png")
    plt.close(fig)


def chart_5_cfo_scenarios() -> None:
    """Annualized Night CM across strategic CFO options."""
    labels = [
        "Option 1: Status Quo\n(16 stores, 50% free del.)",
        "Option 2: End Free Del.\n(16 stores, ₹25 fee all)",
        "Option 3: End Free Del.\n+ BLR & MUM only (8 stores)",
    ]
    # Exact verified 8-week CM annualized (x 52/8):
    # Opt 1: -631,513.43 * 6.5 = -4,104,837
    # Opt 2: -368,266 * 6.5 = -2,393,729 (let's read summary.json for exact!)
    summary = json.loads((DATA / "summary.json").read_text(encoding="utf-8"))
    scen = pd.read_csv(DATA / "cfo_scenarios.csv")
    opt1 = summary["cfo_summary"]["status_quo_annualized_cm"] / 1e5  # INR lakhs
    opt2 = summary["cfo_summary"]["all_control_fee_annualized_cm"] / 1e5
    blr_mum_8w = float(scen[scen["city"].isin(["Bengaluru", "Mumbai"])]["ctrl_scaled_total_cm_8w"].sum())
    opt3 = blr_mum_8w * (52.0 / 8.0) / 1e5

    vals = [opt1, opt2, opt3]
    colors = [CORAL, AMBER, TEAL]

    fig, ax = plt.subplots(figsize=(8.6, 3.6))
    bars = ax.bar(labels, vals, color=colors, width=0.52)
    ax.axhline(0, color=NAVY, linewidth=1.0)
    ax.set_ylabel("Annualized Night Contribution Margin (₹ Lakhs)")
    ax.set_ylim(-50, 14)
    ax.grid(axis="y", color=GRID, linestyle="--", linewidth=0.6)
    ax.set_axisbelow(True)
    for b, v in zip(bars, vals):
        y = v + 1.2 if v >= 0 else v - 1.5
        va = "bottom" if v >= 0 else "top"
        ax.text(b.get_x() + b.get_width() / 2, y, f"₹{v:+.1f}L / yr",
                ha="center", va=va, fontsize=9.5, fontweight="bold",
                color=TEAL if v >= 0 else CORAL)
    ax.set_title("Annualized Night Owl Contribution Margin by Strategic Option", pad=12, fontsize=12, fontweight="bold", color=NAVY)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    fig.savefig(FIG / "fig5_cfo_scenarios.png")
    plt.close(fig)


def main() -> None:
    chart_1_cm_waterfall()
    chart_2_city_density_cm()
    chart_3_novelty_effect()
    chart_4_hourly_profile()
    chart_5_cfo_scenarios()
    print("[OK] Generated 5 publication-grade charts in reports/figures/")


if __name__ == "__main__":
    main()
