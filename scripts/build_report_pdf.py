"""Generate polished 4-page PDF report (reports/Zippto_Night_Owl_Report.pdf) using ReportLab.

Registers matplotlib's DejaVuSans TTF so ₹, −, ≥, ×, χ² render flawlessly.
Page 1: Complete 1-page CFO Decision Memo (M6)
Page 2: M1 Data Quality Audit + M3 12 Business Questions
Page 3: M2 Unit Economics + 3 Charts
Page 4: M4 Experiment Readout + Novelty Chart + M7 AI Judgment
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "reports" / "figures"
OUT_PDF = ROOT / "reports" / "Zippto_Night_Owl_Report.pdf"

# Register DejaVuSans TTF from matplotlib for full Unicode (₹, −, χ², ≥, →)
MPL_FONTS = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
pdfmetrics.registerFont(TTFont("DejaVu", str(MPL_FONTS / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DejaVu-Bold", str(MPL_FONTS / "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFont(TTFont("DejaVu-Oblique", str(MPL_FONTS / "DejaVuSans-Oblique.ttf")))
pdfmetrics.registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-Bold", italic="DejaVu-Oblique", boldItalic="DejaVu-Bold")

NAVY = colors.HexColor("#0F172A")
PURPLE = colors.HexColor("#6D28D9")
TEAL = colors.HexColor("#0D9488")
CORAL = colors.HexColor("#E11D48")
SLATE = colors.HexColor("#475569")
LIGHT_BG = colors.HexColor("#F8FAFC")
PURPLE_BG = colors.HexColor("#F5F3FF")
BORDER = colors.HexColor("#CBD5E1")
GRID = colors.HexColor("#E2E8F0")


def build_styles() -> dict[str, ParagraphStyle]:
    return {
        "kicker": ParagraphStyle("kicker", fontName="DejaVu-Bold", fontSize=7.0, textColor=PURPLE, spaceAfter=1.5),
        "memo_title": ParagraphStyle("memo_title", fontName="DejaVu-Bold", fontSize=14.2, textColor=NAVY, leading=17.5, spaceAfter=2.5),
        "meta": ParagraphStyle("meta", fontName="DejaVu", fontSize=7.6, textColor=SLATE, leading=10, spaceAfter=4.5),
        "h2": ParagraphStyle("h2", fontName="DejaVu-Bold", fontSize=10.8, textColor=NAVY, leading=13, spaceBefore=6, spaceAfter=2.5),
        "h3": ParagraphStyle("h3", fontName="DejaVu-Bold", fontSize=8.4, textColor=PURPLE, leading=10.5, spaceBefore=3.5, spaceAfter=1.2),
        "body": ParagraphStyle("body", fontName="DejaVu", fontSize=7.6, textColor=NAVY, leading=10.6, spaceAfter=3),
        "body_sm": ParagraphStyle("body_sm", fontName="DejaVu", fontSize=7.2, textColor=NAVY, leading=9.8, spaceAfter=0),
        "kpi": ParagraphStyle("kpi", fontName="DejaVu", fontSize=7.2, textColor=NAVY, leading=11.0, alignment=TA_CENTER),
        "bullet": ParagraphStyle("bullet", fontName="DejaVu", fontSize=7.55, textColor=NAVY, leading=10.2, leftIndent=9, spaceAfter=1.8),
        "callout": ParagraphStyle("callout", fontName="DejaVu", fontSize=8.0, textColor=NAVY, leading=11.0),
        "caption": ParagraphStyle("caption", fontName="DejaVu-Oblique", fontSize=6.8, textColor=SLATE, leading=8.8, alignment=TA_CENTER, spaceAfter=4),
        "th_l": ParagraphStyle("th_l", fontName="DejaVu-Bold", fontSize=6.8, textColor=colors.white, leading=8.4, alignment=TA_LEFT),
        "th_c": ParagraphStyle("th_c", fontName="DejaVu-Bold", fontSize=6.8, textColor=colors.white, leading=8.4, alignment=TA_CENTER),
        "th_r": ParagraphStyle("th_r", fontName="DejaVu-Bold", fontSize=6.8, textColor=colors.white, leading=8.4, alignment=TA_RIGHT),
        "td_l": ParagraphStyle("td_l", fontName="DejaVu", fontSize=6.7, textColor=NAVY, leading=8.6, alignment=TA_LEFT),
        "td_c": ParagraphStyle("td_c", fontName="DejaVu", fontSize=6.7, textColor=NAVY, leading=8.6, alignment=TA_CENTER),
        "td_r": ParagraphStyle("td_r", fontName="DejaVu", fontSize=6.7, textColor=NAVY, leading=8.6, alignment=TA_RIGHT),
        "td_lb": ParagraphStyle("td_lb", fontName="DejaVu-Bold", fontSize=6.7, textColor=NAVY, leading=8.6, alignment=TA_LEFT),
        "td_rb": ParagraphStyle("td_rb", fontName="DejaVu-Bold", fontSize=6.7, textColor=NAVY, leading=8.6, alignment=TA_RIGHT),
    }


def make_table(rows, col_widths, aligns, S, highlight_last=False, pad_v=3.2):
    align_map_h = {"LEFT": S["th_l"], "CENTER": S["th_c"], "RIGHT": S["th_r"]}
    align_map_d = {"LEFT": S["td_l"], "CENTER": S["td_c"], "RIGHT": S["td_r"]}
    align_map_b = {"LEFT": S["td_lb"], "CENTER": S["td_c"], "RIGHT": S["td_rb"]}
    wrapped = []
    for r_idx, row in enumerate(rows):
        new_r = []
        for c_idx, cell in enumerate(row):
            al = aligns[c_idx]
            if r_idx == 0:
                new_r.append(Paragraph(str(cell), align_map_h[al]))
            elif highlight_last and r_idx == len(rows) - 1:
                new_r.append(Paragraph(str(cell), align_map_b[al]))
            else:
                new_r.append(Paragraph(str(cell), align_map_d[al]))
        wrapped.append(new_r)

    t = Table(wrapped, colWidths=col_widths, repeatRows=1)
    cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
        ("GRID", (0, 0), (-1, -1), 0.35, GRID),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), pad_v),
        ("BOTTOMPADDING", (0, 0), (-1, -1), pad_v),
        ("LEFTPADDING", (0, 0), (-1, -1), 4.5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4.5),
    ]
    if highlight_last:
        cmds.append(("BACKGROUND", (0, -1), (-1, -1), PURPLE_BG))
    t.setStyle(TableStyle(cmds))
    return t


def footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(GRID)
    canvas.setLineWidth(0.5)
    canvas.line(1.4 * cm, 1.05 * cm, A4[0] - 1.4 * cm, 1.05 * cm)
    canvas.setFont("DejaVu", 6.8)
    canvas.setFillColor(SLATE)
    canvas.drawString(1.4 * cm, 0.72 * cm, "Zippto Night Owl Analysis · Data Analyst (Gen AI) Build · 27 Dec 2026")
    canvas.drawRightString(A4[0] - 1.4 * cm, 0.72 * cm, f"Page {doc.page} of 4")
    canvas.restoreState()


def build_pdf() -> None:
    S = build_styles()
    doc = SimpleDocTemplate(
        str(OUT_PDF),
        pagesize=A4,
        leftMargin=1.4 * cm,
        rightMargin=1.4 * cm,
        topMargin=1.15 * cm,
        bottomMargin=1.35 * cm,
        title="Zippto Night Owl: Unit Economics, Experiment Readout & CFO Memo",
        author="Sumit Kumar",
    )
    W = A4[0] - 2.8 * cm  # ~18.2 cm
    story = []

    # =========================================================================
    # PAGE 1: STRICTLY 1-PAGE CFO DECISION MEMO (M6)
    # =========================================================================
    story.append(Paragraph("ZIPPTO EXECUTIVE DECISION MEMO · M6", S["kicker"]))
    story.append(Paragraph("Night Owl (00:00–04:00 IST): End Free Delivery, Keep Profitable Core", S["memo_title"]))
    story.append(Paragraph(
        "<b>To:</b> Chief Financial Officer, Zippto &nbsp;|&nbsp; <b>From:</b> Data Analytics (Sumit Kumar) &nbsp;|&nbsp; "
        "<b>Date:</b> 27 Dec 2026 &nbsp;|&nbsp; <b>Scope:</b> 316,981 delivered orders (16 wks; launch 28 Sep 2026)",
        S["meta"],
    ))

    dec_tbl = Table(
        [[Paragraph(
            "<b>DECISION:</b> Do <u>not</u> shut down Night Owl globally, and do <u>not</u> keep subsidizing it with free delivery. "
            "Immediately <b>(1) end the ₹0 free-delivery promo</b> (restore the ₹25 night fee for all users), "
            "<b>(2) keep Bengaluru &amp; Mumbai live (8 stores)</b>, and <b>(3) pause or consolidate Gurugram &amp; Hyderabad (8 stores)</b> "
            "until catchments hit ≥37 orders/store-night.<br/>"
            "<font color='#0D9488'><b>Bottom line:</b></font> Swings Night Owl from <b>−₹6.32L / 8 wks (−₹41.05L/yr)</b> "
            "to <b>+₹0.69L / 8 wks (+₹4.51L/yr)</b> — a <b>+₹45.6L/yr EBITDA swing</b> with zero growth assumptions.",
            S["callout"],
        )]],
        colWidths=[W],
    )
    dec_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PURPLE_BG),
        ("LINEBEFORE", (0, 0), (0, -1), 3.2, PURPLE),
        ("TOPPADDING", (0, 0), (-1, -1), 6.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(dec_tbl)
    story.append(Spacer(1, 6))

    kpi_data = [[
        Paragraph("<font size=6.2 color='#64748B'><b>BLENDED NIGHT CM/ORD</b></font><br/><font size=12 color='#E11D48'><b>−₹21.52</b></font><br/><font size=6.2 color='#475569'>vs +₹97.17 Day</font>", S["kpi"]),
        Paragraph("<font size=6.2 color='#64748B'><b>CONTROL (₹25) VAR. CM</b></font><br/><font size=12 color='#0D9488'><b>+₹61.99</b></font><br/><font size=6.2 color='#475569'>BE ≈ 37.1 ord/store-night</font>", S["kpi"]),
        Paragraph("<font size=6.2 color='#64748B'><b>Q12 EXP. LIFT (8-WK)</b></font><br/><font size=12 color='#6D28D9'><b>+14.85%</b></font><br/><font size=6.2 color='#475569'>Wk 16: −0.03% (p=0.99)</font>", S["kpi"]),
        Paragraph("<font size=6.2 color='#64748B'><b>NIGHT REPEAT RATE</b></font><br/><font size=12 color='#0F172A'><b>85.72%</b></font><br/><font size=6.2 color='#475569'>7,687 / 8,968 buyers</font>", S["kpi"]),
    ]]
    kpi_tbl = Table(kpi_data, colWidths=[W / 4.0] * 4)
    kpi_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
        ("BOX", (0, 0), (-1, -1), 0.45, BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.45, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(kpi_tbl)
    story.append(Spacer(1, 3))

    story.append(Paragraph("Three Pieces of Evidence", S["h2"]))
    story.append(Paragraph("1. Losses come from store-night density in 2 cities — not broken unit economics", S["h3"]))
    story.append(Paragraph(
        "• Across 29,343 night orders (896 store-nights, 0 empty), variable CM before fixed store cost is <b>+₹48.71/ord blended (+₹61.99 at ₹25 fee)</b>. "
        "AOV (₹471–₹478) and net revenue (₹113–₹115) are nearly identical across all 4 cities.",
        S["bullet"],
    ))
    story.append(Paragraph(
        "• Fixed cost (₹2,300/store-night) drives the split: <b>Bengaluru (45.0 ord/store-night, −₹1.77/ord)</b> and <b>Mumbai (40.1, −₹9.41/ord)</b> "
        "clear/hug the ~37-order break-even at ₹25 fee (BLR turns <b>+₹7.90/ord</b> scaled). <b>Gurugram (23.4, −₹50.65)</b> and "
        "<b>Hyderabad (22.6, −₹52.14)</b> drive <b>84% of losses (−₹5.29L / 8 wks)</b>.",
        S["bullet"],
    ))

    story.append(Paragraph("2. Free delivery burns ₹24.60/order and its lift evaporates to zero by Week 16", S["h3"]))
    story.append(Paragraph(
        "• Randomization passes SRM (p=0.34) and 5/6 baseline covariates. Overall lift is +14.85% (p=1.66e-10), yet "
        "<b>conversion does not move</b> (21.53% vs 21.18%, p=0.38) and <b>AOV is flat</b> (₹475.54 vs ₹474.54, p=0.71).",
        S["bullet"],
    ))
    story.append(Paragraph(
        "• <b>Novelty decay:</b> Lift falls linearly at <b>−4.26 pp/week</b> (R²=0.81, p=0.002) — from <b>+36.6% (Wk 9)</b> to <b>+7.5% (Wk 15, p=0.062)</b> "
        "and <b>−0.03% (Wk 16, p=0.994)</b>. Free delivery cuts night CM by <b>−₹24.60/ord</b> and total (Day+Night) CM by <b>−₹14.16/user</b> (p=8.4e-6).",
        S["bullet"],
    ))

    story.append(Paragraph("3. Growth's habit hypothesis is not backed by incremental retention or day spillover", S["h3"]))
    story.append(Paragraph(
        "• Headline repeat rate is strong (85.72%), yet <b>free delivery creates no habit lift</b>: among Week 9–10 night triers, "
        "<b>78.90%</b> (free delivery) vs <b>78.57%</b> (control) stayed active in Weeks 13–16. Day spillover is null (3.45 vs 3.42 ord/user, p=0.28).",
        S["bullet"],
    ))
    story.append(Paragraph(
        "• Night refund rate is <b>1.5× Day</b> (2.72% vs 1.81%). Night's 80.31% on-time rate looks better than Day's 66.58% only because of a looser SLA "
        "(<b>15 min vs 10 min</b>); actual delivery is <b>3.39 min slower</b> (12.51 vs 9.12 min).",
        S["bullet"],
    ))

    story.append(Paragraph("Strategic Scenarios (Scaled from Control ₹25 Economics)", S["h2"]))
    scen_rows = [
        ["Option", "Footprint & Pricing", "8-Week CM", "Annualized CM", "Recommendation"],
        ["1. Status Quo", "16 stores, 50% free delivery", "−₹6,31,513", "−₹41.05L / yr", "Reject — burning cash"],
        ["2. End Free Delivery", "16 stores, ₹25 fee for all", "−₹3,68,266", "−₹23.94L / yr", "Insufficient (GGN/HYD bleed −₹4.37L)"],
        ["3. Selective Core", "BLR + MUM (8 stores), ₹25 fee", "+₹69,344", "+₹4.51L / yr", "Recommend (+₹45.6L/yr swing)"],
    ]
    story.append(make_table(scen_rows, [3.1 * cm, 4.4 * cm, 2.4 * cm, 2.6 * cm, 5.7 * cm],
                            ["LEFT", "LEFT", "RIGHT", "RIGHT", "LEFT"], S, highlight_last=True, pad_v=3.0))
    story.append(Spacer(1, 5))
    story.append(Image(str(FIG / "fig5_cfo_scenarios.png"), width=13.5 * cm, height=5.4 * cm))
    story.append(Spacer(1, 2))

    story.append(Paragraph("Key Risks & Immediate 30-Day Mitigations", S["h2"]))
    story.append(Paragraph(
        "• <b>Competitive loss in Gurugram &amp; Hyderabad:</b> Before exiting, optionally pilot a 4-week <i>hub consolidation</i> (4→2 night stores/city, "
        "₹25 fee, ₹350 min-basket) to test if density clears ~38 orders/store-night while halving fixed cost.",
        S["bullet"],
    ))
    story.append(Paragraph(
        "• <b>Post-fee churn in Bengaluru &amp; Mumbai:</b> Low risk because Week 16 lift already reached −0.03%. Keep a 10% holdout for 2 weeks; "
        "trim 1 lower-density Mumbai store (SMUM00, 38.7/night) if needed to lock in positive city margin.",
        S["bullet"],
    ))
    story.append(Paragraph(
        "• <b>Unobserved costs:</b> Night cancellations (1,253 orders, 4.1% vs 2.5% day) and refund-margin drag (−₹2.84/ord, pushing Night CM to −₹24.36) "
        "are excluded from headline CM. Track refund-adjusted CM and actual delivery minutes (vs SLA %) weekly.",
        S["bullet"],
    ))

    # =========================================================================
    # PAGE 2: M1 DATA QUALITY & M3 THE 12 QUESTIONS
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("M1 · DATA QUALITY AUDIT  &amp;  M3 · THE 12 BUSINESS QUESTIONS", S["kicker"]))
    story.append(Paragraph("M1 · Cleaning Waterfall &amp; Silent Analytical Traps", S["h2"]))
    story.append(Paragraph(
        "All cleaning runs deterministically in <b>sql/01_cleaning_and_views.sql</b> (DuckDB). After UTC→IST conversion and city canonicalization, "
        "every duplicate order_id group is 100.0% identical across all 13 columns. Order-invariance verified: removing test orders first (917) then duplicates (3,685) "
        "yields the exact same 335,647 clean rows and <b>316,981 delivered orders</b>. All 163 raw rows with discount &gt; GMV were synthetic test orders (0 in clean data).",
        S["body"],
    ))
    wf_rows = [
        ["Step", "Cleaning Action", "Rows Affected", "Remaining", "Key Detail"],
        ["0", "Raw orders.csv", "—", "340,249", "321,328 DELIVERED · 10,128 REFUNDED · 8,793 CANCELLED"],
        ["1", "Convert UTC → IST (+05:30)", "102,224 (30.04%)", "340,249", "All legacy_pos rows ending in 'Z'"],
        ["2", "Canonicalize city spellings", "102,359 (30.08%)", "340,249", "13 raw strings → 4 cities (whitespace, case, aliases mapped)"],
        ["3", "Deduplicate on order_id", "−3,702", "336,547", "Only 1,133 exact string copies; 2,569 span app/legacy_pos"],
        ["4", "Remove is_test = TRUE", "−900", "335,647", "870 unique DELIVERED + 30 CANCELLED removed"],
        ["5", "Separate refund/cancelled rows", "−10,005 / −8,661", "316,981", "Q1 clean delivered orders (173,726 since launch)"],
    ]
    story.append(make_table(wf_rows, [1.15 * cm, 4.25 * cm, 2.7 * cm, 2.0 * cm, 8.1 * cm],
                            ["CENTER", "LEFT", "RIGHT", "RIGHT", "LEFT"], S, pad_v=3.2))
    story.append(Spacer(1, 5))

    trap_rows = [
        ["Silent Data Trap Caught", "What Happens If Missed", "Exact Fix Implemented"],
        [
            "UTC vs. IST timestamps (102,224 legacy_pos rows)",
            "8,769 true night orders missed &amp; 3,302 day orders falsely tagged night (12,071 post-launch delivered orders misclassified; 171 cross launch date).",
            "Convert trailing-'Z' timestamps +330 min to IST before hour/date bucketing and deduplication.",
        ],
        [
            "Refund +6h timestamp lag (10,005 clean '-R' rows)",
            "ALL 1,357 night refunds land in Day (06:00–09:59) &amp; 2,946 day refunds land in Night (00:00–03:59), overstating night refund count 2.17×.",
            "Join every '-R' row strictly by base_order_id = REPLACE(order_id, '-R', '') to its parent DELIVERED order.",
        ],
        [
            "Cross-system duplicates (3,702 duplicate order_ids)",
            "Naive df.drop_duplicates() removes only 1,133 exact rows, leaving 2,569 double-counted orders in GMV and order counts.",
            "Normalize city &amp; IST first, then ROW_NUMBER() PARTITION BY order_id preferring source_system='app'.",
        ],
    ]
    story.append(make_table(trap_rows, [4.2 * cm, 7.6 * cm, 6.4 * cm], ["LEFT", "LEFT", "LEFT"], S, pad_v=3.5))
    story.append(Spacer(1, 4))

    story.append(Paragraph("City Spelling Variants Standardized (102,359 Raw Rows Fixed)", S["h3"]))
    cs_rows = [
        ["Canonical City", "Raw Variants (Count)", "Canonical City", "Raw Variants (Count)"],
        ["Bengaluru", "Bengaluru (80,300) · 'bengaluru ' (11,624) · Bangalore (11,578) · BLR (11,501)",
         "Gurugram", "Gurugram (42,640) · Gurgaon (9,228) · gurugram (9,088)"],
        ["Mumbai", "Mumbai (72,839) · Bombay (15,687) · mumbai (15,577)",
         "Hyderabad", "Hyderabad (42,111) · 'hyderabad ' (9,041) · Hyd (9,035)"],
    ]
    story.append(make_table(cs_rows, [2.1 * cm, 7.5 * cm, 2.1 * cm, 6.5 * cm],
                            ["LEFT", "LEFT", "LEFT", "LEFT"], S, pad_v=2.8))

    story.append(Spacer(1, 7))
    story.append(Paragraph("M3 · The 12 Business Questions (DuckDB SQL Answer Table)", S["h2"]))
    q_rows = [
        ["#", "Business Question", "Verified Answer", "SQL Ref"],
        ["Q1", "Delivered orders after cleaning (all 16 weeks)", "<b>316,981</b>", "Q1"],
        ["Q2", "Net GMV (GMV − refunds) by city since launch, ranked", "#1 Bengaluru ₹3,21,23,771.74 · #2 Mumbai ₹2,91,64,027.49<br/>#3 Gurugram ₹1,70,17,372.66 · #4 Hyderabad ₹1,68,15,852.52", "Q2"],
        ["Q3", "Share of orders since launch that are night (%)", "<b>16.89%</b> (29,343 / 173,726)", "Q3"],
        ["Q4", "Average order value (gross GMV) night &amp; day", "<b>Night ₹475.08</b> (net ₹462.16) · <b>Day ₹575.30</b> (net ₹564.89)", "Q4"],
        ["Q5", "On-time % for night and day orders since launch", "<b>Night 80.31%</b> (12.51 / 15m SLA) · <b>Day 66.58%</b> (9.12 / 10m SLA)", "Q5"],
        ["Q6", "Contribution margin / order night &amp; day", "<b>Night −₹21.52</b> (−₹6.32L total) · <b>Day +₹97.17</b> (+₹140.30L total)", "Q6"],
        ["Q7", "City with most negative CM per night order", "<b>Hyderabad (−₹52.14)</b> [GGN −₹50.65 · MUM −₹9.41 · BLR −₹1.77]", "Q7"],
        ["Q8", "Night repeat rate (≥2 night orders since launch)", "<b>85.72%</b> (7,687 / 8,968 night buyers)", "Q8"],
        ["Q9", "Refund rate (refunded GMV as % of GMV)", "<b>Night 2.72%</b> (4.62% orders) · <b>Day 1.81%</b> (2.99% orders)", "Q9"],
        ["Q10", "Duplicate order rows removed", "<b>3,702</b> (340,249 → 336,547 unique order_ids)", "Q10"],
        ["Q11", "Raw rows with timestamps stamped in UTC", "<b>102,224</b> (30.04% of raw rows, all legacy_pos)", "Q11"],
        ["Q12", "Experiment night orders / user &amp; % lift", "Free del. <b>0.746706</b> vs Ctrl <b>0.650129</b> (<b>+14.85%</b>, p=1.66e-10)", "Q12"],
    ]
    story.append(make_table(q_rows, [0.9 * cm, 6.2 * cm, 9.7 * cm, 1.4 * cm],
                            ["CENTER", "LEFT", "LEFT", "CENTER"], S, pad_v=3.2))
    story.append(Spacer(1, 3))
    story.append(Paragraph(
        "All 12 standalone executable DuckDB SQL queries are published verbatim in sql/02_12_questions.sql and run end-to-end by scripts/build_pipeline.py.",
        S["caption"],
    ))

    # =========================================================================
    # PAGE 3: M2 UNIT ECONOMICS (ALL 3 CHARTS FIT CLEANLY ON 1 PAGE!)
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("M2 · UNIT ECONOMICS", S["kicker"]))
    story.append(Paragraph("Contribution Margin Waterfall, Hour Bands &amp; City Density", S["h2"]))
    story.append(Paragraph(
        "Formula per <b>cost_sheet.json</b>: Net Revenue = 22% × (GMV − Discount) + Delivery Fee; CM = Net Revenue − Rider − Packaging (₹7) − "
        "Night Store Cost (₹2,300/store-night across all 896 store-nights = ₹20,60,800). Zero store-nights had 0 orders (min=10, median=31, max=66). "
        "Deducting 22% gross margin lost on refunded GMV moves Night CM from −₹21.52 to −₹24.36/order (Day: +₹97.17 to +₹94.88).",
        S["body"],
    ))
    story.append(Image(str(FIG / "fig1_cm_waterfall.png"), width=16.8 * cm, height=6.4 * cm))
    story.append(Spacer(1, 3))
    hb_rows = [
        ["Hour Band (IST)", "Part", "Orders", "AOV", "Net Rev", "Rider", "Pkg", "Store", "CM/Ord", "On-Time", "Ref %"],
        ["00–02 (Midnight)", "Night", "21,077", "₹474.73", "₹113.58", "₹58.00", "₹7.00", "₹70.07", "−₹21.49", "80.6%", "2.66%"],
        ["02–04 (Late Night)", "Night", "8,266", "₹475.95", "₹114.04", "₹58.00", "₹7.00", "₹70.64", "−₹21.60", "79.6%", "2.87%"],
        ["06–12 (Morning)", "Day", "30,545", "₹573.51", "₹138.61", "₹34.00", "₹7.00", "₹0.00", "+₹97.61", "66.5%", "1.88%"],
        ["12–17 (Afternoon)", "Day", "39,435", "₹579.37", "₹139.88", "₹34.00", "₹7.00", "₹0.00", "+₹98.88", "67.1%", "1.80%"],
        ["17–22 (Evening)", "Day", "59,747", "₹573.48", "₹138.58", "₹34.00", "₹7.00", "₹0.00", "+₹97.58", "66.1%", "1.77%"],
        ["22–24 (Pre-Mid.)", "Day", "14,656", "₹575.48", "₹139.02", "₹42.00", "₹7.00", "₹0.00", "+₹90.02", "67.3%", "1.85%"],
    ]
    story.append(make_table(hb_rows, [2.85 * cm, 1.05 * cm, 1.45 * cm, 1.55 * cm, 1.55 * cm, 1.4 * cm, 1.15 * cm, 1.45 * cm, 1.65 * cm, 1.7 * cm, 1.4 * cm],
                            ["LEFT", "CENTER", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT"], S, pad_v=2.6))
    story.append(Spacer(1, 5))
    story.append(Image(str(FIG / "fig2_city_density_cm.png"), width=16.8 * cm, height=6.1 * cm))
    story.append(Spacer(1, 4))
    story.append(Image(str(FIG / "fig4_hourly_profile.png"), width=16.8 * cm, height=5.8 * cm))

    # =========================================================================
    # PAGE 4: M4 EXPERIMENT READOUT & M7 AI JUDGMENT
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("M4 · EXPERIMENT READOUT  &amp;  M7 · AI JUDGMENT", S["kicker"]))
    story.append(Paragraph("M4 · Free-Delivery A/B Test &amp; Weekly Novelty Decay", S["h2"]))
    story.append(Paragraph(
        "<b>Randomization integrity:</b> SRM passes cleanly overall (21,098 free_delivery vs 20,902 control; χ²=0.91, <b>p=0.339</b>) and across all 4 cities "
        "(city balance χ²=2.41, p=0.493). Delivery-fee compliance is 100.0%. Five of six pre-launch covariates balance cleanly (orders p=0.83, GMV p=0.53, "
        "discount p=0.61, refunds p=0.14, promos p=0.59); signup tenure differs trivially by −2.95 days (−1.15%, p=0.009).",
        S["body"],
    ))
    story.append(Image(str(FIG / "fig3_novelty_effect.png"), width=17.4 * cm, height=6.6 * cm))
    story.append(Spacer(1, 3))

    ab_rows = [
        ["Metric", "Free Delivery", "Control", "Diff", "95% CI", "Lift %", "p-value"],
        ["Night conversion (≥1 ord, ITT)", "21.53%", "21.18%", "+0.35 pp", "[−0.43, +1.14] pp", "+1.67%", "0.377"],
        ["Night orders / user (Q12, ITT)", "0.7467", "0.6501", "+0.0966", "[+0.0670, +0.1262]", "+14.85%", "1.66e-10"],
        ["Night GMV / user (ITT)", "₹355.09", "₹308.51", "+₹46.57", "[+₹32.03, +₹61.11]", "+15.10%", "3.47e-10"],
        ["Day orders / user (spillover)", "3.4539", "3.4213", "+0.0326", "[−0.0260, +0.0912]", "+0.95%", "0.275"],
        ["Total CM / user (Day+Night)", "₹311.97", "₹326.13", "−₹14.16", "[−₹20.39, −₹7.93]", "−4.34%", "8.43e-6"],
        ["Night repeat rate (cond. ≥1)", "88.11%", "83.26%", "+4.85 pp", "[+3.41, +6.30] pp", "+5.83%", "5.15e-11"],
        ["Night AOV (order-level)", "₹475.54", "₹474.54", "+₹0.99", "[−₹4.19, +₹6.18]", "+0.21%", "0.707"],
        ["Night CM / order (order-level)", "−₹32.91", "−₹8.31", "−₹24.60", "[−₹25.89, −₹23.31]", "—", "9.31e-299"],
        ["Night on-time % (order-level)", "80.36%", "80.26%", "+0.10 pp", "[−0.81, +1.02] pp", "+0.13%", "0.822"],
    ]
    story.append(make_table(ab_rows, [4.6 * cm, 2.0 * cm, 1.9 * cm, 1.9 * cm, 3.4 * cm, 1.7 * cm, 2.7 * cm],
                            ["LEFT", "RIGHT", "RIGHT", "RIGHT", "CENTER", "RIGHT", "RIGHT"], S, pad_v=2.7))
    story.append(Spacer(1, 2))
    story.append(Paragraph(
        "Week 9–10 night triers still active in Weeks 13–16: 78.90% (free delivery) vs 78.57% (control). Mann-Whitney U on night orders/user: p = 0.016. "
        "Novelty trend: −4.26 pp/week (R² = 0.814, p = 0.0022); Control flat (+0.00047/wk, p = 0.23).",
        S["caption"],
    ))

    story.append(Spacer(1, 5))
    story.append(Paragraph("M7 · AI Judgment: Where AI Helped, How I Verified It, and Where It Was Wrong", S["h2"]))
    m7_rows = [
        ["Dimension", "Concrete Detail from This Analysis"],
        [
            "Where AI helped",
            "Accelerated end-to-end profiling across 340K rows — rapidly uncovering all 5 quality defects (especially the exact +6h refund timestamp lag "
            "and cross-system duplicate gap) and generating DuckDB SQL, statistical tests (Welch t-test, z-test, Mann-Whitney, trend regression), "
            "charts, PDF report, and Streamlit dashboard from a single source of truth.",
        ],
        [
            "How I verified it",
            "(1) Order-invariant waterfall reconciliation (dedup→test vs test→dedup both hit 316,981 delivered orders); "
            "(2) Cross-engine checks between Pandas and DuckDB SQL, 100% delivery-fee compliance, and 896/896 store-night coverage; "
            "(3) Domain sanity checks confirming all 163 discount&gt;GMV rows were test orders, Night SLA=15m vs Day=10m, and visual PDF inspection "
            "(which caught ReportLab ₹ glyph boxes and unwrapped table cells on Draft 1!).",
        ],
        [
            "Real errors caught\n(where it was wrong)",
            "1) Initial ad-hoc Python script (profile_deep.py) called drop_duplicates(subset=['order_id'], keep='first') on raw CSV order, keeping "
            "some legacy_pos UTC rows and reporting 8,835 missed night / 3,329 false day orders (12,164 total). Cross-checking against canonical "
            "DuckDB SQL (preferring source_system='app') caught the 93-row discrepancy — true impact is 8,769 / 3,302 (12,071 total). "
            "2) An early SQL draft used SUM(DISTINCT store_night_cost)*56 after a LEFT JOIN; refactoring to a pre-aggregated CTE fixed that fan-out risk. "
            "3) An uncritical AI summary of the +14.85% headline lift would have recommended keeping free delivery — weekly cohort testing disproved it.",
        ],
    ]
    story.append(make_table(m7_rows, [3.3 * cm, 14.9 * cm], ["LEFT", "LEFT"], S, pad_v=4.0))

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(f"[OK] Built polished 4-page PDF report: {OUT_PDF} ({OUT_PDF.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    build_pdf()
