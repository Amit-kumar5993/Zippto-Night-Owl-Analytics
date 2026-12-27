# CFO DECISION MEMO · Zippto Night Owl (00:00–04:00 IST)

**To:** Chief Financial Officer, Zippto · **From:** Data Analytics · **Date:** 27 December 2026  
**Subject:** Keep Night Owl selectively — end free delivery immediately, pause Gurugram & Hyderabad until density improves

---

## Decision

**Do not shut down Night Owl globally, and do not keep subsidizing it with free delivery.**  
Effective immediately, **(1) end the ₹0 free-delivery promotion** across all cities (restore the ₹25 night delivery fee), **(2) keep Night Owl live in Bengaluru and Mumbai (8 stores)**, and **(3) pause overnight operations in Gurugram and Hyderabad (8 stores)** until store catchments can reach ≥37 orders/store-night.

**Bottom-line impact:** Turns Night Owl from a **−₹6.32L / 8-week loss (−₹41.0L annualized)** into **+₹0.69L / 8 weeks (+₹4.5L annualized)** — a **+₹45.6L/yr EBITDA swing** with zero volume-growth assumptions required.

---

## Three Pieces of Evidence

### 1. Night losses are driven by low store density in 2 cities — not broken unit economics everywhere
- Blended across 8 weeks (29,343 delivered orders, 896 store-nights), Night Owl loses **−₹21.52/order** (vs. **+₹97.17/order** Day), totaling **−₹6.32L** (`₹113.71` net rev − `₹58.00` rider − `₹7.00` packaging − `₹70.23` fixed store cost).
- **Variable contribution margin before fixed store cost is healthy: +₹48.71/order blended (+₹61.99 at ₹25 fee).** Every city earns almost identical AOV (`₹471–₹478`) and net revenue (`₹113–₹115`).
- The gap is **fixed cost dilution** (`₹2,300/store-night`): **Bengaluru (`45.0` ord/store-night, `−₹1.77/ord`)** and **Mumbai (`40.1`, `−₹9.41/ord`)** clear the ~37-order break-even hurdle at a ₹25 fee (Bengaluru flips to **+₹7.90/ord**, **+₹75.4K/8 wks**; Mumbai reaches **−₹0.74/ord**, essentially breakeven). **Gurugram (`23.4`, `−₹50.65/ord`)** and **Hyderabad (`22.6`, `−₹52.14/ord`)** sit at <⅓ of break-even per cohort (10.6–10.7 control orders/store-night) and generate **84% of total losses (−₹5.29L / 8 wks)**.

### 2. Free delivery burns ₹24.60/order and its order lift disappears completely by Week 16
- Randomization passes SRM (`χ² = 0.91`, `p = 0.34`) and 5/6 pre-launch covariates balance cleanly. Overall, free delivery lifts night orders/assigned user by **+14.85%** (`0.7467` vs. `0.6501`, `p = 1.66e-10`), **but does not attract new night buyers** (conversion: `21.53%` vs. `21.18%`, `p = 0.38`) and **does not change AOV** (`₹475.54` vs. `₹474.54`, `p = 0.71`).
- **Severe novelty effect:** The lift decays linearly at **−4.26 pp/week** (`R² = 0.81`, `p = 0.002`) — plunging from **+36.6% in Week 9** to **+7.5% in Week 15 (`p = 0.062`)** and **−0.03% in Week 16 (`p = 0.994`)**.
- **Pure margin destruction:** Free delivery cuts night CM by **−₹24.60/order** (`−₹32.91` vs. `−₹8.31`, 95% CI `[−₹25.89, −₹23.31]`) and **total (Day+Night) CM by −₹14.16/assigned user** (`₹311.97` vs. `₹326.13`, `p = 8.4e-6`).

### 3. Growth's "habit" thesis is not supported by incremental retention or day spillover
- Yes, headline night repeat rate is high (**85.72%**, `7,687 / 8,968` night buyers placed ≥2 night orders), **but free delivery does not create stronger habits**: among Week 9–10 night triers, **78.90%** (free delivery) vs. **78.57%** (control) still ordered nights in Weeks 13–16.
- There is **no spillover into daytime orders** (`3.45` vs. `3.42` day orders/user, `p = 0.28`), and night refund rates are **1.5× higher than day** (`2.72%` vs. `1.81%`). Meanwhile, night's `80.31%` on-time rate masks **3.39 min slower actual delivery** (`12.51` min vs. `9.12` min day) because the night SLA is looser (`15 min` vs. `10 min`).

---

## Strategic Options (Annualized Night Contribution Margin)

| Option | Footprint & Pricing | 8-Week Night CM | Annualized Night CM | Verdict |
|---|---|---:|---:|---|
| 1. Status Quo | 16 stores, 50% free delivery | −₹6.32L | **−₹41.05L / yr** | Reject — burning cash |
| 2. End Free Delivery | 16 stores, ₹25 fee for all | −₹3.68L | **−₹23.94L / yr** | Insufficient — GGN & HYD bleed −₹4.37L/8 wks |
| **3. Selective Profitable Core** | **BLR + MUM (8 stores), ₹25 fee** | **+₹0.69L** | **+₹4.51L / yr** | **Recommend (+₹45.6L/yr swing)** |

---

## Key Risks & Mitigations

1. **Competitive / brand risk in Gurugram & Hyderabad:** Competitors may capture night-only users. *Mitigation:* Before full pause, pilot a 4-week **hub consolidation** (2 stores instead of 4 per city, ₹25 fee + ₹350 min-basket). Two consolidated hubs double density toward ~45 orders/store-night while halving fixed store cost.
2. **Post-fee churn in Bengaluru & Mumbai:** Because Week 16 lift already decayed to −0.03%, removing ₹0 fee carries low churn risk. *Mitigation:* Keep a 10% holdout for 2 weeks to confirm demand holds at control levels; consider consolidating 1 Mumbai store (`SMUM00`, lowest volume at `38.7`/night) if needed.
3. **Unobserved costs & operational drag:** Night cancellations (`1,253` orders, `4.1%` vs. `2.5%` day) and refund-margin loss (`−₹2.84/order` sensitivity, pushing blended Night CM to `−₹24.36`) are not in the headline formula; track **refund-adjusted CM** and **true 10-min vs. 15-min SLA** weekly.
