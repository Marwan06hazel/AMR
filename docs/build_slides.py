"""Builds docs/AMR_Presentation.pptx from the saved results and figures.
Run after the notebooks, report_figures.py and the dashboard screenshots:  python docs/build_slides.py"""
import json
from pathlib import Path

import pandas as pd
from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_TICK_MARK
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

# ---- edit these two lines, then run the script again -------------------------------------------------------------
TEAM = "Team members: ____________________"
SUPERVISOR = "Supervisor: ____________________"
# -------------------------------------------------------------------------------------------------------------------

DOCS = Path(__file__).resolve().parent
ROOT = DOCS.parent
FIG, RFIG = DOCS / "figures", ROOT / "results" / "figures"
RES = ROOT / "results"
OUT = DOCS / "AMR_Presentation.pptx"

comp = pd.read_csv(DOCS / "model_comparison.csv", index_col=0)
rv = pd.read_csv(DOCS / "random_vs_temporal.csv")
wins = pd.read_csv(DOCS / "model_wins.csv")
final = pd.read_csv(RES / "final_models.csv").set_index("antibiotic")
rec = pd.read_csv(RES / "recommendation_results.csv")
nitro = pd.read_csv(RES / "nitrofurantoin_escalation.csv")
fair = pd.read_csv(RES / "fairness_by_group.csv")
fair_rec = pd.read_csv(RES / "fairness_recommendation.csv")
fair_rec = fair_rec.rename(columns={fair_rec.columns[1]: "group"})
ladders = json.load(open(RES / "ladders.json"))["ladders"]

GREEN = RGBColor(0x12, 0x6B, 0x57)
DARK = RGBColor(0x0C, 0x33, 0x2A)
MINT = RGBColor(0x9F, 0xD8, 0xC4)
TINT = RGBColor(0xEC, 0xF5, 0xF1)
WARN_TINT = RGBColor(0xFD, 0xF1, 0xE4)
INK = RGBColor(0x1E, 0x29, 0x27)
MUTED = RGBColor(0x5B, 0x6B, 0x67)
GREY = RGBColor(0xA7, 0xB1, 0xAE)
LIGHT = RGBColor(0xB9, 0xD9, 0xCE)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
AWARE_COL = {"Access": RGBColor(0x1A, 0x9E, 0x77), "Watch": RGBColor(0xD9, 0x73, 0x2B),
             "Reserve": RGBColor(0xC9, 0x3C, 0x3C)}
FONT = "Calibri"
SHORT = {"Trimethoprim/Sulfamethoxazole": "TMP/SMX", "Amoxicillin/Clavulanic Acid": "Amox/Clav",
         "Piperacillin/Tazobactam": "Pip/Tazo", "Ampicillin/Sulbactam": "Amp/Sulb"}


def short(ab):
    return SHORT.get(ab, ab)


def rec_row(sample, strategy):
    return rec[(rec["sample"] == sample) & (rec.strategy == strategy)].iloc[0]


def sys_row(sample, t):
    return rec_row(sample, f"model + ladder, threshold {t}%")


I = Inches
prs = Presentation()
prs.slide_width, prs.slide_height = I(13.333), I(7.5)
L_TITLE, L_TITLE_ONLY = prs.slide_layouts[0], prs.slide_layouts[5]
W = 13.333
slide_no = [0]


# ------------------------------------------------------------------------------------------------ helpers
def style_runs(paragraph, size, color, bold=False, italic=False):
    for r in paragraph.runs:
        r.font.size, r.font.bold, r.font.italic, r.font.name = Pt(size), bold, italic, FONT
        r.font.color.rgb = color


def add_bullet(paragraph, indent_in=0.22):
    pPr = paragraph._p.get_or_add_pPr()
    pPr.set("marL", str(int(I(indent_in))))
    pPr.set("indent", str(-int(I(indent_in))))
    bu = etree.SubElement(pPr, qn("a:buChar"))
    bu.set("char", "•")


def text(slide, x, y, w, h, paras, size=16, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         space_after=6, name=None):
    """paras: list of str or dict(t=str | [(text, {bold, color, size, italic})], size, bold, color, bullet)."""
    box = slide.shapes.add_textbox(I(x), I(y), I(w), I(h))
    if name:
        box.name = name
    fill_frame(box.text_frame, paras, size, color, bold, align, anchor, space_after)
    return box


def fill_frame(tf, paras, size=16, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
               space_after=6, margin=0.04):
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = I(margin)
    tf.margin_top = tf.margin_bottom = I(0.03)
    for i, p in enumerate(paras):
        p = {"t": p} if isinstance(p, str) else p
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = align
        para.space_after = Pt(p.get("space_after", space_after))
        runs = p["t"] if isinstance(p["t"], list) else [(p["t"], {})]
        for t, o in runs:
            r = para.add_run()
            r.text = t
            f = r.font
            f.name = FONT
            f.size = Pt(o.get("size", p.get("size", size)))
            f.bold = o.get("bold", p.get("bold", bold))
            f.italic = o.get("italic", False)
            f.color.rgb = o.get("color", p.get("color", color))
        if p.get("bullet"):
            add_bullet(para)


def shape(slide, kind, x, y, w, h, fill, name=None, radius=0.08):
    s = slide.shapes.add_shape(kind, I(x), I(y), I(w), I(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    s.line.fill.background()
    s.shadow.inherit = False
    if kind == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    if name:
        s.name = name
    return s


def card(slide, x, y, w, h, fill=TINT, name=None):
    return shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill, name, radius=0.06)


def badge(slide, x, y, label, fill=GREEN, d=0.46, size=16):
    s = shape(slide, MSO_SHAPE.OVAL, x, y, d, d, fill, name=f"badge {label}")
    tf = s.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    fill_frame(tf, [str(label)], size=size, color=WHITE, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
               space_after=0, margin=0)
    return s


def icon_card(slide, x, y, w, h, n, head, body, fill=TINT, body_size=15, head_size=18):
    card(slide, x, y, w, h, fill, name=f"card {head}")
    badge(slide, x + 0.25, y + 0.25, n)
    text(slide, x + 0.85, y + 0.24, w - 1.05, 0.5, [head], size=head_size, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, x + 0.25, y + 0.86, w - 0.5, h - 1.0, [body], size=body_size, color=INK)


def stat(slide, x, y, w, big, label, color=GREEN, big_size=48, label_size=15):
    text(slide, x, y, w, 0.9 * big_size / 48, [big], size=big_size, color=color, bold=True, space_after=0)
    text(slide, x, y + 0.85 * big_size / 48, w, 0.7, [label], size=label_size, color=MUTED)


def picture(slide, path, x, y, w, h, alt):
    from PIL import Image
    iw, ih = Image.open(path).size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    pic = slide.shapes.add_picture(str(path), I(x + (w - pw) / 2), I(y + (h - ph) / 2), I(pw), I(ph))
    pic._element.nvPicPr.cNvPr.set("descr", alt)
    return pic


def new_slide(title, notes):
    slide_no[0] += 1
    s = prs.slides.add_slide(L_TITLE_ONLY)
    t = s.shapes.title
    t.left, t.top, t.width, t.height = I(0.6), I(0.38), I(W - 1.2), I(0.9)
    t.text = title
    t.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    t.text_frame.margin_left = I(0.04)
    p = t.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    style_runs(p, 34, INK, bold=True)
    text(s, 0.6, 7.0, 8, 0.32, ["AMR prediction and antibiotic recommendation"], size=10, color=MUTED)
    text(s, W - 1.6, 7.0, 1.0, 0.32, [str(slide_no[0])], size=10, color=MUTED, align=PP_ALIGN.RIGHT)
    s.notes_slide.notes_text_frame.text = notes
    return s


def bar_chart(slide, x, y, w, h, cats, series, colors, fmt='0.0"%"', vmin=None, vmax=None, legend=False,
              point_colors=None, label_size=13, gap=55, name="chart"):
    cd = CategoryChartData()
    cd.categories = cats
    for sname, vals in series:
        cd.add_series(sname, vals)
    gf = slide.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, I(x), I(y), I(w), I(h), cd)
    gf.name = name
    ch = gf.chart
    ch.font.size, ch.font.name = Pt(label_size), FONT
    ch.font.color.rgb = INK
    plot = ch.plots[0]
    plot.gap_width = gap
    if len(series) > 1:
        plot.overlap = -5
    for s_i, ser in enumerate(plot.series):
        ser.format.fill.solid()
        ser.format.fill.fore_color.rgb = colors[s_i]
        ser.invert_if_negative = False
    if point_colors:
        for i, c in enumerate(point_colors):
            pt = plot.series[0].points[i]
            pt.format.fill.solid()
            pt.format.fill.fore_color.rgb = c
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.number_format, dl.number_format_is_linked = fmt, False
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    dl.font.size, dl.font.name = Pt(label_size), FONT
    dl.font.color.rgb = INK
    va, ca = ch.value_axis, ch.category_axis
    if vmin is not None:
        va.minimum_scale = vmin
    if vmax is not None:
        va.maximum_scale = vmax
    va.has_major_gridlines = False
    va.visible = False
    ca.reverse_order = True
    ca.major_tick_mark = XL_TICK_MARK.NONE
    ca.format.line.color.rgb = GREY
    ca.tick_labels.font.size = Pt(label_size)
    ca.tick_labels.font.color.rgb = INK
    ch.has_legend = legend
    if legend:
        ch.legend.position = XL_LEGEND_POSITION.BOTTOM
        ch.legend.include_in_layout = False
        ch.legend.font.size = Pt(label_size)
    return ch


def table(slide, rows, x, y, col_w, size=13, row_h=0.4, bold_first_col=False, highlight=(), name="table"):
    shp = slide.shapes.add_table(len(rows), len(rows[0]), I(x), I(y), I(sum(col_w)), I(row_h * len(rows)))
    shp.name = name
    tb = shp.table
    for j, cw in enumerate(col_w):
        tb.columns[j].width = I(cw)
    for i, row in enumerate(rows):
        tb.rows[i].height = I(row_h)
        for j, val in enumerate(row):
            c = tb.cell(i, j)
            c.margin_left = c.margin_right = I(0.08)
            c.margin_top = c.margin_bottom = I(0.04)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.text_frame.word_wrap = True
            head = i == 0
            fill_frame(c.text_frame, [str(val)], size=size, color=WHITE if head else INK,
                       bold=head or (bold_first_col and j == 0), space_after=0, margin=0.08)
            c.fill.solid()
            c.fill.fore_color.rgb = GREEN if head else (LIGHT if i in highlight else (TINT if i % 2 == 0 else WHITE))
    return shp


# ------------------------------------------------------------------------------------------------ 1 title
slide_no[0] += 1
s = prs.slides.add_slide(L_TITLE)
s.background.fill.solid()
s.background.fill.fore_color.rgb = DARK
text(s, 0.8, 1.35, 8.4, 0.45, ["DEPI graduation project, Data Science track"], size=16, color=MINT, bold=True)
t = s.shapes.title
t.left, t.top, t.width, t.height = I(0.8), I(1.85), I(8.4), I(2.5)
t.text = "Early prediction of antibiotic resistance and narrow-spectrum antibiotic recommendation"
t.text_frame.vertical_anchor = MSO_ANCHOR.TOP
t.text_frame.margin_left = I(0.04)
t.text_frame.word_wrap = True
p = t.text_frame.paragraphs[0]
p.alignment = PP_ALIGN.LEFT
style_runs(p, 38, WHITE, bold=True)
sub = s.placeholders[1]
sub.left, sub.top, sub.width, sub.height = I(0.8), I(4.4), I(8.4), I(0.6)
sub.text = "Machine learning on 132,654 cultures from the Stanford ARMD dataset"
sub.text_frame.margin_left = I(0.04)
sp = sub.text_frame.paragraphs[0]
sp.alignment = PP_ALIGN.LEFT
style_runs(sp, 20, MINT)
text(s, 0.8, 5.45, 8.4, 1.3, [TEAM, SUPERVISOR, {"t": "December 2026", "size": 14, "color": MINT}], size=16,
     color=WHITE, space_after=4)
text(s, 10.0, 1.85, 2.6, 0.4, ["WHO AWaRe groups"], size=14, color=MINT, bold=True)
for i, (g, sub_t) in enumerate([("Access", "narrow, first choice"), ("Watch", "broader"),
                                ("Reserve", "last resort")]):
    pill = shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 10.0, 2.35 + i * 0.95, 2.6, 0.75, AWARE_COL[g], name=f"pill {g}",
                 radius=0.5)
    fill_frame(pill.text_frame, [{"t": [(g, {"bold": True, "size": 18}), (f"  {sub_t}", {"size": 13})]}],
               color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, space_after=0)
text(s, 10.0, 5.25, 2.6, 0.7, ["The system starts at the top and moves down only when needed."], size=13,
     color=MINT)
s.notes_slide.notes_text_frame.text = (
    "Our project predicts, at the moment a culture is ordered, whether the bacteria will be resistant to each of 28 "
    "antibiotics, and uses those predictions to recommend the narrowest antibiotic that is likely to work. The three "
    "coloured groups on the right are the WHO AWaRe classes that order antibiotics from narrow to broad.")

# ------------------------------------------------------------------------------------------------ 2 problem
s = new_slide("Doctors must choose before the lab answers",
              "When a sample is taken, the lab needs two to three days to say which antibiotics work. The doctor "
              "cannot wait, so the first antibiotic is a guess based on experience: empirical therapy. Guess too "
              "narrow and the patient gets a drug the bacteria resist. Guess too broad and we feed antibiotic "
              "resistance, which the WHO lists among the largest threats to global health.")
steps = [("Day 0: sample taken", "The doctor starts an antibiotic now, without knowing the bacteria."),
         ("Day 1: organism known", "The lab identifies the bacteria, for example E. coli."),
         ("Day 2 to 3: full result", "The lab reports which antibiotics work. Only now is the choice confirmed.")]
for i, (h, b) in enumerate(steps):
    x = 0.6 + i * 4.215
    icon_card(s, x, 1.6, 3.7, 2.1, i + 1, h, b)
    if i < 2:
        shape(s, MSO_SHAPE.RIGHT_ARROW, x + 3.79, 2.5, 0.34, 0.34, GREEN, name="arrow")
text(s, 0.6, 4.05, 12, 0.5, ["The decision on day 0 can go wrong in two ways"], size=20, bold=True)
card(s, 0.6, 4.65, 5.9, 1.95, WARN_TINT, name="too narrow")
text(s, 0.85, 4.85, 5.4, 1.6, [{"t": "Too narrow", "bold": True, "size": 18, "color": AWARE_COL["Watch"]},
                               "If the bacteria are resistant, effective treatment waits for the 2 to 3 days "
                               "the lab needs."], size=16)
card(s, 6.83, 4.65, 5.9, 1.95, WARN_TINT, name="too broad")
text(s, 7.08, 4.85, 5.4, 1.6, [{"t": "Too broad", "bold": True, "size": 18, "color": AWARE_COL["Reserve"]},
                               "Starting with broad drugs to be safe drives more resistance, and the strongest "
                               "drugs stop working."], size=16)

# ------------------------------------------------------------------------------------------------ 3 goal
s = new_slide("Predict resistance, then recommend",
              "The system has two parts. First, 28 models, one per antibiotic, estimate the probability of "
              "resistance from information available at order time. Second, a recommendation step walks from narrow "
              "to broad drugs and stops at the first one that is likely enough to work. Around this we added "
              "calibration, explanations, a fairness check and a dashboard.")
card(s, 0.6, 1.55, 5.9, 2.25, name="predict")
badge(s, 0.85, 1.8, 1)
text(s, 1.45, 1.78, 4.8, 0.5, ["Predict"], size=22, bold=True)
text(s, 0.85, 2.4, 5.4, 1.3, ["For each of 28 antibiotics: the probability that the bacteria are resistant, "
                              "using only what is known when the culture is ordered."], size=16)
card(s, 6.83, 1.55, 5.9, 2.25, name="recommend")
badge(s, 7.08, 1.8, 2)
text(s, 7.68, 1.78, 4.8, 0.5, ["Recommend"], size=22, bold=True)
text(s, 7.08, 2.4, 5.4, 1.3, ["The narrowest antibiotic whose chance of working is at least 80%, 85% or 90%, "
                              "starting from WHO Access drugs."], size=16)
text(s, 0.6, 4.1, 12, 0.45, ["Pipeline"], size=18, bold=True)
pipe = [("Patient info", "history, ward and age before the order"), ("Preprocess", "one-hot, scaling, missing"),
        ("Train models", "LR, DT, RF, XGBoost, LightGBM"), ("Calibrate", "isotonic, on 2020 to 2021"),
        ("Recommend", "narrow to broad, WHO AWaRe"), ("Explain", "SHAP, fairness, dashboard")]
for i, (h, b) in enumerate(pipe):
    x = 0.6 + i * 2.06
    card(s, x, 4.6, 1.83, 2.05, name=f"step {h}")
    badge(s, x + 0.15, 4.75, i + 1, d=0.4, size=14)
    text(s, x + 0.12, 5.25, 1.6, 0.4, [h], size=15, bold=True)
    text(s, x + 0.12, 5.65, 1.6, 0.95, [b], size=14, color=MUTED)

# ------------------------------------------------------------------------------------------------ 4 data
s = new_slide("Data: Stanford ARMD, 2007 to 2024",
              "We used the Antibiotic Resistance Microbiology Dataset from Stanford Health Care, published in "
              "Scientific Data in 2025. After cleaning there is one row per culture. Urine is almost three quarters "
              "of the data. Each antibiotic column is 1 for resistant, 0 for susceptible, or empty when the lab did "
              "not test it, and on average the lab tests about 12 of the 28 drugs per culture.")
for i, (big, lab) in enumerate([("132,654", "cultures"), ("66,847", "adult patients"), ("28", "antibiotics predicted"),
                                ("11.75", "drugs tested per culture, on average")]):
    stat(s, 0.6 + (i % 2) * 3.1, 1.6 + (i // 2) * 1.85, 2.9, big, lab)
text(s, 0.6, 5.45, 5.9, 1.4, ["Each target: 1 = resistant, 0 = susceptible, empty = not tested.",
                              "Resistance ranges from 0.6% (Ertapenem) to 51% (Erythromycin), so the classes are "
                              "imbalanced."], size=15)
text(s, 6.9, 1.55, 5.8, 0.45, ["Cultures by sample type"], size=18, bold=True)
ch = bar_chart(s, 6.9, 2.05, 5.8, 3.2, ["Urine", "Respiratory", "Blood"], [("Cultures", (97181, 21844, 13629))],
               [GREEN], fmt="#,##0", vmin=0, vmax=120000, label_size=15, gap=45, name="sample types chart")
text(s, 6.9, 5.45, 5.8, 1.2, ["All three sample types are used. Each has its own list of candidate drugs."],
     size=15, color=MUTED)

# ------------------------------------------------------------------------------------------------ 5 leakage
s = new_slide("Only information known at order time",
              "This is the leakage rule. Everything the model sees must exist before the culture is ordered: earlier "
              "antibiotics, earlier cultures and earlier resistant results are counted only up to the order date. "
              "The organism of the current culture is left out, because the lab reports it about a day later. We "
              "trained a second set of models that do see it, only as an upper bound.")
rows = [["Feature group", "Examples", "Count"],
        ["Care context", "inpatient or outpatient, ward, sample type, nursing home", "7"],
        ["Demographics", "age band, sex (man = 1, woman = 0), area deprivation", "4"],
        ["Earlier antibiotics", "18 classes, 9 subclasses, count, days since last", "29"],
        ["Earlier procedures", "catheter, central line, dialysis, ventilation, surgery", "7"],
        ["Earlier organisms", "16 organism groups, days since last", "17"],
        ["Earlier resistance", "19 antibiotics with an earlier resistant result", "20"],
        ["Vitals and labs", "heart rate, temperature, WBC, creatinine, lactate", "15"],
        ["Total", "", "99"]]
table(s, rows, 0.6, 1.55, [2.2, 4.6, 0.8], size=14, row_h=0.56, bold_first_col=True, name="feature table")
card(s, 8.6, 1.55, 4.13, 2.3, name="rule card")
text(s, 8.85, 1.75, 3.7, 2.0, [{"t": "The rule", "bold": True, "size": 18},
                               "Every input must be known before the culture order time."], size=16)
card(s, 8.6, 4.1, 4.13, 2.6, WARN_TINT, name="left out card")
text(s, 8.85, 4.3, 3.7, 2.3, [{"t": "Left out on purpose", "bold": True, "size": 18,
                               "color": AWARE_COL["Watch"]},
                              "The current culture's organism. The lab reports it a day later, so it is used "
                              "only in a separate upper-bound run."], size=16)

# ------------------------------------------------------------------------------------------------ 6 split
s = new_slide("Tested on the future, not at random",
              "The team's first version split patients at random, so every year appeared in training and in test. "
              "We changed this to a split by year: train on 2007 to 2019, tune on 2020 and 2021, and test once on "
              "2022 to 2024. That matches how the system would be used: trained on the past, applied to new patients.")
picture(s, FIG / "split.png", 0.6, 1.4, W - 1.2, 3.95, "Cultures per year in the random split and the temporal split")
for i, (h, b) in enumerate([("Train: 2007 to 2019", "89,874 cultures, to fit the models"),
                            ("Validation: 2020 to 2021", "20,115 cultures, to pick settings and calibrate"),
                            ("Test: 2022 to 2024", "22,665 cultures, used once for the final numbers")]):
    x = 0.6 + i * 4.13
    card(s, x, 5.5, 3.87, 1.3, name=f"split {h}")
    text(s, x + 0.2, 5.6, 3.5, 1.15, [{"t": h, "bold": True, "size": 17}, b], size=15, space_after=2)

# ------------------------------------------------------------------------------------------------ 7 models
best = comp.auroc_empirical.idxmax()
s = new_slide(f"{best} predicts best",
              f"We trained five model types for every antibiotic and compared mean test AUROC over the 28 drugs. "
              f"Without the organism, {best} is best at {comp.auroc_empirical.max():.3f}. When the organism is known, "
              f"all models jump to about 0.81, which shows how much information the lab result adds. For the final "
              f"system we kept the best model per antibiotic, chosen on validation AUROC.")
text(s, 0.6, 1.45, 7.8, 0.45, ["Mean test AUROC over 28 antibiotics, test years 2022 to 2024"], size=16, bold=True)
models = list(comp.index)
bar_chart(s, 0.6, 1.95, 7.8, 4.95, models,
          [("Organism unknown (main)", list(comp.auroc_empirical)),
           ("Organism known (upper bound)", list(comp.auroc_organism))],
          [GREEN, GREY], fmt="0.000", vmin=0.5, vmax=0.9, legend=True, label_size=14, gap=45, name="model chart")
stat(s, 8.9, 1.5, 3.8, f"{comp.auroc_empirical.max():.3f}", f"mean test AUROC, {best}, organism unknown")
card(s, 8.9, 3.4, 3.83, 3.3, name="wins card")
text(s, 9.15, 3.6, 3.4, 3.0, [{"t": "Best model per antibiotic", "bold": True, "size": 17}] +
     [{"t": f"{m}: {n}", "bullet": True} for m, n in zip(wins.iloc[:, 0], wins.iloc[:, 1])] +
     [{"t": "chosen on validation AUROC", "color": MUTED, "size": 14}], size=16, space_after=4)

# ------------------------------------------------------------------------------------------------ 8 random vs temporal
lr = rv[rv["mode"] == "empirical"].iloc[0]
s = new_slide("A random split looks better than it is",
              f"Same model, same features, only the split changed. With a random split Logistic Regression scored "
              f"{lr.random:.3f}; tested on later years it scores {lr.temporal:.3f}. Resistance changes over time, so "
              f"a random split lets the model see the future. Every number in this talk uses the temporal split.")
stat(s, 0.6, 1.6, 4.5, f"{lr.random:.3f}", "random split (the first version)", color=GREY, big_size=54)
stat(s, 0.6, 3.15, 4.5, f"{lr.temporal:.3f}", "temporal split, test 2022 to 2024", big_size=54)
text(s, 0.6, 4.85, 4.5, 1.9, ["Same model (Logistic Regression) and features. Resistance changes over time, so a "
                              "random split overstates performance on future patients."], size=16)
picture(s, FIG / "random_vs_temporal.png", 5.5, 1.4, 7.23, 5.45,
        "Test AUROC per antibiotic for the random split and the temporal split")

# ------------------------------------------------------------------------------------------------ 9 final models
brier_gain = (1 - final.brier_calibrated.mean() / final.brier_raw.mean()) * 100
uti = final.loc[["Nitrofurantoin", "Trimethoprim/Sulfamethoxazole", "Amoxicillin/Clavulanic Acid"], "test_auroc"]
s = new_slide("Final model for each antibiotic",
              f"Each bar is the final calibrated model for one antibiotic, coloured by WHO group. The mean test AUROC "
              f"is {final.test_auroc.mean():.3f}. Drugs tested on a narrow set of bacteria, such as Amikacin, are easy "
              f"to predict. The common urinary drugs are harder, around {uti.min():.2f} to {uti.max():.2f}. Isotonic "
              f"calibration on the validation years lowered the Brier score by {brier_gain:.0f}%, which matters "
              f"because the recommendation uses a probability cut-off.")
picture(s, FIG / "final_models.png", 0.6, 1.4, 7.45, 5.45, "Test AUROC of the final model for each antibiotic")
stat(s, 8.6, 1.5, 4.1, f"{final.test_auroc.mean():.3f}", "mean test AUROC of the final calibrated models")
stat(s, 8.6, 3.05, 4.1, f"{brier_gain:.0f}%", "lower Brier score after isotonic calibration")
text(s, 8.6, 4.65, 4.13, 2.2, [f"Highest: Amikacin {final.loc['Amikacin', 'test_auroc']:.2f}.",
                               f"Harder: urinary first-line drugs such as Nitrofurantoin and TMP/SMX, about "
                               f"{uti.min():.2f} to {uti.max():.2f}."], size=16)

# ------------------------------------------------------------------------------------------------ 10 algorithm
s = new_slide("Recommend: narrow first, broad if needed",
              "For each sample type there is a list of single antibiotics from narrow to broad, following the WHO "
              "AWaRe groups. A drug stays on the list only if the lab tests it often enough for that sample type and "
              "its model is good enough. For a new patient the system walks down the list and returns the first drug "
              "whose calibrated chance of working reaches the threshold. If no drug reaches it, it gives no "
              "recommendation instead of forcing a choice.")
text(s, 0.6, 1.4, 7, 0.45, ["Urine candidate list, narrow to broad"], size=18, bold=True)
aware = final["aware"].to_dict()
for g_i, g in enumerate(["Access", "Watch"]):
    x = 9.3 + g_i * 1.75
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x, 1.53, 0.28, 0.24, AWARE_COL[g], name=f"legend {g}", radius=0.3)
    text(s, x + 0.36, 1.43, 1.4, 0.4, [g], size=14, color=INK)
for i, ab in enumerate(ladders["URINE"]):
    x, y = 0.6 + (i % 5) * 2.47, 1.95 + (i // 5) * 0.75
    chip = shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, 2.25, 0.58, AWARE_COL[aware[ab]], name=f"chip {ab}",
                 radius=0.3)
    fill_frame(chip.text_frame, [f"{i + 1}  {short(ab)}"], size=15, color=WHITE, bold=True, align=PP_ALIGN.CENTER,
               anchor=MSO_ANCHOR.MIDDLE, space_after=0)
text(s, 3.1, 3.42, 9.6, 0.75,
     [{"t": [("Blood: ", {"bold": True}), (", ".join(short(a) for a in ladders["BLOOD"]), {})]},
      {"t": [("Respiratory: ", {"bold": True}), (", ".join(short(a) for a in ladders["RESPIRATORY"]), {})]}],
     size=15, space_after=2)
rules = [("Data rule 1", "Tested on at least 35% of training cultures of that sample type."),
         ("Data rule 2", "Model reaches a validation AUROC of at least 0.65."),
         ("Decision", "Give the first drug with a chance of working at or above the threshold. Otherwise, none.")]
for i, (h, b) in enumerate(rules):
    icon_card(s, 0.6 + i * 4.13, 4.5, 3.87, 2.25, i + 1, h, b, body_size=16)

# ------------------------------------------------------------------------------------------------ 11 urine results
u = {t: sys_row("URINE", t) for t in (80, 85, 90)}
fixed_u = ["Nitrofurantoin", "Trimethoprim/Sulfamethoxazole", "Ciprofloxacin", "Ceftriaxone", "Meropenem"]
cats = [f"System, {t}%" for t in (80, 85, 90)] + [f"Always {short(a)}" for a in fixed_u]
vals = [u[t]["success_%"] for t in (80, 85, 90)] + [rec_row("URINE", f"always {a}")["success_%"] for a in fixed_u]
mero_u = rec_row("URINE", "always Meropenem")["success_%"]
s = new_slide("Urine: better than every fixed narrow rule",
              f"We replayed the test years. For each urine culture the system made a recommendation, and we checked "
              f"the lab result for that drug. At the 85% threshold the chosen drug worked in {u[85]['success_%']:.1f}% "
              f"of checkable cultures, more than always giving Nitrofurantoin, Ciprofloxacin or even Ceftriaxone, while "
              f"{u[85]['access_%']:.0f}% of the choices were narrow Access drugs. Only always-Meropenem scored higher, "
              f"and using a last-line drug for every urinary infection is exactly the overuse we want to avoid.")
text(s, 0.6, 1.45, 7.9, 0.45, ["Share of checkable test cultures where the drug worked"], size=16, bold=True)
bar_chart(s, 0.6, 1.95, 7.9, 4.9, cats, [("Worked in the lab", vals)], [GREEN], vmin=50, vmax=105,
          point_colors=[GREEN] * 3 + [GREY] * 5, label_size=14, gap=40, name="urine results chart")
stat(s, 8.9, 1.5, 3.8, f"{u[85]['success_%']:.1f}%", "worked, system at the 85% threshold")
stat(s, 8.9, 3.05, 3.8, f"{u[85]['access_%']:.0f}%", "of those choices were WHO Access drugs")
card(s, 8.9, 4.65, 3.83, 2.1, name="meropenem note")
text(s, 9.1, 4.8, 3.45, 1.85, [f"Only always-Meropenem scored higher ({mero_u:.1f}%). It is a last-line drug, and "
                               f"giving it to every patient is the overuse we want to stop."], size=15)

# ------------------------------------------------------------------------------------------------ 12 blood / resp
s = new_slide("Blood and respiratory cultures",
              "For blood and respiratory samples no Access drug passed the data rules, so every recommendation is a "
              "Watch drug, and only about half of the choices could be checked against a lab result. For blood the "
              "system beats always-Ceftriaxone, the usual first choice, but the broadest drugs score higher. For "
              "respiratory samples it beats every fixed choice, including Meropenem.")
for k, (sample, fixed) in enumerate([("BLOOD", ["Ceftriaxone", "Ciprofloxacin", "Piperacillin/Tazobactam",
                                                "Meropenem"]),
                                     ("RESPIRATORY", ["Levofloxacin", "Ciprofloxacin", "Cefepime",
                                                      "Piperacillin/Tazobactam", "Meropenem"])]):
    x = 0.6 + k * 6.23
    text(s, x, 1.45, 5.9, 0.45, [sample.title()], size=18, bold=True)
    cats = [f"System, {t}%" for t in (80, 85, 90)] + [f"Always {short(a)}" for a in fixed]
    vals = [sys_row(sample, t)["success_%"] for t in (80, 85, 90)] + \
           [rec_row(sample, f"always {a}")["success_%"] for a in fixed]
    bar_chart(s, x, 1.95, 5.9, 4.3, cats, [("Worked in the lab", vals)], [GREEN], vmin=50, vmax=108,
              point_colors=[GREEN] * 3 + [GREY] * len(fixed), label_size=14, gap=40,
              name=f"{sample.lower()} results chart")
text(s, 0.6, 6.35, 12.1, 0.6, ["All recommendations here are Watch drugs. Only about half of them could be checked "
                               "against a lab result."], size=15, color=MUTED)

# ------------------------------------------------------------------------------------------------ 13 threshold
nit_ok = nitro[nitro.group.str.contains("OK")].iloc[0]
nit_esc = nitro[nitro.group.str.contains("escalate")].iloc[0]
s = new_slide("Choosing the threshold",
              f"The threshold is how sure the system must be before it gives a drug. A low threshold keeps more narrow "
              f"drugs; a high one is safer but moves to broader drugs more often. We suggest 85% as the default. The "
              f"lower card shows that the model separates risk: when it judged Nitrofurantoin safe, "
              f"{nit_ok.lab_resistant_pct:.1f}% of those cultures were resistant; when it moved on, "
              f"{nit_esc.lab_resistant_pct:.1f}% were.")
desc = {80: "most narrow choices", 85: "suggested default", 90: "highest success"}
for i, t in enumerate((80, 85, 90)):
    x = 0.6 + i * 4.13
    on = t == 85
    card(s, x, 1.5, 3.87, 2.9, GREEN if on else TINT, name=f"threshold {t}")
    c1, c2 = (WHITE, MINT) if on else (INK, MUTED)
    text(s, x + 0.3, 1.65, 3.3, 2.65, [{"t": f"{t}%", "size": 44, "bold": True, "color": WHITE if on else GREEN},
                                       {"t": f"{u[t]['success_%']:.1f}% worked", "size": 18, "bold": True},
                                       f"{u[t]['access_%']:.0f}% WHO Access drugs",
                                       {"t": desc[t], "color": c2, "size": 16}], size=17, color=c1, space_after=4)
text(s, 0.6, 4.6, 12, 0.4, ["Urine cultures, test years 2022 to 2024"], size=14, color=MUTED)
card(s, 0.6, 5.1, 12.13, 1.65, name="risk separation")
text(s, 0.85, 5.25, 11.6, 1.4, [{"t": "The model separates risk for the first-line drug", "bold": True, "size": 18},
                                f"When it judged Nitrofurantoin safe, {nit_ok.lab_resistant_pct:.1f}% of those "
                                f"cultures were resistant. When it moved to the next drug, "
                                f"{nit_esc.lab_resistant_pct:.1f}% were, more than twice as many."], size=16)

# ------------------------------------------------------------------------------------------------ 14 SHAP
s = new_slide("Why the model decides (SHAP)",
              "SHAP shows how much each input pushed one prediction up or down. In this patient an earlier "
              "Ciprofloxacin-resistant result and a recent antibiotic push the predicted resistance up. Across "
              "drugs the strongest signal is an earlier resistant result to the same or a related drug, which matches "
              "clinical knowledge. The current organism never appears, which is our check that it did not leak in.")
picture(s, RFIG / "shap_waterfall_cipro.png", 0.6, 1.4, 7.0, 5.1,
        "SHAP waterfall for one patient's predicted Ciprofloxacin resistance")
text(s, 0.6, 6.5, 7.0, 0.4, ["One high-risk patient: Ciprofloxacin"], size=13, color=MUTED,
     align=PP_ALIGN.CENTER)
for i, (h, b) in enumerate([
        ("Strongest signal", "An earlier resistant result to the same or a related drug."),
        ("Next", "Recent antibiotics, earlier organisms and age. Klebsiella raises Nitrofurantoin resistance."),
        ("Leakage check", "The current organism never appears among the top features.")]):
    icon_card(s, 8.0, 1.5 + i * 1.8, 4.73, 1.62, i + 1, h, b, body_size=15)

# ------------------------------------------------------------------------------------------------ 15 fairness
fs = fair.groupby(["attribute", "group"]).auroc.mean()
groups = [("Female", ("sex", "Female")), ("Male", ("sex", "Male")), ("Age 18-44", ("age_band", "18-44")),
          ("Age 45-64", ("age_band", "45-64")), ("Age 65+", ("age_band", "65+"))]
s = new_slide("Fairness across sex and age",
              "We split the test set by sex and by age band. Mean AUROC is close between women and men, and a little "
              "lower for patients aged 65 and over. More important for patients, the share of recommendations that "
              "worked is similar in every group, between about 86 and 92 percent.")
text(s, 0.6, 1.45, 6.2, 0.45, ["Mean test AUROC (28 antibiotics)"], size=16, bold=True)
bar_chart(s, 0.6, 1.95, 6.2, 4.4, [g for g, _ in groups], [("AUROC", [fs[k] for _, k in groups])], [GREEN],
          fmt="0.000", vmin=0.5, vmax=0.8, point_colors=[GREEN, GREEN, LIGHT, LIGHT, LIGHT], label_size=14,
          gap=45, name="fairness chart")
text(s, 7.2, 1.45, 5.5, 0.45, ["Recommendations that worked, threshold 80%"], size=16, bold=True)
order = ["Female", "Male", "18-44", "45-64", "65+"]
piv = fair_rec.pivot(index="culture_description", columns="group", values="success_pct")
rows = [["Sample"] + order] + [[smp.title()] + [f"{piv.loc[smp, g]:.1f}%" for g in order]
                               for smp in ["URINE", "BLOOD", "RESPIRATORY"]]
table(s, rows, 7.2, 1.95, [1.55, 0.79, 0.79, 0.79, 0.79, 0.79], size=14, row_h=0.5, bold_first_col=True,
      name="fairness table")
card(s, 7.2, 4.25, 5.5, 2.1, name="fairness note")
text(s, 7.45, 4.4, 5.05, 1.85, [f"Gap between women and men: about {abs(fs[('sex', 'Male')] - fs[('sex', 'Female')]):.2f} AUROC.",
                                "Larger gaps only for drugs with small test groups, such as Penicillin and "
                                "Meropenem."], size=15)

# ------------------------------------------------------------------------------------------------ 16 dashboard
s = new_slide("The dashboard",
              "The Streamlit dashboard is the prototype a doctor would see. On the left you enter what is known when "
              "the sample is taken. The app shows the recommended drug, its WHO group and chance of working, the full "
              "list from narrow to broad, and the main reasons behind the choice. In this example the patient had "
              "earlier Nitrofurantoin resistance, so the system skips it and explains why. It is a research "
              "prototype, not a medical device.")
picture(s, FIG / "dashboard_patient.png", 0.6, 1.4, 7.2, 5.5, "Dashboard showing a recommendation for a urine sample")
for i, (h, b) in enumerate([("Input", "what is known when the sample is taken"),
                            ("Recommendation", "drug, WHO group, chance of working"),
                            ("Reasons", "main SHAP factors, and why a drug was skipped"),
                            ("Trends", "resistance by year and sample type")]):
    y = 1.5 + i * 1.12
    badge(s, 8.2, y + 0.08, i + 1)
    text(s, 8.85, y, 3.9, 1.0, [{"t": h, "bold": True, "size": 17}, b], size=15, space_after=1)
card(s, 8.2, 6.0, 4.53, 0.75, WARN_TINT, name="prototype note")
text(s, 8.4, 6.08, 4.2, 0.6, ["Research prototype, not a medical device."], size=15, anchor=MSO_ANCHOR.MIDDLE)

# ------------------------------------------------------------------------------------------------ 17 limits
s = new_slide("Limitations and future work",
              "We want to be clear about what this project does not show yet. The data come from one American hospital "
              "system, so an Egyptian hospital would need its own data. Success can only be checked when the lab "
              "tested the recommended drug. The candidate lists still need review by an infectious disease doctor. "
              "The next steps on the right address these points.")
card(s, 0.6, 1.5, 5.9, 5.3, WARN_TINT, name="limitations")
text(s, 0.85, 1.7, 5.4, 5.0, [{"t": "Limitations", "bold": True, "size": 20, "color": AWARE_COL["Watch"]}] +
     [{"t": b, "bullet": True} for b in [
         "One hospital system (Stanford, United States)",
         "Success is checkable only when the lab tested the drug",
         "One drug per patient; blood and lung infections often get two",
         "Candidate lists not yet reviewed by an infectious disease doctor",
         "Fixed history windows from the cleaned data",
         "Retrospective: compared with fixed rules, not with doctors"]], size=16, space_after=7)
card(s, 6.83, 1.5, 5.9, 5.3, name="future work")
text(s, 7.08, 1.7, 5.4, 5.0, [{"t": "Future work", "bold": True, "size": 20, "color": GREEN}] +
     [{"t": b, "bullet": True} for b in [
         "Rebuild features from the raw ARMD files and compare 30, 90 and 365-day history windows",
         "External validation on ARMD-MGB (Boston) and on Egyptian hospital data",
         "Clinical review of the lists; oral-only lists for outpatients; two-drug options",
         "A dashboard for the infection control team to follow resistance trends"]], size=16, space_after=7)

# ------------------------------------------------------------------------------------------------ 18 close
slide_no[0] += 1
s = prs.slides.add_slide(L_TITLE_ONLY)
s.background.fill.solid()
s.background.fill.fore_color.rgb = DARK
t = s.shapes.title
t.left, t.top, t.width, t.height = I(0.8), I(1.2), I(11.7), I(1.1)
t.text = "Thank you"
p = t.text_frame.paragraphs[0]
p.alignment = PP_ALIGN.LEFT
style_runs(p, 44, WHITE, bold=True)
text(s, 0.8, 2.3, 11, 0.6, ["Questions are welcome"], size=22, color=MINT)
for i, (big, lab) in enumerate([(f"{final.test_auroc.mean():.3f}", "mean test AUROC, 28 antibiotics"),
                                (f"{u[85]['success_%']:.1f}%", "urine recommendations that worked (85%)"),
                                (f"{u[85]['access_%']:.0f}%", "of them narrow WHO Access drugs")]):
    x = 0.8 + i * 4.0
    text(s, x, 3.9, 3.7, 1.0, [big], size=48, color=WHITE, bold=True, space_after=0)
    text(s, x, 4.9, 3.5, 0.8, [lab], size=16, color=MINT)
s.notes_slide.notes_text_frame.text = (
    "To sum up: using only information available when the culture is ordered, the models reach a mean test AUROC of "
    f"{final.test_auroc.mean():.3f} on later years, and the recommendation step picks a drug that worked in "
    f"{u[85]['success_%']:.1f}% of urine cases while keeping {u[85]['access_%']:.0f}% of choices narrow. Thank you.")

prs.save(OUT)
print("written", OUT, f"({len(prs.slides)} slides)")
