# Zippto Night Owl · Are Late-Night Orders Making or Losing Money?

End-to-end analytics case study evaluating Zippto's **00:00–04:00 IST** late-night delivery launch (Week 9, 28 Sep 2026) and randomized `free_delivery` experiment across **340,249 raw rows / 316,981 cleaned delivered orders** in 4 cities over 16 weeks.

## Executive Verdict

- **Do not kill Night Owl globally, and do not keep free delivery.**
- Blended Night Owl loses **−₹21.52/order** (**−₹6.32L over 8 weeks / −₹41.05L annualized**) vs. **+₹97.17/order** Day — **not** because unit economics are broken (`+₹61.99` variable CM at ₹25 fee), but because **Hyderabad (`−₹52.14`)** and **Gurugram (`−₹50.65`)** sit at `<⅓` of the ~37 orders/store-night break-even density and the **₹0 fee waiver destroys ₹24.60/order**.
- **Novelty effect kills Growth's thesis:** Free delivery's **+14.85%** overall lift (`p = 1.66e-10`) collapses linearly at **−4.26 pp/week** (`R² = 0.81`, `p = 0.002`) from **+36.6% (Week 9)** to **−0.03% (Week 16, `p = 0.994`)**, with zero conversion lift (`p = 0.38`), zero AOV lift (`p = 0.71`), zero day spillover (`p = 0.28`), and identical early-trier retention (`78.90%` vs. `78.57%`).
- **Recommendation:** Restore the ₹25 night fee globally, keep **Bengaluru & Mumbai (8 stores)** live, and pause/consolidate **Gurugram & Hyderabad (8 stores)** → **+₹4.51L/yr (+₹45.6L/yr EBITDA swing)**.

## Repository Structure

```text
├── sql/
│   ├── 01_cleaning_and_views.sql      # Canonical DuckDB cleaning pipeline (M1)
│   ├── 02_12_questions.sql            # Exact standalone SQL queries for Q1–Q12 (M3)
│   └── 03_unit_economics_and_ab.sql   # Hour-band, city, store & weekly A/B tables (M2, M4)
├── scripts/
│   ├── profile_raw.py                 # Zero-assumption raw data audit
│   ├── profile_deep.py                # Edge-case verification (UTC shift, refund lag)
│   ├── build_pipeline.py              # Runs DuckDB SQL + SciPy stats -> data/processed/
│   ├── build_charts.py                # Generates 5 high-DPI matplotlib PNG charts
│   ├── build_report_pdf.py            # Generates ReportLab PDF report (CFO memo on p.1)
│   └── build_notebook.py              # Generates reproducible Jupyter notebook
├── notebooks/
│   └── zippto_night_owl_analysis.ipynb
├── app/
│   └── streamlit_app.py               # Interactive M5 dashboard (Streamlit + Plotly)
├── data/
│   ├── raw/                           # Place orders.csv + dimension/cost files here
│   └── processed/                     # Compact aggregated CSV/JSON tables for dashboard
├── reports/
│   ├── CFO_MEMO.md                    # Standalone 1-page CFO decision memo (M6)
│   ├── REPORT.md                      # Full report (M1–M7 + Q1–Q12 + AI judgment)
│   ├── Zippto_Night_Owl_Report.pdf    # Shareable PDF report (CFO memo on Page 1)
│   └── figures/                       # Embedded report charts
└── requirements.txt
```

## Key Answers (M3 · The 12 Business Questions)

| # | Question | Verified Answer |
|---|---|---|
| Q1 | Delivered orders after cleaning (16 weeks) | **316,981** |
| Q2 | Net GMV by city since launch, ranked | **#1 Bengaluru** ₹32.12M · **#2 Mumbai** ₹29.16M · **#3 Gurugram** ₹17.02M · **#4 Hyderabad** ₹16.82M |
| Q3 | Share of orders since launch that are night | **16.89%** (`29,343 / 173,726`) |
| Q4 | AOV (gross GMV) night / day since launch | **Night ₹475.08** · **Day ₹575.30** |
| Q5 | On-time % night / day since launch | **Night 80.31%** (15m SLA, avg 12.51m) · **Day 66.58%** (10m SLA, avg 9.12m) |
| Q6 | Contribution margin / order night / day | **Night −₹21.52** (−₹6.32L) · **Day +₹97.17** (+₹140.30L) |
| Q7 | City with most negative CM / night order | **Hyderabad (−₹52.14)** *(Gurugram −₹50.65)* |
| Q8 | Night repeat rate (≥2 night orders) | **85.72%** (`7,687 / 8,968`) |
| Q9 | Refund rate (refunded GMV / GMV) | **Night 2.72%** · **Day 1.81%** |
| Q10 | Duplicate order rows removed | **3,702** (`340,249 → 336,547`) |
| Q11 | Raw rows with timestamps in UTC | **102,224** (`30.04%`, all `legacy_pos`) |
| Q12 | Experiment night orders/user & % lift | **0.7467 vs 0.6501 (+14.85% lift, `p = 1.66e-10`)** |

## Methodology

1. **Data Quality & Canonical Cleaning (M1 — DuckDB SQL):** Converted all `102,224` `legacy_pos` UTC (`Z`) timestamps by `+05:30` to IST, canonicalized `102,359` messy city strings across 13 variants into 4 cities, deduplicated `3,702` duplicate `order_id` rows (preferring `app/IST`), excluded `900` unique test rows, and linked all `10,005` `-R` refund rows to their parent `DELIVERED` order via `base_order_id` (fixing an exact `+6h` refund timestamp lag).
2. **Unit Economics (M2):** Per `cost_sheet.json`, `Net Revenue = 0.22 × (GMV − Discount) + Delivery Fee` and `CM = Net Revenue − Rider − ₹7 Packaging − ₹2,300 / night-enabled store-night`. Built a full `CROSS JOIN` calendar (`16 stores × 56 nights = 896 store-nights`) to capture zero-order store-nights cleanly.
3. **Experiment Analysis (M4 — SciPy):** Audited Sample Ratio Mismatch (`χ²`, overall & by city), pre-launch covariate balance (Weeks 1–8), delivery-fee compliance (`100%`), ITT treatment effects via Welch's t-test and two-proportion z-test with 95% CIs, Mann-Whitney U robustness, day-order spillover/cannibalization, weekly novelty decay (OLS trend across Weeks 9–16), and early-trier retention.
4. **AI Verification (M7):** Cross-checked DuckDB SQL vs. Pandas, tested order-invariance of deduplication vs. test removal, verified zero clean `discount > gmv` rows, and visually inspected every rendered chart and PDF page.

## Reproduce Locally

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Download raw dataset into data/raw/ (gitignored)
#    https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip

# 3. Run full DuckDB SQL + SciPy stats pipeline, charts, PDF report, and notebook
python scripts/build_pipeline.py
python scripts/build_charts.py
python scripts/build_report_pdf.py
python scripts/build_notebook.py

# 4. Launch interactive Streamlit dashboard (no raw CSV needed; uses data/processed/)
streamlit run app/streamlit_app.py
```

## Deploy to Streamlit Community Cloud

1. Push this repository to a **public GitHub repository** (`Zippto-Night-Owl-Analytics`).
2. Go to [share.streamlit.io](https://share.streamlit.io) → **Create app** → **Deploy a public app from GitHub**.
3. Configure:
   - **Repository:** `<your-github-username>/Zippto-Night-Owl-Analytics`
   - **Branch:** `main`
   - **Main file path:** `app/streamlit_app.py`
4. Click **Deploy!** — no secrets or raw CSV files are required because the dashboard reads compact pre-aggregated tables in `data/processed/` (~480 KB total).

## Deliverables Checklist

- **M1 Data quality:** [reports/REPORT.md](reports/REPORT.md#m1--data-quality-audit) & `sql/01_cleaning_and_views.sql`
- **M2 Unit economics:** [reports/REPORT.md](reports/REPORT.md#m2--unit-economics) & `sql/03_unit_economics_and_ab.sql`
- **M3 The 12 questions:** [reports/REPORT.md](reports/REPORT.md#m3--the-12-business-questions) & `sql/02_12_questions.sql`
- **M4 Experiment readout:** [reports/REPORT.md](reports/REPORT.md#m4--experiment-readout)
- **M5 Dashboard:** `app/streamlit_app.py` (Streamlit Community Cloud ready — point main file to `app/streamlit_app.py`)
- **M6 CFO memo (1 page):** [reports/CFO_MEMO.md](reports/CFO_MEMO.md) & Page 1 of [reports/Zippto_Night_Owl_Report.pdf](reports/Zippto_Night_Owl_Report.pdf)
- **M7 AI judgment:** [reports/REPORT.md](reports/REPORT.md#m7--ai-judgment)
