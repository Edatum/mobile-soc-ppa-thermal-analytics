import os
import json
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
base_dir = BASE_DIR
out_pptx = os.path.join(base_dir, "Qualcomm_SoC_Mobile_PPA_Thermal_Analytics_Eduardo_Santos.pptx")

with open(os.path.join(base_dir, "analysis_summary.json")) as f:
    S = json.load(f)

g = S["snap_gains"]
fs = S["foundry_summary"]
pt = S["permutation_tests"]
ns = S["node_summary"]
sc = S["node_scaling"]
hl = S["sustained_gpu_highlights"]
ridge = S["model_results"]["Ridge (alpha=1.0)"]
ols = S["model_results"]["OLS Linear"]
rf = S["model_results"]["Random Forest"]
clock = S["clock_only_baseline"]
temp = S["temporal_eval"]
coef = S["ridge_std_coefs"]
stab = S["ridge_loocv_coef_stability"]
eff = S["top_efficiency_per_w"]
excl_gpu = S["sustained_gpu_excluded"]
excl_tdp = S["tdp_efficiency_excluded"]


def load_presentation():
    # Optional template lookup. If no local template is present, build a blank widescreen deck.
    candidates = []
    env_path = os.environ.get("EDOANALYTICS_DECK_TEMPLATE", "").strip()
    if env_path:
        candidates.append(env_path)
    candidates.append(os.path.join(base_dir, "templates", "bi-light-gray.pptx"))
    for path in candidates:
        if os.path.isfile(path):
            prs = Presentation(path)
            while len(prs.slides) > 0:
                rId = prs.slides._sldIdLst[0].rId
                prs.part.drop_rel(rId)
                del prs.slides._sldIdLst[0]
            print("TEMPLATE_LOADED:", path)
            return prs
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    print("TEMPLATE_FALLBACK: blank 13.333 x 7.5 in deck; set EDOANALYTICS_DECK_TEMPLATE or add templates/bi-light-gray.pptx to reuse a branded template.")
    return prs


prs = load_presentation()
blank_layout = prs.slide_layouts[6] if len(prs.slide_layouts) > 6 else prs.slide_layouts[-1]

# Strict BI Contraste Gris blue-only palette (zero red, zero amber, zero green)
BG_GRAY = RGBColor(0xE9, 0xED, 0xF0)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
SOFT_BLUE = RGBColor(0xE6, 0xF2, 0xFB)
INSET_BG = RGBColor(0xF4, 0xF7, 0xFA)
BORDER = RGBColor(0xD1, 0xDC, 0xE3)
NAVY = RGBColor(0x0F, 0x29, 0x44)
BLUE = RGBColor(0x00, 0x78, 0xD4)
MID_BLUE = RGBColor(0x00, 0x5A, 0x9E)
CYAN = RGBColor(0x3B, 0xBB, 0xD0)
SLATE = RGBColor(0x4B, 0x60, 0x70)
DARK_TXT = RGBColor(0x1E, 0x29, 0x3B)

FONT_SANS = "IBM Plex Sans"
FONT_MONO = "IBM Plex Mono"

def new_slide():
    slide = prs.slides.add_slide(blank_layout)
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = BG_GRAY
    return slide

def add_rect(slide, x, y, w, h, fill_rgb=WHITE, border_rgb=BORDER, border_pt=0.75, rounded=False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    sh = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill_rgb
    if border_rgb is not None:
        sh.line.color.rgb = border_rgb
        sh.line.width = Pt(border_pt)
    else:
        sh.line.fill.background()
    if rounded:
        try:
            sh.adjustments[0] = 0.04
        except Exception:
            pass
    return sh

def add_textbox(slide, x, y, w, h, text, size=11, bold=False, color=DARK_TXT, font=FONT_SANS, align=PP_ALIGN.LEFT, line_spacing=1.18):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line_spacing
    run = p.add_run()
    run.text = text
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return tb

def add_bullets(slide, x, y, w, h, items, size=10.2, color=DARK_TXT, space_after=6):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    for idx, item in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = 1.15
        if isinstance(item, tuple):
            lead, body = item
            r0 = p.add_run()
            r0.text = "▪  " + lead + " "
            r0.font.name = FONT_SANS
            r0.font.size = Pt(size)
            r0.font.bold = True
            r0.font.color.rgb = NAVY
            r1 = p.add_run()
            r1.text = body
            r1.font.name = FONT_SANS
            r1.font.size = Pt(size)
            r1.font.bold = False
            r1.font.color.rgb = color
        else:
            r0 = p.add_run()
            r0.text = "▪  " + item
            r0.font.name = FONT_SANS
            r0.font.size = Pt(size)
            r0.font.color.rgb = color
    return tb

def add_header(slide, kicker, title, slide_num, total_slides=9):
    # Top thin blue bar
    add_rect(slide, 0, 0, 13.333, 0.08, fill_rgb=BLUE, border_rgb=None)
    add_textbox(slide, 0.55, 0.22, 9.5, 0.26, kicker.upper(), size=8.5, bold=True, color=MID_BLUE, font=FONT_MONO)
    add_textbox(slide, 0.55, 0.48, 11.8, 0.52, title, size=18, bold=True, color=NAVY, font=FONT_SANS)
    # Footer line & text
    add_rect(slide, 0.55, 7.06, 12.23, 0.012, fill_rgb=BORDER, border_rgb=None)
    add_textbox(slide, 0.55, 7.12, 9.4, 0.25, "EdoAnalytics  |  Eduardo Santos Flores  |  Mobile SoC PPA & Thermal Efficiency Analytics", size=7.8, color=SLATE, font=FONT_MONO)
    add_textbox(slide, 11.5, 7.12, 1.28, 0.25, f"{slide_num:02d} / {total_slides:02d}", size=8.2, bold=True, color=MID_BLUE, font=FONT_MONO, align=PP_ALIGN.RIGHT)

# SLIDE 1: COVER
s1 = new_slide()
add_rect(s1, 0, 0, 13.333, 0.14, fill_rgb=NAVY, border_rgb=None)
add_rect(s1, 0, 0.14, 13.333, 0.05, fill_rgb=BLUE, border_rgb=None)
# Main elevated white cover card
add_rect(s1, 0.65, 0.72, 12.03, 5.95, fill_rgb=WHITE, border_rgb=BORDER, border_pt=1.0, rounded=True)
add_rect(s1, 0.65, 0.72, 0.14, 5.95, fill_rgb=BLUE, border_rgb=None)

add_textbox(s1, 1.15, 1.12, 9.5, 0.32, "EDOANALYTICS PORTFOLIO  |  QUALCOMM SOC INTERNSHIP CASE STUDY", size=9.5, bold=True, color=MID_BLUE, font=FONT_MONO)
add_textbox(s1, 1.15, 1.56, 10.9, 1.45, "Mobile SoC PPA and Thermal\nEfficiency Analytics", size=34, bold=True, color=NAVY, font=FONT_SANS, line_spacing=1.08)
add_textbox(s1, 1.15, 3.16, 10.4, 0.85, "Comparing 26 commercially shipped flagship and upper-midrange mobile processors across Qualcomm Snapdragon, Apple, MediaTek, Samsung, and Google from 2021 to 2025.", size=14, color=SLATE, font=FONT_SANS, line_spacing=1.25)

# 4 compact preview pills inside cover card
pills = [
    ("26 VERIFIED SOCS", "5 vendors, 2 foundries"),
    ("5NM TO 3NM", "Node and foundry association"),
    ("SUSTAINED GPU", "A19 Pro 1,890.1; SD Android lead"),
    (f"{ridge['loocv_r2']:.4f} LOOCV R2", "Pre-silicon Ridge model"),
]
for i, (p_top, p_bot) in enumerate(pills):
    px = 1.15 + i * 2.78
    add_rect(s1, px, 4.35, 2.58, 0.92, fill_rgb=SOFT_BLUE, border_rgb=BORDER, border_pt=0.75, rounded=True)
    add_textbox(s1, px + 0.14, 4.46, 2.3, 0.32, p_top, size=10, bold=True, color=MID_BLUE, font=FONT_MONO)
    add_textbox(s1, px + 0.14, 4.80, 2.3, 0.36, p_bot, size=9.5, color=NAVY, font=FONT_SANS)

add_rect(s1, 1.15, 5.62, 10.9, 0.015, fill_rgb=BORDER, border_rgb=None)
add_textbox(s1, 1.15, 5.78, 7.5, 0.55, "Eduardo Santos Flores\nEdoAnalytics  |  Semiconductor Analytics Portfolio", size=11, bold=True, color=NAVY, font=FONT_SANS)
add_textbox(s1, 8.85, 5.78, 3.2, 0.55, "Python  |  Scikit-Learn  |  BI Deck\nDecember 2026", size=9.5, color=SLATE, font=FONT_MONO, align=PP_ALIGN.RIGHT)

# SLIDE 2: EXECUTIVE SUMMARY & KPI CARDS
s2 = new_slide()
add_header(s2, "01  Executive Summary", "Snapdragon leads Android sustained GPU and points per published TDP proxy", 2)

kpis = [
    ("26 SoCs", "Verified 2021-2025 Dataset", "9 Qualcomm, 5 Apple, 5 MediaTek, 4 Google, and 3 Samsung chips with zero invented figures."),
    (f"+{g['gb6_multi_total_pct']}%", "Snapdragon 4-Year CPU Leap", "Geekbench 6 multi-core rose from 4,188 on 8 Gen 1 to 11,047 on 8 Elite Gen 5."),
    (f"{eff[0]['gb6_multi_per_w']:,.1f} pts/W", "#1 per Published TDP Proxy", "8 Elite Gen 5 leads 20 TDP-verified chips. Six recent chips have no published TDP."),
    (f"{ridge['loocv_r2']:.4f} R2", "Pre-Silicon Ridge Model", f"LOOCV MAE is {ridge['loocv_mae']:.1f}. The 2025 holdout R2 is {temp['test_r2']:.4f}."),
]
for i, (num, lab, desc) in enumerate(kpis):
    kx = 0.55 + i * 3.11
    add_rect(s2, kx, 1.22, 2.90, 2.25, fill_rgb=WHITE, border_rgb=BORDER, rounded=True)
    add_rect(s2, kx, 1.22, 2.90, 0.08, fill_rgb=BLUE if i % 2 == 0 else NAVY, border_rgb=None)
    add_textbox(s2, kx + 0.18, 1.44, 2.54, 0.52, num, size=22, bold=True, color=BLUE if i % 2 == 0 else NAVY, font=FONT_MONO)
    add_textbox(s2, kx + 0.18, 2.02, 2.54, 0.34, lab, size=10.5, bold=True, color=NAVY)
    add_textbox(s2, kx + 0.18, 2.38, 2.54, 0.96, desc, size=9.2, color=SLATE, line_spacing=1.18)

# Bottom two synthesis cards
add_rect(s2, 0.55, 3.72, 6.02, 3.12, fill_rgb=WHITE, border_rgb=BORDER, rounded=True)
add_rect(s2, 0.55, 3.72, 0.08, 3.12, fill_rgb=BLUE, border_rgb=None)
add_textbox(s2, 0.80, 3.90, 5.55, 0.34, "What Qualcomm wins today", size=12.5, bold=True, color=NAVY)
add_bullets(s2, 0.80, 4.30, 5.55, 2.40, [
    ("Top multi-core points per published TDP proxy.", f"Snapdragon 8 Elite Gen 5 reaches {eff[0]['gb6_multi_per_w']:,.1f} pts/W and 8 Elite reaches {eff[1]['gb6_multi_per_w']:,.1f} pts/W at 8 W published TDP."),
    ("Android sustained GPU lead.", f"8 Elite Gen 5 scores {hl['android_leader_score']:,.1f} sustained Steel Nomad Light points, ahead of Dimensity 9500 at {hl['android_runner_up_score']:,.1f}. Apple A19 Pro ranks first overall at {hl['overall_leader_score']:,.1f}."),
    ("Broad Pareto frontier coverage.", "Four Qualcomm chips sit on the GPU peak versus thermal stability frontier from 7+ Gen 3 up to 8 Elite Gen 5."),
], size=9.4, space_after=8)

add_rect(s2, 6.76, 3.72, 6.02, 3.12, fill_rgb=WHITE, border_rgb=BORDER, rounded=True)
add_rect(s2, 6.76, 3.72, 0.08, 3.12, fill_rgb=NAVY, border_rgb=None)
add_textbox(s2, 7.01, 3.90, 5.55, 0.34, "Where engineering focus pays off next", size=12.5, bold=True, color=NAVY)
add_bullets(s2, 7.01, 4.30, 5.55, 2.40, [
    ("Peak multi-core power draw.", "Independent Geekerwan tests show Apple A18 Pro draws about 12.0 W in peak Geekbench 6 versus 16.5 W for 8 Elite."),
    ("Single-core efficiency gap.", "Apple A19 Pro hits 3,970 single-core points versus 3,639 on 8 Elite Gen 5, so peak voltage tuning stays important."),
    ("Observed foundry association.", f"TSMC chips average {pt['gb6_multi_diff']:,.1f} more multi-core points than Samsung Foundry chips (mean p = {pt['gb6_multi_p_display']}). Vendor mix is confounded with foundry."),
], size=9.4, space_after=8)

# SLIDE 3: DATASET AUDIT & METHODOLOGY
s3 = new_slide()
add_header(s3, "02  Data Audit & Method", "Every metric is traced to verified public benchmarks with missing values kept explicit", 3)

# Left card: Audit table
add_rect(s3, 0.55, 1.22, 6.65, 5.60, fill_rgb=WHITE, border_rgb=BORDER, rounded=True)
add_textbox(s3, 0.78, 1.40, 6.2, 0.34, "Verified Dataset Coverage (n = 26 Commercial SoCs, 2021 to 2025)", size=12, bold=True, color=NAVY)

tbl_shape = s3.shapes.add_table(7, 4, Inches(0.78), Inches(1.86), Inches(6.18), Inches(3.25))
tbl = tbl_shape.table
col_widths = [2.20, 1.05, 1.15, 1.78]
for ci, cw in enumerate(col_widths):
    tbl.columns[ci].width = Inches(cw)

headers_t = ["Metric / Dimension", "Verified", "Coverage", "Primary Source"]
rows_t = [
    ["Geekbench 6 Single & Multi", "26 / 26", "100.0%", "NanoReview"],
    ["Foundry, Node, Clock, Batt", "26 / 26", "100.0%", "NanoReview Specs"],
    ["3DMark Steel Nomad Light", "24 / 26", "92.3%", "NanoReview"],
    ["SNL Thermal Stability %", "20 / 26", "76.9%", "NanoReview"],
    ["Published TDP proxy (Watts)", "20 / 26", "76.9%", "NanoReview Specs"],
    ["Confirmed Public Die Area", "2 / 26", "7.7%", "Wccftech / Wikipedia / Namu Wiki"],
]
for ci, htxt in enumerate(headers_t):
    cell = tbl.cell(0, ci)
    cell.fill.solid()
    cell.fill.fore_color.rgb = NAVY
    p = cell.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT if ci in (0, 3) else PP_ALIGN.CENTER
    r = p.add_run()
    r.text = htxt
    r.font.name = FONT_SANS
    r.font.size = Pt(9.2)
    r.font.bold = True
    r.font.color.rgb = WHITE

for ri, rdata in enumerate(rows_t, 1):
    bg_c = SOFT_BLUE if ri % 2 == 0 else WHITE
    for ci, val in enumerate(rdata):
        cell = tbl.cell(ri, ci)
        cell.fill.solid()
        cell.fill.fore_color.rgb = bg_c
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT if ci in (0, 3) else PP_ALIGN.CENTER
        r = p.add_run()
        r.text = val
        r.font.name = FONT_MONO if ci in (1, 2) else FONT_SANS
        r.font.size = Pt(8.4 if ci == 3 else 8.8)
        r.font.bold = (ci == 0)
        r.font.color.rgb = NAVY if ci == 0 else DARK_TXT

add_rect(s3, 0.78, 5.32, 6.18, 1.25, fill_rgb=INSET_BG, border_rgb=BORDER, rounded=True)
add_textbox(s3, 0.96, 5.44, 5.82, 0.28, "Audit rule applied", size=10, bold=True, color=MID_BLUE)
add_textbox(s3, 0.96, 5.74, 5.82, 0.74, "Zero duplicate chip slugs and zero invented numbers. Unconfirmed rumors like the 150 mm2 Dimensity 9400 leak were excluded after source verification. All derived ratios use only rows with verified denominators.", size=9.2, color=DARK_TXT)

# Right card: 4-stage method
add_rect(s3, 7.42, 1.22, 5.36, 5.60, fill_rgb=WHITE, border_rgb=BORDER, rounded=True)
add_textbox(s3, 7.65, 1.40, 4.9, 0.34, "Four-Stage Analytical Workflow", size=12, bold=True, color=NAVY)
steps = [
    ("01", "Data Radiograph & Quality Audit", "Check completeness across 5 vendors (Qualcomm 9, Apple 5, MediaTek 5, Google 4, Samsung 3) and separate verified facts from missing fields."),
    ("02", "Generational & Foundry Testing", "Measure 5 Snapdragon generations and run a 1,000-iteration permutation test on TSMC vs Samsung means, with median p-values reported beside them."),
    ("03", "Pareto Frontier Mapping", "Identify non-dominated chips on GPU peak score vs thermal stability %, rank sustained SNL, and rank CPU points per published TDP proxy."),
    ("04", "Pre-Silicon Modeling", "Train OLS, Ridge, and Random Forest on public specs, then check LOOCV, a clock-only baseline, 20-seed 5-fold CV, and a 2025 temporal holdout."),
]
for idx, (num, stitle, sdesc) in enumerate(steps):
    sy = 1.90 + idx * 1.18
    add_rect(s3, 7.65, sy, 0.48, 0.42, fill_rgb=BLUE if idx % 2 == 0 else NAVY, border_rgb=None, rounded=True)
    add_textbox(s3, 7.65, sy + 0.06, 0.48, 0.32, num, size=10.5, bold=True, color=WHITE, font=FONT_MONO, align=PP_ALIGN.CENTER)
    add_textbox(s3, 8.26, sy - 0.02, 4.3, 0.28, stitle, size=10.5, bold=True, color=NAVY)
    add_textbox(s3, 8.26, sy + 0.26, 4.3, 0.80, sdesc, size=8.9, color=SLATE, line_spacing=1.15)

# Helper for chart + side-insight slides (Slides 4, 5, 6, 7, 8)
def add_chart_slide(kicker, title, slide_num, chart_file, panel_title, bullets, callout_label, callout_text):
    sl = new_slide()
    add_header(sl, kicker, title, slide_num)
    # Left chart card
    add_rect(sl, 0.55, 1.18, 8.22, 5.66, fill_rgb=WHITE, border_rgb=BORDER, rounded=True)
    sl.shapes.add_picture(os.path.join(base_dir, "charts", chart_file), Inches(0.70), Inches(1.36), width=Inches(7.92))
    # Right insight card
    add_rect(sl, 8.98, 1.18, 3.80, 5.66, fill_rgb=WHITE, border_rgb=BORDER, rounded=True)
    add_rect(sl, 8.98, 1.18, 3.80, 0.08, fill_rgb=BLUE, border_rgb=None)
    add_textbox(sl, 9.18, 1.38, 3.40, 0.38, panel_title, size=12, bold=True, color=NAVY)
    add_bullets(sl, 9.18, 1.84, 3.40, 3.32, bullets, size=9.0, space_after=7)
    # Inset takeaway box at bottom of right panel
    add_rect(sl, 9.18, 5.32, 3.40, 1.32, fill_rgb=SOFT_BLUE, border_rgb=MID_BLUE, border_pt=0.75, rounded=True)
    add_textbox(sl, 9.32, 5.42, 3.12, 0.26, callout_label.upper(), size=8.2, bold=True, color=MID_BLUE, font=FONT_MONO)
    add_textbox(sl, 9.32, 5.68, 3.12, 0.88, callout_text, size=8.8, bold=False, color=NAVY, line_spacing=1.16)
    return sl

# SLIDE 4: SNAPDRAGON TRAJECTORY
add_chart_slide(
    "03  Generational PPA Trajectory",
    "Qualcomm lifted Snapdragon CPU by 164% and GPU by 188% across five generations",
    4,
    "chart1_snapdragon_trajectory.png",
    "Two Observed Inflections",
    [
        ("2022 TSMC 4nm switch.", f"Moving from Samsung 4nm on 8 Gen 1 to TSMC 4nm on 8 Gen 2 coincided with a {g['s4_to_t4_multi_pct']}% multi-core gain and a {g['s4_to_t4_wle_pct']}% 3DMark Wild Life Extreme gain."),
        ("2024 custom Oryon leap.", f"Replacing standard Arm cores with custom Oryon on TSMC 3nm coincided with a {g['oryon_jump_multi_pct']}% multi-core jump and a {g['oryon_jump_single_pct']}% single-core jump in one year."),
        ("2025 refinement.", "8 Elite Gen 5 pushed multi-core to 11,047 and Wild Life Extreme to 6,490 while listing an 8 W published TDP."),
    ],
    "Engineering takeaway",
    "These generation-to-generation jumps mix architecture, node, and foundry. Public data cannot isolate a foundry-only effect."
)

# SLIDE 5: NODE & FOUNDRY
add_chart_slide(
    "04  Process Node & Foundry Association",
    "3nm chips score higher; TSMC and Samsung means differ in this small sample",
    5,
    "chart2_foundry_node_ppa.png",
    "Statistical Verification",
    [
        ("4nm to 3nm scaling.", f"Median multi-core rose {sc['multi_4nm_to_3nm_pct']}% from {ns['4nm']['median_gb6_multi']:,.0f} to {ns['3nm']['median_gb6_multi']:,.0f} points, and median points per published TDP proxy rose {sc['eff_4nm_to_3nm_pct']}% from {ns['4nm']['median_multi_per_w']:,.0f} to {ns['3nm']['median_multi_per_w']:,.1f}."),
        ("TSMC vs Samsung means.", f"Chart 2B plots means: TSMC {fs['TSMC']['mean_gb6_multi']:,.1f} (n=19) vs Samsung {fs['Samsung']['mean_gb6_multi']:,.1f} (n=7). Mean gap {pt['gb6_multi_diff']:,.1f}, permutation p = {pt['gb6_multi_p_display']}. Median gap {pt['gb6_multi_median_diff']:,.1f}, median p = {pt['gb6_multi_median_p_display']}."),
        ("Battery score association.", f"TSMC mean battery score is {pt['battery_diff']} points higher (p {pt['battery_p_display']}). NanoReview battery_score is a public composite, not a leakage or thermal-headroom measurement."),
    ],
    "Confounding note",
    "Samsung Foundry n=7 mixes 3 Tensor, 3 Exynos, and 1 Snapdragon. TDP coverage is 15 TSMC vs 5 Samsung. Nine of ten 3nm chips are TSMC."
)

# SLIDE 6: GPU THERMAL PARETO
excl_gpu_short = "8 Gen 1, Dimensity 9200, 8 Elite Gen 4, 8 Gen 5"
add_chart_slide(
    "05  Thermal Stability & GPU Pareto",
    "Apple A19 Pro leads sustained GPU; Snapdragon leads Android rivals",
    6,
    "chart3_gpu_thermal_pareto.png",
    "Peak vs. Sustained Reality",
    [
        ("Overall sustained leader.", f"Apple A19 Pro ranks first on sustained SNL at {hl['overall_leader_score']:,.1f} (2,487 peak, 76% stability)."),
        ("Android sustained lead.", f"8 Elite Gen 5 holds 67% stability and {hl['android_leader_score']:,.1f} sustained points. Dimensity 9500 peaks at 3,119 but falls to 57% stability and {hl['android_runner_up_score']:,.1f} sustained."),
        ("Coverage note.", f"Sustained ranking uses 20 chips. Four chips with a peak SNL score but no stability % are excluded: {excl_gpu_short}."),
    ],
    "Product insight",
    "Public 3DMark stability comes from commercial phones. Sustained SNL is a better comparison than peak score alone."
)

# SLIDE 7: CPU EFFICIENCY PER WATT
excl_tdp_short = "A19 Pro, Tensor G4, Tensor G5, Dimensity 9400, 8s Gen 4, Exynos 2500"
add_chart_slide(
    "06  CPU Efficiency & Peak Power",
    "Snapdragon 8 Elite Gen 5 ranks first per published TDP proxy",
    7,
    "chart4_cpu_efficiency_pareto.png",
    "TDP Proxy vs. Peak Power",
    [
        ("Published TDP proxy lead.", f"8 Elite Gen 5 leads 20 chips with a published TDP at {eff[0]['gb6_multi_per_w']:,.1f} pts/W (8 W), followed by 8 Elite at {eff[1]['gb6_multi_per_w']:,.1f} and Dimensity 9500 at {eff[2]['gb6_multi_per_w']:,.1f}."),
        ("Missing TDP rows.", f"Six recent chips are excluded because tdp_w is missing: {excl_tdp_short}."),
        ("Real-world peak caveat.", "Geekerwan tests reported by Notebookcheck show Apple A18 Pro draws ~12.0 W in peak Geekbench 6 multi-core versus 16.5 W for 8 Elite."),
    ],
    "Die area context",
    "Confirmed public die shots show 8 Elite at 124.1 mm2 versus Apple A18 Pro at 105 mm2. Sources: Wccftech, Wikipedia, Namu Wiki."
)

# SLIDE 8: PREDICTIVE MODELING
add_chart_slide(
    "07  Pre-Silicon Predictive Model",
    "Ridge regression predicts multi-core performance at 0.8958 R2 from public specs",
    8,
    "chart5_model_validation.png",
    "Validation & Coefficients",
    [
        ("Best full-feature model.", f"Ridge (LOOCV R2 = {ridge['loocv_r2']}, MAE = {ridge['loocv_mae']}) beats OLS ({ols['loocv_r2']}) and Random Forest ({rf['loocv_r2']}). A clock-only Ridge baseline reaches R2 {clock['loocv_r2']}."),
        ("Forward 2025 test.", f"Trained only on {temp['train_n']} chips from 2021 to 2024, Ridge predicts the {temp['test_n']} unseen 2025 processors with R2 = {temp['test_r2']} and MAE = {temp['test_mae']} points."),
        ("Standardized coefficients.", f"Custom or all-big-core architecture ({coef['is_custom_or_all_big']:+.1f} pts/SD) and peak CPU clock ({coef['clock_mhz']:+.1f} pts/SD) have the largest weights. Release year ({coef['release_year']:+.1f}) is a generational proxy."),
    ],
    "Coefficient stability",
    f"LOOCV ranges: is_tsmc {stab['is_tsmc']['loocv_min']} to {stab['is_tsmc']['loocv_max']}; process_nm {stab['process_nm']['loocv_min']} to {stab['process_nm']['loocv_max']}. Those two weights move more than clock."
)

# SLIDE 9: RECOMMENDATIONS & LIMITATIONS
s9 = new_slide()
add_header(s9, "08  Recommendations & Limitations", "Three testable priorities for Qualcomm SoC teams and honest data boundaries", 9)

recs = [
    ("01  LOWER PEAK ORYON POWER", "Close the ~4.5 W peak multi-core gap against Apple", "Capping peak voltage-frequency points on prime Oryon cores can narrow Apple's peak efficiency lead (12.0 W vs 16.5 W on A18 Pro vs 8 Elite) while keeping Qualcomm's #1 multi-core output per published TDP proxy at 8 W."),
    ("02  LEAD WITH SUSTAINED GPU", "Benchmark sustained 3DMark output over peak bursts", f"OEM messaging built around sustained Steel Nomad Light scores ({hl['android_leader_score']:,.1f} for 8 Elite Gen 5 vs {hl['android_runner_up_score']:,.1f} for Dimensity 9500) shows Qualcomm's Android sustained lead. Apple A19 Pro remains first overall at {hl['overall_leader_score']:,.1f}."),
    ("03  READ FOUNDRY GAPS AS ASSOCIATIONS", "Treat the TSMC gap as an observed association", f"TSMC chips show higher mean multi-core scores in this sample (p = {pt['gb6_multi_p_display']}). The Samsung Foundry group mixes vendors and TDP coverage is 15 vs 5. Node access decisions need internal PPA data."),
]
for i, (rk, rtitle, rbody) in enumerate(recs):
    rx = 0.55 + i * 4.14
    add_rect(s9, rx, 1.24, 3.94, 3.55, fill_rgb=WHITE, border_rgb=BORDER, rounded=True)
    add_rect(s9, rx, 1.24, 3.94, 0.09, fill_rgb=BLUE if i != 1 else NAVY, border_rgb=None)
    add_textbox(s9, rx + 0.18, 1.44, 3.58, 0.28, rk, size=8.4, bold=True, color=MID_BLUE, font=FONT_MONO)
    add_textbox(s9, rx + 0.18, 1.76, 3.58, 0.70, rtitle, size=12.0, bold=True, color=NAVY, line_spacing=1.15)
    add_textbox(s9, rx + 0.18, 2.50, 3.58, 2.14, rbody, size=9.4, color=DARK_TXT, line_spacing=1.22)

# Bottom Honest Limitations Card
add_rect(s9, 0.55, 5.04, 12.23, 1.80, fill_rgb=INSET_BG, border_rgb=BORDER, rounded=True)
add_rect(s9, 0.55, 5.04, 0.10, 1.80, fill_rgb=NAVY, border_rgb=None)
add_textbox(s9, 0.84, 5.18, 11.7, 0.30, "HONEST LIMITATIONS & NEXT VALIDATION STEPS", size=9.2, bold=True, color=MID_BLUE, font=FONT_MONO)
add_bullets(s9, 0.84, 5.50, 11.7, 1.22, [
    ("Host phone cooling variance.", "Public 3DMark stability reflects commercial smartphones with different vapor chambers, not bare silicon on a uniform test bench."),
    ("Published TDP proxy vs lab power rails.", "TDP values come from NanoReview specs and are a proxy, not measured sustained power. Internal power-rail telemetry is needed before tape-out decisions."),
    ("Small sample and sparse die area.", "With 26 chips, 7 Samsung Foundry chips, and only 2 confirmed public die areas, foundry and area comparisons stay directional."),
], size=9.1, space_after=4)

prs.core_properties.title = "Mobile SoC PPA and Thermal Efficiency Analytics"
prs.core_properties.subject = "Semiconductor Analytics Portfolio"
prs.core_properties.author = "Eduardo Santos Flores"
prs.core_properties.category = "EdoAnalytics Portfolio"
prs.save(out_pptx)
print("SAVED_PPTX:", out_pptx, "slides:", len(prs.slides))
