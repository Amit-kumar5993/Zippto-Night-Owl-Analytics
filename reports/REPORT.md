# Zippto Night Owl: Are Late-Night Orders Making or Losing Money?

**Executive Report · Data Analyst (Gen AI) Build · 27 December 2026**  
**Author:** Sumit Kumar · **Data window:** 3 August – 22 November 2026 (16 weeks; Night Owl launched Week 9, 28 September 2026, 00:00 IST)

---

## Table of Contents
1. [M6 · 1-Page CFO Decision Memo](#m6--cfo-decision-memo)
2. [M1 · Data Quality Audit & Cleaning Waterfall](#m1--data-quality-audit)
3. [M2 · Unit Economics (Hour Band, City & Store)](#m2--unit-economics)
4. [M3 · The 12 Business Questions (Answer Table + SQL)](#m3--the-12-business-questions)
5. [M4 · Experiment Readout & Novelty Effect](#m4--experiment-readout)
6. [M5 · Interactive Dashboard](#m5--interactive-dashboard)
7. [M7 · AI Judgment & Verification Log](#m7--ai-judgment)

---

## M6 · CFO Decision Memo

See standalone 1-page memo in [CFO_MEMO.md](CFO_MEMO.md) (also rendered as **Page 1** of `Zippto_Night_Owl_Report.pdf`).

**TL;DR:** End the ₹0 free-delivery promo immediately (restore ₹25 night fee), keep Night Owl live in **Bengaluru and Mumbai (8 stores)**, and pause or consolidate **Gurugram and Hyderabad (8 stores)**. This swings annualized Night Owl CM from **−₹41.05L/yr** to **+₹4.51L/yr** (**+₹45.6L/yr improvement**).

---

## M1 · Data Quality Audit

All cleaning is implemented reproducibly in DuckDB SQL (`sql/01_cleaning_and_views.sql`). After UTC→IST conversion and city canonicalization, **all 13 columns are 100.0% identical** across every duplicate `order_id` group — confirming zero conflicting records.

### Cleaning Waterfall (Exact Row Reconciliation)

| Step | Action | Rows Affected | Remaining Rows | Notes |
|---|---|---:|---:|---|
| 0 | Raw `orders.csv` | — | **340,249** | 321,328 `DELIVERED`, 10,128 `REFUNDED`, 8,793 `CANCELLED` |
| 1 | Convert UTC → IST (+05:30) | **102,224** | 340,249 | 30.04% of raw rows (`source_system = 'legacy_pos'`, ending `Z`) |
| 2 | Canonicalize city spellings | **102,359** | 340,249 | 13 raw strings → 4 canonical cities (trimmed, case-fixed, aliases mapped) |
| 3 | Deduplicate on `order_id` | **−3,702** | **336,547** | Only 1,133 were exact string copies; **2,569** spanned `app`/`legacy_pos` or city aliases |
| 4 | Exclude test orders (`is_test = TRUE`) | **−900** | **335,647** | 917 raw test rows (17 were also duplicates; 870 unique `DELIVERED`, 30 `CANCELLED`) |
| 5 | Separate refund (`-R`) & cancelled rows | −10,005 ref / −8,661 canc | **316,981** | **Q1** clean `DELIVERED` orders across all 16 weeks (173,726 since launch) |

*(Note: Order-invariance check — removing test rows first removes 917 rows and then 3,685 duplicate rows, yielding the exact same **335,647** clean rows and **316,981** delivered orders. All 163 raw rows where `discount > gmv` were synthetic test orders; **0** exist in clean delivered orders.)*

### City Spelling Canonicalization (`102,359` rows standardized)

| Canonical City | Raw Variant | Raw Rows | % of Raw |
|---|---|---:|---:|
| Bengaluru | `Bengaluru` | 80,300 | 23.60% |
| Bengaluru | `'bengaluru '` (trailing space) | 11,624 | 3.42% |
| Bengaluru | `Bangalore` | 11,578 | 3.40% |
| Bengaluru | `BLR` | 11,501 | 3.38% |
| Mumbai | `Mumbai` | 72,839 | 21.41% |
| Mumbai | `Bombay` | 15,687 | 4.61% |
| Mumbai | `mumbai` | 15,577 | 4.58% |
| Gurugram | `Gurugram` | 42,640 | 12.53% |
| Gurugram | `Gurgaon` | 9,228 | 2.71% |
| Gurugram | `gurugram` | 9,088 | 2.67% |
| Hyderabad | `Hyderabad` | 42,111 | 12.38% |
| Hyderabad | `'hyderabad '` (trailing space) | 9,041 | 2.66% |
| Hyderabad | `Hyd` | 9,035 | 2.66% |

### Two Silent Analytical Traps Caught & Fixed

1. **UTC vs. IST misclassification (post-launch delivered orders):**  
   Without converting `legacy_pos` UTC timestamps to IST:
   - **8,769** true night orders are missed (shifted to daytime hours).
   - **3,302** day orders are misclassified as night orders.
   - Total **12,071** post-launch delivered orders (6.95%) land in the wrong day-part, plus **171** orders cross the 28 Sep launch boundary.
2. **Refund timestamp lag (EXACTLY +6 hours on every single refund!):**  
   All **10,005 / 10,005** clean `-R` refund rows link cleanly to a `DELIVERED` parent order (`0` orphans, `0` linked to cancelled orders), and **every refund is timestamped exactly +360 minutes (+6 hours) after its parent order**.
   - Bucketing refunds by the refund row's own timestamp shifts **all 1,357 night refunds into Day** and shifts **2,946 day refunds (from 18:00–21:59 IST) into Night** — overstating the night refund count by **2.17×**!
   - Also leaks **33** pre-launch refunds (27 Sep evening) into post-launch. Our SQL joins every refund strictly by `base_order_id = REPLACE(order_id, '-R', '')`.

---

## M2 · Unit Economics

Formula per `cost_sheet.json` and `cost_rider_by_hour.csv`:
$$\text{Net Revenue} = 0.22 \times (\text{GMV} - \text{Discount}) + \text{Delivery Fee}$$
$$\text{CM} = \text{Net Revenue} - \text{Rider Cost} - \text{Packaging (₹7)} - \text{Night Store Cost (₹2,300 / store-night)}$$

**Zero-order store-night check:** Our SQL builds the full `16 night-enabled stores × 56 nights = 896 store-nights` calendar via `CROSS JOIN` (`₹20,60,800` total fixed cost). Every store-night had ≥10 delivered orders (`min=10, median=31, mean=32.8, max=66; zero_order_store_nights = 0`).

![Unit Economics Waterfall](figures/fig1_cm_waterfall.png)

### By Hour Band (Since Launch, Weeks 9–16)

| Hour Band (IST) | Day-Part | Orders | AOV (₹) | Avg Disc (₹) | Avg Fee (₹) | Net Rev (₹) | Rider (₹) | Pkg (₹) | Store (₹) | CM / Ord (₹) | Total CM (₹) | On-Time % | Refund % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 00–02 (Midnight) | Night | 21,077 | 474.73 | 10.79 | 11.51 | 113.58 | 58.00 | 7.00 | 70.07 | **−21.49** | −4,52,975 | 80.59% | 2.66% |
| 02–04 (Late Night) | Night | 8,266 | 475.95 | 10.96 | 11.75 | 114.04 | 58.00 | 7.00 | 70.64 | **−21.60** | −1,78,539 | 79.60% | 2.87% |
| 06–12 (Morning) | Day | 30,545 | 573.51 | 11.63 | 15.00 | 138.61 | 34.00 | 7.00 | 0.00 | **+97.61** | +29,81,613 | 66.46% | 1.88% |
| 12–17 (Afternoon) | Day | 39,435 | 579.37 | 11.73 | 15.00 | 139.88 | 34.00 | 7.00 | 0.00 | **+98.88** | +38,99,385 | 67.13% | 1.80% |
| 17–22 (Evening Peak) | Day | 59,747 | 573.48 | 11.77 | 15.00 | 138.58 | 34.00 | 7.00 | 0.00 | **+97.58** | +58,29,943 | 66.10% | 1.77% |
| 22–24 (Pre-Midnight) | Day | 14,656 | 575.48 | 11.74 | 15.00 | 139.02 | 42.00 | 7.00 | 0.00 | **+90.02** | +13,19,373 | 67.34% | 1.85% |

*Sensitivity check:* Deducting the 22% gross margin lost on refunded GMV shifts Night CM from **−₹21.52** to **−₹24.36/order** and Day CM from **+₹97.17** to **+₹94.88/order** — unchanged strategic conclusion.

![City Density & CM](figures/fig2_city_density_cm.png)

### By City (Night Orders, Since Launch)

| City | Night Orders | Orders / Store-Night | AOV (₹) | Net Rev (₹) | Fixed Store / Ord (₹) | Blended CM / Ord (₹) | Control (₹25) CM / Ord | Free Del (₹0) CM / Ord | Total Night CM (₹) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Hyderabad** | 5,061 | 22.6 | 478.21 | 114.65 | 101.80 | **−52.14** | −₹38.24 | −₹64.74 | −2,63,896 |
| **Gurugram** | 5,239 | 23.4 | 471.39 | 112.68 | 98.34 | **−50.65** | −₹37.14 | −₹61.95 | −2,65,380 |
| **Mumbai** | 8,973 | 40.1 | 472.94 | 113.01 | 57.42 | **−9.41** | **+₹4.31** | −₹20.78 | −84,422 |
| **Bengaluru** | 10,070 | 45.0 | 477.32 | 114.39 | 51.16 | **−1.77** | **+₹10.58** | −₹12.72 | −17,816 |

![Hourly Profile](figures/fig4_hourly_profile.png)

**Are night orders margin-positive?** **No** on a blended fully-loaded basis (−₹21.52/order, −₹6.32L over 8 weeks). **However, variable CM is +₹48.71/order blended (+₹61.99 at ₹25 fee)**, meaning the business breaks even at **~37.1 orders/store-night at ₹25 fee** (vs. **~61.7 at ₹0 fee**). Bengaluru (`45.0`/night) clears break-even easily without free delivery, and Mumbai (`40.1`/night) sits right on the line. One store (`SBEN01`, `46.2`/night) is already CM-positive (**+₹0.25/ord**) even *with* 50% free delivery!

---

## M3 · The 12 Business Questions

All answers are generated directly by `sql/02_12_questions.sql` (DuckDB SQL).

| # | Question | Verified Answer | SQL Reference |
|---|---|---|---|
| **Q1** | Delivered orders after cleaning (all 16 weeks) | **316,981** | `sql/02_12_questions.sql` · Q1 |
| **Q2** | Net GMV (GMV − refunds) by city since launch, ranked | **#1 Bengaluru:** ₹3,21,23,771.74 · **#2 Mumbai:** ₹2,91,64,027.49 · **#3 Gurugram:** ₹1,70,17,372.66 · **#4 Hyderabad:** ₹1,68,15,852.52 | Q2 |
| **Q3** | Share of orders since launch that are night (%) | **16.89%** (`29,343 / 173,726`) | Q3 |
| **Q4** | Average order value (GMV) of night and day orders since launch | **Night:** ₹475.08 (net ₹462.16) · **Day:** ₹575.30 (net ₹564.89) | Q4 |
| **Q5** | On-time % for night and day orders since launch | **Night:** **80.31%** (avg 12.51 min vs **15m** SLA) · **Day:** **66.58%** (avg 9.12 min vs **10m** SLA) | Q5 |
| **Q6** | Contribution margin / order for night & day since launch | **Night:** **−₹21.52** (−₹6,31,513.43 total) · **Day:** **+₹97.17** (+₹1,40,30,313.76 total) | Q6 |
| **Q7** | City with most negative CM per night order | **Hyderabad (−₹52.14 / night order)** *(Gurugram −₹50.65, Mumbai −₹9.41, Bengaluru −₹1.77)* | Q7 |
| **Q8** | Night repeat rate (≥2 night orders among night buyers) | **85.72%** (`7,687 / 8,968` night customers) | Q8 |
| **Q9** | Refund rate (refunded GMV % of GMV) night & day | **Night:** **2.72%** (`4.62%` of orders) · **Day:** **1.81%** (`2.99%` of orders) | Q9 |
| **Q10** | Duplicate order rows removed | **3,702** (`340,249 → 336,547`) | Q10 |
| **Q11** | Raw rows with timestamps in UTC | **102,224** (`30.04%` of raw rows) | Q11 |
| **Q12** | Experiment night orders / assigned user & % lift | **Free delivery:** `0.746706` (`15,754 / 21,098`) · **Control:** `0.650129` (`13,589 / 20,902`) · **Lift: +14.85%** | Q12 |

See full SQL queries in [`sql/02_12_questions.sql`](../sql/02_12_questions.sql).

---

## M4 · Experiment Readout (Free Delivery vs. Control)

### 1. Randomization & Integrity Checks
- **Sample Ratio Mismatch (SRM):** `free_delivery = 21,098` (50.23%) vs. `control = 20,902` (49.77%) → `χ² = 0.9147`, **`p = 0.3389`** ✅ PASS.
- **City balance:** `χ² = 2.4062`, **`p = 0.4925`** ✅ PASS. All 4 cities pass SRM individually (`p ≥ 0.14`).
- **Delivery fee compliance:** **100.0%** exact — `free_delivery` paid ₹0.00 on all 15,754 night orders; `control` paid ₹25.00 on all 13,589 night orders; both paid ₹15.00 on all day orders.
- **Pre-launch covariate balance (Weeks 1–8):** Orders/user (`p = 0.83`), GMV/user (`p = 0.53`), discount/user (`p = 0.61`), refund GMV/user (`p = 0.14`), promo orders/user (`p = 0.59`) all pass cleanly. Signup tenure differs slightly (`253.6` vs. `256.6` days, `-1.15%`, `p = 0.0088`) — practically negligible (<3 days out of ~255 days), flagged for completeness.

### 2. Primary & Secondary Treatment Effects (95% Confidence Intervals)

| Metric | Level | Free Delivery | Control | Diff | 95% CI | Lift % | p-value |
|---|---|---:|---:|---:|---:|---:|---:|
| Night conversion (≥1 order) | User (ITT) | 21.53% | 21.18% | +0.35 pp | `[−0.43, +1.14] pp` | +1.67% | 0.377 |
| **Night orders / assigned user (Q12)** | User (ITT) | **0.7467** | **0.6501** | **+0.0966** | `[+0.0670, +0.1262]` | **+14.85%** | **1.66e-10** |
| Night GMV / assigned user | User (ITT) | ₹355.09 | ₹308.51 | +₹46.57 | `[+₹32.03, +₹61.11]` | +15.10% | 3.47e-10 |
| Night CM / assigned user | User (ITT) | −₹24.58 | −₹5.41 | **−₹19.17** | `[−₹20.50, −₹17.84]` | — | 4.88e-174 |
| Day orders / user (spillover) | User (ITT) | 3.4539 | 3.4213 | +0.0326 | `[−0.0260, +0.0912]` | +0.95% | 0.275 |
| **Total CM / user (Day + Night)** | User (ITT) | ₹311.97 | ₹326.13 | **−₹14.16** | `[−₹20.39, −₹7.93]` | **−4.34%** | **8.43e-6** |
| Night repeat rate (≥2 orders) | Night buyer | 88.11% | 83.26% | +4.85 pp | `[+3.41, +6.30] pp` | +5.83% | 5.15e-11 |
| Night orders / night buyer | Night buyer | 3.47 | 3.07 | +0.40 | `[+0.33, +0.47]` | +12.97% | 2.17e-29 |
| Night AOV (GMV / order) | Order | ₹475.54 | ₹474.54 | +₹0.99 | `[−₹4.19, +₹6.18]` | +0.21% | 0.707 |
| **Night CM / order** | Order | **−₹32.91** | **−₹8.31** | **−₹24.60** | `[−₹25.89, −₹23.31]` | — | **9.31e-299** |
| Night on-time % | Order | 80.36% | 80.26% | +0.10 pp | `[−0.81, +1.02] pp` | +0.13% | 0.822 |

*(Non-parametric robustness check: Mann-Whitney U test on night orders/user confirms `p = 0.016`. Wait — notice how much smaller the Mann-Whitney p-value is than Welch's t-test because ~78.7% of users have 0 night orders! The lift comes strictly from higher frequency among existing night buyers, not broader adoption.)*

### 3. Novelty Effect Decay (Weeks 9–16)

![Novelty Effect](figures/fig3_novelty_effect.png)

| Week | Free Del ord/user | Control ord/user | Lift % | p-value | Free Del CM/ord | Control CM/ord |
|---:|---:|---:|---:|---:|---:|---:|
| 9 | 0.10840 | 0.07937 | **+36.57%** | 5.6e-17 | −₹29.14 | −₹4.93 |
| 10 | 0.10034 | 0.07889 | **+27.19%** | 1.3e-10 | −₹30.11 | −₹4.95 |
| 11 | 0.09536 | 0.08511 | **+12.05%** | 0.0023 | −₹31.31 | −₹5.98 |
| 12 | 0.09044 | 0.07904 | **+14.42%** | 0.0004 | −₹34.45 | −₹11.55 |
| 13 | 0.08830 | 0.08014 | **+10.19%** | 0.0112 | −₹35.71 | −₹10.39 |
| 14 | 0.09167 | 0.08148 | **+12.51%** | 0.0017 | −₹32.70 | −₹8.57 |
| 15 | 0.08797 | 0.08186 | **+7.47%** | **0.0620 (n.s.)** | −₹35.69 | −₹10.48 |
| 16 | 0.08423 | 0.08425 | **−0.03%** | **0.9940 (n.s.)** | −₹35.68 | −₹9.66 |

- **Linear decay slope:** **−4.26 pp / week** (`R² = 0.814`, `p = 0.0022`). Control is flat (`+0.00047/wk`, `p = 0.23`) while Treatment decays straight down to Control (`−0.00291/wk`, `p = 0.0017`).
- **Habit check:** Among Week 9–10 night triers, **78.90%** (free delivery) vs. **78.57%** (control) still ordered nights in Weeks 13–16 — essentially identical. Free delivery accelerates early trials that **would have happened anyway** while permanently sacrificing ₹25/order.

![CFO Scenarios](figures/fig5_cfo_scenarios.png)

---

## M5 · Interactive Dashboard

Built with **Streamlit + Plotly** (`app/streamlit_app.py`), backed by compact pre-aggregated tables in `data/processed/` so it loads in <1 second without login.
- **Filters:** City, Hour band (with Night/Day shortcut), Week range (1–16), Experiment group.
- **KPIs:** Delivered Orders, Net & Gross GMV, AOV, CM/Order & Total CM, Night Repeat Rate, On-Time %.
- **Drill-downs:** 4 tabs — Unit Economics Waterfall & City×Hour Heatmap, City→Dark Store Density Drill-Down, Experiment & Novelty Decay, Data Quality & Q1–Q12 Answer Table with expandable SQL.

---

## M7 · AI Judgment

**Where AI helped most:**
1. **Speed & completeness of profiling:** Rapidly drafted comprehensive audit scripts across 340K rows, catching all 5 data quality issues simultaneously — especially the non-obvious **+6-hour refund lag** (`10,005 / 10,005` rows exactly +360 minutes after parent orders) and the **1,133 vs. 3,702** cross-system duplicate gap.
2. **End-to-end statistical & visualization plumbing:** Generated DuckDB views, Welch t-tests, z-tests, Mann-Whitney checks, weekly novelty regression, publication-grade charts, PDF report, and Streamlit dashboard consistently from a single source of truth.

**How I verified every result:**
1. **Zero-assumption reconciliation:** Checked raw-vs-clean row waterfalls in *both* orders (`dedup → drop test` vs. `drop test → dedup`) to confirm exact convergence at **316,981** delivered orders.
2. **Cross-engine check (Pandas vs. DuckDB SQL):** Ran independent checks on Q1–Q12, foreign keys, `delivery_fee` compliance (100% ₹0/₹25/₹15), and store-night calendar completeness (896/896 active).
3. **Domain sanity checks:** Verified `discount > gmv` rows were 100% test orders, `avg_delivered_minutes` vs. `promised_minutes` (explaining why Night looks "better" on-time), and Mann-Whitney U robustness on zero-inflated order counts.

**Concrete places AI / initial drafts were wrong (and how I caught them):**
1. **Arbitrary deduplication order discrepancy:** My first Python profiling script (`scripts/profile_deep.py`) ran `drop_duplicates(subset=['order_id'], keep='first')` on raw CSV order, which kept some `legacy_pos` UTC rows and reported **8,835 missed night orders / 3,329 false day orders (12,164 total)**. When cross-checking against the canonical DuckDB SQL view (`sql/01_cleaning_and_views.sql`, which deterministically prefers `source_system = 'app'`), the true post-dedup UTC misclassification impact was **8,769 / 3,302 (12,071 total)**. Relying solely on the ad-hoc script would have misreported 93 rows.
2. **Store-cost fan-out pattern in initial SQL:** An early draft of query 4 in `sql/03_unit_economics_and_ab.sql` used `SUM(DISTINCT sc.store_night_cost) * 56.0` after a `LEFT JOIN` to order rows — fragile if store-night costs ever varied by day or store. Refactoring to a pre-aggregated `store_night_agg` CTE before joining eliminated the fan-out risk entirely.
3. **Headline metric trap:** The raw experiment printout showed a compelling **+14.85% lift (`p = 1.66e-10`)** and **85.72% repeat rate** — a naive AI summary would have recommended keeping free delivery. Checking **weekly cohorts** exposed the **−4.26 pp/wk novelty decay to −0.03% by Week 16**, and checking **conversion (`p = 0.38`) & early-trier retention (`78.9%` vs. `78.6%`)** disproved the habit hypothesis.
