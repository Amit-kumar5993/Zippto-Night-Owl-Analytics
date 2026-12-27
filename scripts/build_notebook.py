"""Build a clean, reproducible Jupyter notebook: notebooks/zippto_night_owl_analysis.ipynb"""
from __future__ import annotations

import json
from pathlib import Path
import nbformat as nbf

ROOT = Path(__file__).resolve().parent.parent
NB_DIR = ROOT / "notebooks"
NB_DIR.mkdir(parents=True, exist_ok=True)

summary = json.loads((ROOT / "data" / "processed" / "summary.json").read_text(encoding="utf-8"))
sql_02 = (ROOT / "sql" / "02_12_questions.sql").read_text(encoding="utf-8")

nb = nbf.v4.new_notebook()
nb.cells = [
    nbf.v4.new_markdown_cell(
        "# Zippto Night Owl: Unit Economics, Experiment Readout & 12 Business Questions\n\n"
        "**Objective:** Settle whether Zippto's midnight-to-4 AM IST delivery window (`Night Owl`, launched Week 9 / 28 Sep 2026) "
        "is making or losing money, and whether the randomized `free_delivery` experiment builds a profitable habit.\n\n"
        "**Verdict:** Blended Night Owl loses **−₹21.52/order (−₹6.32L over 8 weeks / −₹41.05L annualized)** due to low store density "
        "in **Hyderabad (−₹52.14/ord)** and **Gurugram (−₹50.65/ord)** plus the **₹0 fee waiver (−₹24.60/ord)**. "
        "The **+14.85%** free-delivery lift exhibits a severe novelty decay (**−4.26 pp/week**, collapsing to **−0.03%** by Week 16, `p=0.99`).\n\n"
        "**Recommended action:** End free delivery globally (restore ₹25 fee), keep Bengaluru & Mumbai live (8 stores), and pause/consolidate "
        "Gurugram & Hyderabad → **+₹4.51L/yr (+₹45.6L/yr EBITDA swing)**."
    ),
    nbf.v4.new_code_cell(
        "from pathlib import Path\n"
        "import json\n"
        "import duckdb\n"
        "import pandas as pd\n"
        "import numpy as np\n"
        "from scipy import stats\n\n"
        "ROOT = Path('..').resolve() if Path.cwd().name == 'notebooks' else Path('.').resolve()\n"
        "con = duckdb.connect(database=':memory:')\n"
        "sql_01 = (ROOT / 'sql' / '01_cleaning_and_views.sql').read_text(encoding='utf-8')\n"
        "# Adjust relative data paths if running from notebooks/\n"
        "sql_01 = sql_01.replace(\"'data/raw/\", f\"'{(ROOT / 'data' / 'raw').as_posix()}/\")\n"
        "con.execute(sql_01)\n"
        "print('Loaded canonical DuckDB views cleanly.')"
    ),
    nbf.v4.new_markdown_cell(
        "## M1 · Data Quality Audit & Cleaning Waterfall\n"
        "- Raw `orders.csv`: **340,249** rows\n"
        "- UTC timestamps (`legacy_pos`, trailing `Z`): **102,224** rows (`30.04%`)\n"
        "- Non-canonical city spellings/whitespace: **102,359** rows (13 raw strings → 4 canonical cities)\n"
        "- Duplicate `order_id` rows removed: **3,702** (only **1,133** exact copies; **2,569** span `app`/`legacy_pos`)\n"
        "- Test orders removed after dedup: **900** (917 raw test rows; 17 duplicated; all 163 `discount > gmv` rows were test)\n"
        "- Clean delivered orders (16 weeks): **316,981** (`173,726` since launch; `29,343` night orders)\n"
        "- Refund linkage: all **10,005** `-R` rows are logged **exactly +6 hours** after their parent `DELIVERED` order!"
    ),
    nbf.v4.new_code_cell(
        "sql_03 = (ROOT / 'sql' / '03_unit_economics_and_ab.sql').read_text(encoding='utf-8')\n"
        "def split_stmts(txt):\n"
        "    out = []\n"
        "    for c in txt.split(';'):\n"
        "        lines = [l for l in c.splitlines() if l.strip() and not l.strip().startswith('--')]\n"
        "        if lines: out.append(c.strip())\n"
        "    return out\n"
        "s3 = split_stmts(sql_03)\n"
        "display(con.execute(s3[0]).fetchdf())"
    ),
    nbf.v4.new_markdown_cell("## M2 · Unit Economics by Hour Band, City & Dark Store"),
    nbf.v4.new_code_cell(
        "print('--- By Hour Band (Since Launch) ---')\n"
        "display(con.execute(s3[1]).fetchdf())\n\n"
        "print('--- By City x Day Part (Since Launch) ---')\n"
        "display(con.execute(s3[2]).fetchdf())\n\n"
        "print('--- Night Dark Stores (16 stores x 56 nights = 896 store-nights, 0 empty) ---')\n"
        "display(con.execute(s3[3]).fetchdf())"
    ),
    nbf.v4.new_markdown_cell("## M3 · The 12 Business Questions (Exact DuckDB SQL Queries)"),
    nbf.v4.new_code_cell(
        "sql_02 = (ROOT / 'sql' / '02_12_questions.sql').read_text(encoding='utf-8')\n"
        "for i, stmt in enumerate(split_stmts(sql_02), start=1):\n"
        "    print(f'=== Q{i} ===')\n"
        "    display(con.execute(stmt).fetchdf())"
    ),
    nbf.v4.new_markdown_cell("## M4 · Free-Delivery Experiment Readout, SRM & Novelty Decay"),
    nbf.v4.new_code_cell(
        "m4_balance = pd.read_csv(ROOT / 'data' / 'processed' / 'm4_balance.csv')\n"
        "m4_effects = pd.read_csv(ROOT / 'data' / 'processed' / 'm4_effects.csv')\n"
        "m4_novelty = pd.read_csv(ROOT / 'data' / 'processed' / 'm4_novelty.csv')\n"
        "summary = json.loads((ROOT / 'data' / 'processed' / 'summary.json').read_text(encoding='utf-8'))\n\n"
        "print('SRM overall:', summary['srm_overall'])\n"
        "print('City balance:', summary['city_balance'])\n"
        "print('Novelty trend:', summary['novelty_trend'])\n"
        "print('Habit check:', summary['habit_check'])\n\n"
        "display(m4_balance)\n"
        "display(m4_effects)\n"
        "display(m4_novelty)"
    ),
    nbf.v4.new_code_cell(
        "# Visual check: Weekly novelty decay\n"
        "import matplotlib.pyplot as plt\n"
        "fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4))\n"
        "ax1.plot(m4_novelty['week_num'], m4_novelty['orders_per_user_treat'], marker='o', label='Free Delivery (₹0)')\n"
        "ax1.plot(m4_novelty['week_num'], m4_novelty['orders_per_user_ctrl'], marker='s', label='Control (₹25)')\n"
        "ax1.set_title('Weekly Night Orders / Assigned User'); ax1.set_xlabel('Week'); ax1.legend(); ax1.grid(alpha=0.3)\n"
        "ax2.bar(m4_novelty['week_num'], m4_novelty['lift_pct'], color='#6D28D9')\n"
        "ax2.axhline(0, color='black', lw=0.8)\n"
        "ax2.set_title('Free-Delivery % Lift Decay (Wk 9→16)'); ax2.set_xlabel('Week'); ax2.set_ylabel('Lift %'); ax2.grid(alpha=0.3)\n"
        "plt.tight_layout(); plt.show()"
    ),
]

nb.metadata = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python", "version": "3.12"},
}

out_path = NB_DIR / "zippto_night_owl_analysis.ipynb"
nbf.write(nb, out_path)
print(f"[OK] Wrote {out_path}")
