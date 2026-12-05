"""Builds docs/AMR_Project_Guide.pdf. Run make_figures.py first."""
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, Preformatted, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

DOCS = Path(__file__).resolve().parent
FIG = DOCS / "figures"
OUT = DOCS / "AMR_Project_Guide.pdf"

GREEN = colors.HexColor("#126b57")
BLUE = colors.HexColor("#257de0")
INK = colors.HexColor("#191919")
INK2 = colors.HexColor("#555555")
SOFT = colors.HexColor("#f3f6f5")
WARN_BG = colors.HexColor("#fff6e6")
WARN = colors.HexColor("#b26b00")
OK_BG = colors.HexColor("#eaf6ee")

ss = getSampleStyleSheet()
BODY = ParagraphStyle("body", parent=ss["Normal"], fontName="Helvetica", fontSize=10, leading=14.5, textColor=INK,
                      spaceAfter=6)
SMALL = ParagraphStyle("small", parent=BODY, fontSize=8.5, leading=11.5, textColor=INK2, spaceAfter=3)
CELL = ParagraphStyle("cell", parent=BODY, fontSize=8.6, leading=11.2, spaceAfter=0)
CELLB = ParagraphStyle("cellb", parent=CELL, fontName="Helvetica-Bold")
HEAD = ParagraphStyle("headcell", parent=CELL, fontName="Helvetica-Bold", textColor=colors.white)
H1 = ParagraphStyle("h1", parent=BODY, fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=GREEN,
                    spaceBefore=4, spaceAfter=10)
H2 = ParagraphStyle("h2", parent=BODY, fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=GREEN,
                    spaceBefore=10, spaceAfter=5)
H3 = ParagraphStyle("h3", parent=BODY, fontName="Helvetica-Bold", fontSize=10.5, leading=14, spaceBefore=6,
                    spaceAfter=3)
BUL = ParagraphStyle("bul", parent=BODY, leftIndent=14, bulletIndent=4, spaceAfter=3)
CODE = ParagraphStyle("code", parent=BODY, fontName="Courier", fontSize=7.9, leading=10, backColor=SOFT,
                      borderColor=colors.HexColor("#d9e2df"), borderWidth=0.6, borderPadding=6, leftIndent=6,
                      rightIndent=6, spaceBefore=4, spaceAfter=10)
CAP = ParagraphStyle("cap", parent=SMALL, alignment=TA_CENTER, spaceAfter=10)

story = []


def p(text, style=BODY):
    story.append(Paragraph(text, style))


def h1(text):
    story.append(PageBreak())
    story.append(Paragraph(text, H1))


def h2(text):
    story.append(Paragraph(text, H2))


def h3(text):
    story.append(Paragraph(text, H3))


def bullets(items):
    for it in items:
        story.append(Paragraph(it, BUL, bulletText="\u2022"))


def code(text):
    story.append(Preformatted(text.strip("\n"), CODE))


def fig(name, width_cm, caption, heading=None):
    img = Image(str(FIG / name))
    ratio = img.imageHeight / img.imageWidth
    img.drawWidth = width_cm * cm
    img.drawHeight = width_cm * cm * ratio
    parts = ([Paragraph(heading, H2)] if heading else []) + [img, Paragraph(caption, CAP)]
    story.append(KeepTogether(parts))


def box(title, text, bg=WARN_BG, edge=WARN):
    t = Table([[Paragraph(f"<b>{title}</b><br/>{text}", CELL)]], colWidths=[16.4 * cm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), bg), ("LINEBEFORE", (0, 0), (0, -1), 3, edge),
                           ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                           ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
    story.append(t)
    story.append(Spacer(1, 8))


def table(rows, widths, header=True, bold_first_col=False):
    data = []
    for r_i, row in enumerate(rows):
        out = []
        for c_i, cell in enumerate(row):
            if header and r_i == 0:
                out.append(Paragraph(str(cell), HEAD))
            elif bold_first_col and c_i == 0:
                out.append(Paragraph(str(cell), CELLB))
            else:
                out.append(Paragraph(str(cell), CELL))
        data.append(out)
    t = Table(data, colWidths=[w * cm for w in widths], repeatRows=1 if header else 0)
    style = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.4, colors.HexColor("#d9e2df")),
             ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
             ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5)]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), GREEN)]
    for i in range(1 if header else 0, len(rows)):
        if i % 2 == 0:
            style.append(("BACKGROUND", (0, i), (-1, i), SOFT))
    t.setStyle(TableStyle(style))
    story.append(t)
    story.append(Spacer(1, 8))


# ---------------------------------------------------------------- cover
story.append(Spacer(1, 6 * cm))
p("DEPI graduation project, Data Science track", ParagraphStyle("k", parent=BODY, textColor=GREEN,
                                                                 fontName="Helvetica-Bold"))
p("AMR prediction project:<br/>a beginner's guide", ParagraphStyle("t", parent=H1, fontSize=28, leading=34,
                                                                   textColor=INK))
p("What the project does, how the data and the code work, what the current results mean, "
  "what is wrong, and what to do next, step by step.", ParagraphStyle("s", parent=BODY, fontSize=12, leading=17,
                                                                      textColor=INK2))
story.append(Spacer(1, 1.2 * cm))
p("Based on the team's Drive folder (GP Codes, GP Dataset, GP Ideas) and the proposal AMR_Project_Final.pdf. "
  "Every number in this guide comes from running the team's code on the real data on 5 December 2026.", SMALL)

# ---------------------------------------------------------------- contents
h1("Contents")
toc = [
    ("1", "The project in plain words"),
    ("2", "Words you need to know"),
    ("3", "The data"),
    ("4", "How the code works, file by file"),
    ("5", "The results and how to read them"),
    ("6", "One patient through the system"),
    ("7", "Problems found"),
    ("8", "What has been set up on your computer"),
    ("9", "How to run everything yourself"),
    ("10", "Next steps, in order, with code"),
    ("11", "Questions to bring to the team and supervisor"),
    ("A", "Appendix: numbers for every antibiotic"),
]
table([["#", "Section"]] + [[a, b] for a, b in toc], [1.2, 15.2], bold_first_col=True)
p("If you only have 15 minutes, read sections 1, 6 and 7. They explain what the system is for, what it outputs "
  "today, and what has to change.", SMALL)

# ---------------------------------------------------------------- 1
h1("1. The project in plain words")
h2("The medical problem")
p("A patient comes to hospital with a bacterial infection, for example a urinary tract infection (UTI). The doctor "
  "takes a sample (urine, blood or a respiratory sample) and sends it to the lab. The lab grows the bacteria "
  "(this is the <b>culture</b>) and then tests which antibiotics kill it (this is the <b>susceptibility test</b>). "
  "The answer takes 2 to 3 days.")
p("The patient cannot wait 3 days, so the doctor picks an antibiotic by experience. This guess is called "
  "<b>empirical therapy</b>. If the bacteria turn out to be resistant to that antibiotic, the patient was treated "
  "with something that did not work. To be safe, doctors often pick a very strong (broad) antibiotic, and overusing "
  "strong antibiotics is one of the main reasons bacteria become resistant. The WHO calls this "
  "antimicrobial resistance (AMR).")
h2("What the system does")
p("At the moment the sample is taken, the system looks at what is already known about the patient: age, sex, "
  "which ward they are in, which antibiotics they took before, and what earlier cultures showed. For every antibiotic "
  "it outputs a probability: how likely is it that the bacteria will be resistant to this drug? Then it recommends "
  "the <b>narrowest</b> antibiotic that is still very likely to work (for example at least 80%), and explains why.")
p("In machine learning terms this is <b>supervised classification</b>. For each antibiotic, the model learns from "
  "past cultures where we already know the lab answer (resistant = 1, susceptible = 0).")
h2("Where the project is today")
fig("pipeline.png", 16.5, "Figure 1. The full system. The team has built steps 1 to 4. Steps 5 and 6 do not exist yet.")
p("The team has already done a lot. The data is cleaned into one table, there is shared helper code, two baseline "
  "models (Logistic Regression and Decision Tree) are trained for all 28 antibiotics, and an evaluation notebook "
  "compares them. What is missing is mostly what the proposal promised on top: the stronger models (XGBoost, "
  "LightGBM), the temporal validation, the recommendation logic, SHAP explanations, a fairness check and the "
  "dashboard.")

# ---------------------------------------------------------------- 2
h1("2. Words you need to know")
p("You will meet these words in the code, in the proposal and in questions from the examiners.")
gloss = [
    ["Word", "Plain meaning", "Where it appears"],
    ["Culture", "One sample sent to the lab and grown to find the bacteria. One row in our data.",
     "Each row of clean_full.csv"],
    ["Susceptible (S) / Resistant (R)", "S: the antibiotic kills the bacteria. R: it does not.",
     "Target columns: 0 = S, 1 = R"],
    ["Organism", "The species of bacteria that grew, e.g. E. coli. Known about 1 day after sampling.",
     "Column organism"],
    ["Empirical therapy", "Treatment chosen before the lab result exists.", "The whole point of the project"],
    ["Feature", "An input column the model uses, e.g. age or 'took a fluoroquinolone before'.",
     "info['features_empirical']"],
    ["Target / label", "The answer the model tries to predict. Here: R or S for one antibiotic.",
     "info['targets'], 28 columns"],
    ["Train / validation / test", "Train: the model learns from it. Validation: used to choose settings. "
     "Test: touched only at the end to report a fair score.", "Column split"],
    ["Hyperparameter", "A setting chosen by us, not learned, e.g. tree depth or C in logistic regression.",
     "C_GRID, DEPTHS, MIN_LEAF"],
    ["One-hot encoding", "Turning a text column into 0/1 columns, e.g. URINE / BLOOD / RESPIRATORY.",
     "build_preprocessor()"],
    ["Scaling", "Putting numbers on a similar range so logistic regression treats them fairly.",
     "StandardScaler"],
    ["Pipeline", "Preprocessing + model saved together, so new data goes through the same steps.",
     "sklearn Pipeline, .joblib files"],
    ["Probability", "The model's output between 0 and 1. Here: P(resistant).", "p_resistant column"],
    ["Threshold", "The cut-off that turns a probability into a yes/no, e.g. above 0.3 = resistant.",
     "best_threshold()"],
    ["Class imbalance", "One answer is much rarer than the other. Only 0.6% of Ertapenem tests are resistant.",
     "Section 3.5"],
    ["Accuracy", "% of correct answers. Misleading with imbalance: always saying 'S' is 99.4% accurate for "
     "Ertapenem and useless.", "test_accuracy"],
    ["Precision", "Of the cultures we flagged as resistant, how many really were.", "test_precision"],
    ["Recall", "Of the cultures that really were resistant, how many we caught.", "test_recall"],
    ["F1", "One number that balances precision and recall.", "test_f1"],
    ["AUROC", "Chance that the model scores a random resistant culture higher than a random susceptible one. "
     "0.5 = coin flip, 1.0 = perfect.", "Main metric. Section 5"],
    ["PR-AUC", "Like AUROC but focused on the rare class. Better for heavy imbalance.", "test_pr_auc"],
    ["Data leakage", "Using information the model would not have in real life at prediction time. It makes "
     "scores look better than they will be.", "Problem 3"],
    ["Temporal validation", "Train on older years, test on newer years. Shows if the model still works as "
     "bacteria change over time.", "Problem 2"],
    ["Calibration", "Making the probabilities honest: of all cases given 80%, about 80% should really work.",
     "Next step 5"],
    ["SHAP", "A method that shows how much each feature pushed one prediction up or down.", "Next step 6"],
    ["Spectrum (narrow / broad)", "A narrow antibiotic kills few bacteria types. A broad one kills many and "
     "drives more resistance.", "Recommendation logic"],
]
table(gloss, [3.6, 8.6, 4.2], bold_first_col=True)

# ---------------------------------------------------------------- 3
h1("3. The data")
h2("3.1 Where it comes from")
p("The data is ARMD (Antibiotic Resistance Microbiology Dataset) from Stanford Health Care, published by "
  "Nateghi Haredasht et al. in Scientific Data in 2025. The raw release is about 24 GB spread over many CSV files. "
  "The proposal (section 8) planned to use 7 of them and join them ourselves.")
p("The Drive folder already contains a cleaned, joined version: <b>clean_full.csv</b> (70 MB) and its description "
  "file <b>clean_info.json</b>. Someone in the team made this file, but the code that made it is not in the Drive "
  "folder. Problem 4 in section 7 explains why that matters.")
h2("3.2 What one row is")
p("One row = one culture (one sample sent to the lab). The file has <b>132,654 cultures</b> from "
  "<b>66,847 adult patients</b>, collected between 2007 and 2024, with 132 columns.")
table([
    ["Sample type (culture_description)", "Cultures", "Share"],
    ["URINE", "97,181", "73%"], ["RESPIRATORY", "21,844", "16%"], ["BLOOD", "13,629", "10%"],
], [7, 4, 4])
table([
    ["Most common organisms (current culture)", "Cultures"],
    ["Escherichia coli", "61,346"], ["Pseudomonas aeruginosa", "10,465"], ["Klebsiella pneumoniae", "10,369"],
    ["Enterococcus species", "9,462"], ["Staphylococcus aureus", "8,414"],
], [11, 4])
h2("3.3 The columns, group by group")
cols = [
    ["Group", "Columns", "What it means", "Used as"],
    ["IDs", "anon_id, order_proc_id_coded", "Patient ID and culture ID (anonymised)", "Not a feature"],
    ["Time and split", "year, split", "Year of the culture; train / val / test label", "Not a feature"],
    ["Targets (28)", "Amikacin ... Vancomycin", "Lab result: 1 = resistant, 0 = susceptible, empty = not tested",
     "What we predict"],
    ["Context", "ordering_mode, culture_description, hosp_ward_IP/OP/ER/ICU", "Inpatient or outpatient, sample "
     "type, which ward", "Feature"],
    ["Demographics", "age_num, gender, adi_score, adi_missing", "Age (middle of the age band), sex, area "
     "deprivation index (poverty of the neighbourhood)", "Feature"],
    ["Care home", "nursing_home_visit_culture", "Recent nursing home stay (known risk factor)", "Feature"],
    ["Past antibiotics", "prior_abx_* (18 classes), prior_abx_n, prior_abx_min_time", "Which antibiotic classes "
     "the patient took before this culture, how many, how recently", "Feature"],
    ["Past antibiotic subclasses", "sub_* (9)", "Finer groups, e.g. 3rd generation cephalosporin, carbapenem",
     "Feature"],
    ["Procedures", "proc_* (6), proc_min_time", "Urinary catheter, central line, dialysis, ventilation, "
     "surgery, IV nutrition", "Feature"],
    ["Past organisms", "prior_org_* (16), prior_org_min_days", "Which bacteria grew in this patient's "
     "earlier cultures", "Feature"],
    ["Past resistance", "past_R_* (19), past_R_n", "Earlier cultures that were resistant to this drug", "Feature"],
    ["Vitals and labs", "vit_median_* (5), lab_median_* (9), has_vitals, has_labs", "Heart rate, temperature, "
     "blood counts, kidney tests...", "Feature (extended set only)"],
    ["Organism", "organism", "Species grown in THIS culture", "Feature in 'organism' mode only"],
]
table(cols, [2.9, 4.6, 6.1, 2.8], bold_first_col=True)
p("<b>Core</b> feature set = 84 columns. <b>Extended</b> = core + vitals and labs = 99 columns. "
  "Missing values were already filled by the cleaning step, using the values stored in clean_info.json "
  "under 'fill' (for example, a missing age is filled with 59.5).", SMALL)
h2("3.4 Not every antibiotic is tested on every culture")
p("The lab does not test all 28 antibiotics on every sample. It chooses based on the bacteria that grew. "
  "On average a culture has results for <b>11.75 of the 28</b> antibiotics. Ciprofloxacin has results for "
  "110,564 cultures, Imipenem only for 12,074. The code handles this by training each antibiotic's model only on "
  "the rows where that antibiotic was tested (function get_xy). This is correct, but it has a side effect that "
  "becomes a serious problem later (section 6 and problem 5).")
h2("3.5 Class imbalance")
fig("resistance.png", 13.5, "Figure 2. Share of tested cultures that were resistant, per antibiotic.")
p("Resistance ranges from 0.6% (Ertapenem) to 51% (Erythromycin). For the rare ones, accuracy is meaningless. "
  "That is why the team reports AUROC and PR-AUC, which is the right choice.")

# ---------------------------------------------------------------- 4
h1("4. How the code works, file by file")
h2("4.1 Folder layout")
code(r"""
e:\Grad DEPI\
  AMR_Project_Final.pdf          the proposal
  README.md                      short setup notes
  requirements.txt               Python packages
  .venv\                         the Python environment (created for you)
  docs\                          this guide + the scripts that build it
  GP Codes\
    common.py                    shared helper functions (every notebook imports it)
    LogisticRegressionModel.ipynb
    DesicionTreeModel.ipynb
    Evaluation.ipynb
  GP Dataset\
    clean_full.csv               the cleaned data (132,654 rows)
    clean_info.json              lists of features, targets, fill values
    commonCode.ipynb             an older copy of common.py (not needed)
    results\                     created when you run the notebooks
    models\                      saved models, one file per antibiotic
  GP Ideas\
    Graduation Project Ideas.docx
""")
h2("4.2 common.py, the shared toolbox")
p("Every notebook starts with <font face='Courier'>from common import *</font>, so these functions are "
  "available everywhere.")
h3("Paths and constants")
code("""
RAW = Path(os.environ.get("AMR_DATA_DIR", Path(__file__).resolve().parent.parent / "GP Dataset"))
RESULTS = RAW / "results"      # csv outputs
MODELS  = RAW / "models"       # saved .joblib models
CAT = ["ordering_mode", "culture_description"]          # text columns -> one-hot
CONTINUOUS = ["age_num", "prior_abx_n", ...]            # number columns -> scaled
""")
p("RAW is the data folder. It used to point to a teammate's laptop; it now finds GP Dataset automatically.")
h3("load()")
p("Reads clean_full.csv and clean_info.json. It also divides the haemoglobin lab value by 1000 to fix its units.")
h3("get_features(info, mode, vitals_labs)")
p("Returns the list of input columns. mode='empirical' uses only what is known when the sample is taken. "
  "mode='organism' adds the organism column. vitals_labs=True adds the 15 vitals and lab columns.")
h3("get_xy(df, antibiotic, split, feats)")
code("""
rows = df[(df.split == split) & df[antibiotic].notna()]
return rows[feats], rows[antibiotic].astype(int)
""")
p("Picks the rows of one split (train, val or test) where this antibiotic was tested, and returns X (inputs) "
  "and y (0 or 1).")
h3("build_preprocessor(feats, scale)")
p("Builds a ColumnTransformer: text columns are one-hot encoded, number columns are scaled (for logistic "
  "regression) or left alone (for trees), and 0/1 columns pass through unchanged.")
h3("best_threshold(y, p)")
p("Tries every possible cut-off on the validation set and returns the one with the best F1. Used by the "
  "evaluation notebook to turn probabilities into yes/no.")
h3("collect_probs() and save_probs()")
p("Run a trained model on the val and test rows and store one line per culture: model, mode, antibiotic, split, "
  "culture ID, the true answer and the predicted probability. These files are what Evaluation.ipynb reads.")

h2("4.3 LogisticRegressionModel.ipynb")
p("<b>Logistic regression</b> gives each feature a weight (a coefficient), adds them up and squashes the sum into "
  "a probability between 0 and 1. A positive weight pushes towards 'resistant', a negative one towards "
  "'susceptible'. It is simple and easy to explain, so it is a good baseline.")
code("""
for mode, vitals_labs in [("empirical", True), ("organism", True)]:   # 2 scenarios
    feats = get_features(info, mode, vitals_labs)
    for ab in info["targets"]:                                         # 28 antibiotics
        Xtr, ytr = get_xy(df, ab, "train", feats)
        Xva, yva = get_xy(df, ab, "val", feats)
        for C in [0.1, 1.0]:                                           # 2 settings to try
            pipe = Pipeline([("prep", build_preprocessor(feats)),
                             ("model", LogisticRegression(C=C, max_iter=1000))]).fit(Xtr, ytr)
            auc = roc_auc_score(yva, pipe.predict_proba(Xva)[:, 1])
        # keep the C with the best validation AUROC
        # save: probabilities (val + test), the model file, the top 5 coefficients
""")
p("In total it trains 2 modes x 28 antibiotics x 2 values of C = 112 models and keeps 56 of them. "
  "C controls how much the model is allowed to trust the data (smaller C = simpler model).")
h2("4.4 DesicionTreeModel.ipynb")
p("A <b>decision tree</b> asks a chain of yes/no questions (\"took a fluoroquinolone before?\", \"inpatient?\") "
  "and ends in a leaf with a resistance rate. The notebook tries depth 4, 6, 8, 12 and minimum leaf size 50 or 200, "
  "and keeps the best by validation AUROC. The structure is the same as the logistic regression notebook.")
h2("4.5 Evaluation.ipynb")
bullets([
    "Reads every file that ends in <font face='Courier'>_probs.csv</font> in the results folder.",
    "For each model, mode and antibiotic: chooses the threshold on <b>validation</b>, then computes AUROC, PR-AUC, "
    "F1, precision, recall and accuracy on <b>test</b>.",
    "Writes final_results.csv (one row per model x mode x antibiotic), summary_by_model.csv (averages), "
    "best_models.csv (best model per antibiotic, chosen by validation AUROC) and organism_gain.csv.",
    "Draws two charts: mean AUROC per model and AUROC per antibiotic.",
])
box("Good practice the team already follows",
    "Patients are not shared between train and test, settings and thresholds are chosen on validation only, "
    "and the best model is picked by validation score, not by test score. Keep doing this in every new notebook.",
    bg=OK_BG, edge=GREEN)

# ---------------------------------------------------------------- 5
h1("5. The results and how to read them")
h2("5.1 Average over the 28 antibiotics (test set)")
table([
    ["Model", "Mode", "AUROC", "PR-AUC", "F1", "Precision", "Recall", "Accuracy"],
    ["Logistic Regression", "empirical", "0.753", "0.459", "0.481", "0.424", "0.584", "0.765"],
    ["Logistic Regression", "organism", "0.831", "0.584", "0.558", "0.527", "0.617", "0.826"],
    ["Decision Tree", "empirical", "0.737", "0.424", "0.472", "0.410", "0.586", "0.757"],
    ["Decision Tree", "organism", "0.816", "0.550", "", "", "", ""],
], [3.6, 2.2, 1.6, 1.6, 1.6, 1.9, 1.6, 2.0], bold_first_col=True)
p("Empty cells: not shown in the team's saved output. Running Evaluation.ipynb fills them in.", SMALL)
p("Logistic regression is slightly better than the decision tree in both modes. Knowing the organism adds about "
  "0.08 AUROC. The number that matters for the real use case is the <b>empirical</b> one, about 0.75, because the "
  "organism is not known when the doctor has to decide.")
h2("5.2 What an AUROC of 0.73 means")
fig("roc.png", 9.5, "Figure 3. ROC curve for Ciprofloxacin. Each point is one possible threshold.")
p("Take one culture that was resistant to Ciprofloxacin and one that was susceptible, at random. The empirical model "
  "gives the resistant one the higher score 73% of the time. The curve shows the trade-off: to catch 80% of the "
  "resistant cultures (y = 0.8), the model must also raise a false alarm on about half of the susceptible ones. "
  "That is useful information, but it is far from certain.")
fig("auroc.png", 14, "Figure 4. Test AUROC per antibiotic. Blue: without organism. Orange: with organism.",
    heading="5.3 Per antibiotic")
p("The empirical models are weakest on the drugs doctors use most for urine infections: "
  "Amoxicillin/Clavulanic Acid (0.640), Tetracycline (0.648), Trimethoprim/Sulfamethoxazole (0.653), "
  "Ampicillin (0.655) and Nitrofurantoin (0.665).")
p("Knowing the organism helps most for Nitrofurantoin (0.665 to 0.927), Ampicillin, Oxacillin and Ertapenem. For "
  "these drugs, resistance depends mostly on which species it is (for example, Proteus is naturally resistant to "
  "Nitrofurantoin). That is a good finding to explain in the report.")
p("The very high scores for Amikacin (0.953) and Meropenem (0.936) need care. Resistance to these is rare (5.5% and "
  "2.9%), and part of the score may come from the model guessing which kind of bacteria the lab tested, "
  "not from real patient risk. Section 6 shows why.")
h2("5.4 What the model learned")
p("The notebook saves the 5 largest coefficients for each antibiotic. For Ciprofloxacin (empirical):")
table([
    ["Feature", "Coefficient", "Meaning"],
    ["past_R_Ciprofloxacin", "+1.38", "An earlier culture resistant to Cipro makes resistance now much more likely. "
     "Makes medical sense."],
    ["past_R_Linezolid", "-0.65", "Lowers predicted resistance. Linezolid is tested on a different kind of bacteria, "
     "so this feature is a hint about the bacteria type."],
    ["ordering_mode_Unknown", "-0.61", "Missing ordering info. Probably a data quirk worth checking."],
    ["culture_description_BLOOD", "-0.51", "Blood cultures were less often Cipro-resistant."],
    ["past_R_Vancomycin", "-0.45", "Same as Linezolid: a hint about bacteria type."],
], [5.0, 2.0, 9.4], bold_first_col=True)
p("This is the kind of check SHAP will make easier later. The strongest feature is the one a doctor would expect, "
  "and the strange ones point to the testing pattern of the lab.")

# ---------------------------------------------------------------- 6
h1("6. One patient through the system")
p("To see what the system outputs today, I took one real culture from the test set and ran all 28 empirical "
  "logistic regression models on it.")
table([
    ["What the model sees", "Value"],
    ["Age band", "75-84 years"],
    ["Setting", "Outpatient, urine sample, not in ER/ICU, no nursing home"],
    ["Earlier antibiotics", "49 recorded exposures, including fluoroquinolones and beta-lactams"],
    ["Earlier cultures", "E. coli before; 9 earlier resistant results, including Ciprofloxacin"],
    ["What the lab found later (hidden from the model)", "Enterococcus species"],
], [6.5, 9.9], bold_first_col=True)
fig("example.png", 14, "Figure 5. The model's chance that each antibiotic works for this patient, with the lab "
    "result where the lab tested it.")
h2("What went right")
p("Ciprofloxacin got one of the lower scores (58%), and the lab confirmed resistance. The model used the earlier "
  "Cipro-resistant culture, as expected.")
h2("What went wrong")
bullets([
    "<b>Ampicillin</b> got 28% (\"probably will not work\") but the lab found it susceptible. Enterococcus is usually "
    "killed by Ampicillin, while E. coli often is not. Without the organism, the model cannot know which one this is.",
    "<b>The top of the list is Amikacin, Linezolid, Vancomycin, Ertapenem and Meropenem.</b> These are strong, mostly "
    "IV hospital drugs, several of them last-line. For an outpatient urine infection this is the opposite of what the "
    "project wants. Some of them (Amikacin alone) are not even a good treatment for Enterococcus.",
])
h2("Why this happens")
p("Each antibiotic's model only learned from cultures where the lab tested that antibiotic. The lab tests "
  "Vancomycin and Linezolid mainly on Gram-positive bacteria (Staphylococcus, Enterococcus), and Amikacin and "
  "Meropenem mainly on Gram-negative bacteria (E. coli, Klebsiella), where these drugs almost always work. So "
  "\"99%\" really means \"when the lab decided to test this drug, it worked 99% of the time\". It does not mean "
  "\"this drug will work for this patient\".")
box("The lesson for the project",
    "Sorting antibiotics by probability alone recommends the strongest drugs. The project needs a recommendation "
    "step that (1) only considers antibiotics that make sense for the sample type and setting, (2) orders them from "
    "narrow to broad, and (3) picks the first one above the cut-off. Next step 5 shows how.")

# ---------------------------------------------------------------- 7
h1("7. Problems found")
p("Each problem lists what it is, why it matters and how to fix it. They are ordered by how much they affect "
  "the final grade and the honesty of the results.")


def problem(num, title, what, why, fix, status):
    rows = [[Paragraph(f"<b>Problem {num}. {title}</b>", CELL), Paragraph(f"<b>{status}</b>", CELL)],
            [Paragraph(f"<b>What:</b> {what}", CELL), ""],
            [Paragraph(f"<b>Why it matters:</b> {why}", CELL), ""],
            [Paragraph(f"<b>Fix:</b> {fix}", CELL), ""]]
    t = Table(rows, colWidths=[13.6 * cm, 2.8 * cm])
    done = status.startswith("Fixed")
    t.setStyle(TableStyle([
        ("SPAN", (0, 1), (1, 1)), ("SPAN", (0, 2), (1, 2)), ("SPAN", (0, 3), (1, 3)),
        ("BACKGROUND", (0, 0), (-1, 0), OK_BG if done else WARN_BG),
        ("LINEBEFORE", (0, 0), (0, -1), 3, GREEN if done else WARN),
        ("BOX", (0, 0), (-1, -1), 0.4, colors.HexColor("#d9e2df")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4), ("LEFTPADDING", (0, 0), (-1, -1), 8)]))
    story.append(KeepTogether([t, Spacer(1, 9)]))


problem(1, "The code pointed to a teammate's laptop",
        "common.py had RAW = C:\\Users\\k\\Desktop\\DEPI GP\\AMR Dataset, so nothing ran on any other computer.",
        "Nobody else in the team could run the notebooks.",
        "Done. RAW now finds the GP Dataset folder next to GP Codes, or uses the AMR_DATA_DIR environment variable.",
        "Fixed")
problem(2, "The split is random, not by time",
        "The split column puts every year (2008 to 2023) into train, validation and test (figure 6). Patients are kept "
        "separate, which is good, but time is mixed.",
        "The proposal lists temporal validation as its first strength (section 7 of the proposal). With a random split "
        "the model sees 2023 data while training, so the test score does not show how it would do on next year's "
        "patients. Examiners can catch this.",
        "Make a new split by year: train up to 2019, validation 2020 to 2021, test 2022 to 2024. Re-run both baselines. "
        "Expect the scores to drop a little; that drop is a finding to report. Code in next step 2.",
        "Open")
fig("split.png", 16.5, "Figure 6. Left: the current random split. Right: the proposed temporal split.")
problem(3, "'Organism' mode breaks the proposal's own leakage rule",
        "Organism mode uses the species grown in the current culture. The lab reports that about one day after "
        "the sample is taken.",
        "The proposal (section 5) says every input must be known before the sample reaches the lab, and gives this "
        "exact example as forbidden. Presenting 0.831 as the main result would be leakage.",
        "Keep organism mode, but label it as a second scenario: 'what if a rapid test told us the organism'. Report "
        "the empirical numbers as the main result and use only empirical models in the dashboard.",
        "Open")
problem(4, "The data cleaning code is missing",
        "clean_full.csv arrived already cleaned and joined. The script that made it is not in the Drive folder.",
        "The faculty requires 'unprepared data', and the proposal plans weeks 5 to 9 for cleaning and feature "
        "building. Without the script you cannot show that work, reproduce the file, or prove that past_R_*, "
        "prior_abx_* and the vitals and labs were all measured before the culture (leakage check).",
        "Ask the teammate who built clean_full.csv for the code and put it in GP Codes (for example "
        "01_build_dataset.ipynb). Check every feature's time window against the ARMD README.",
        "Open")
problem(5, "No recommendation step, and the raw ranking favours strong drugs",
        "The code stops at probabilities. Section 6 shows that sorting by probability puts last-line IV drugs first.",
        "'Recommend the narrowest effective antibiotic' is the main idea of the project and is not built.",
        "Build a recommend() function: a candidate list per sample type, a narrow-to-broad order (for example "
        "using the WHO AWaRe groups Access / Watch / Reserve), calibrated probabilities and a cut-off. "
        "Code in next step 5.",
        "Open")
problem(6, "The scope differs from the proposal",
        "The proposal says urine samples only (and 5 to 10 antibiotics). The data and models use urine, blood and "
        "respiratory samples and 28 antibiotics.",
        "The report must describe what was really done. Mixing sample types also makes the recommendation harder, "
        "because each infection has different suitable drugs.",
        "Decide with the supervisor. Simplest path: keep all data for training, but build the recommendation and "
        "dashboard for urine first. Or filter to culture_description == 'URINE' everywhere.",
        "Decide")
problem(7, "Promised parts are not built yet",
        "XGBoost / LightGBM, class weights, calibration, SHAP, fairness analysis, dashboard, external validation.",
        "These are in the proposal timeline (weeks 10 to 14).",
        "Next steps 3 to 8.",
        "Open")
problem(8, "Evaluation reads every *_probs.csv file",
        "The team's last run read a stray file called logreg_test_probs.csv. The notebook also checks for a "
        "variable called RegressionResults that is defined nowhere.",
        "Old or test files get mixed into the final tables without warning.",
        "Delete old files in results before running Evaluation, or list the files to read by name. Remove the "
        "RegressionResults line.",
        "Open")
problem(9, "Smaller things to check",
        "(a) gender is coded 0/1 (96,102 vs 36,552 cultures); check in the README which value is female. "
        "(b) The models do not use class weights although the proposal says they will. "
        "(c) Missing 'time since' values are filled with large numbers like 5,547; confirm what they mean. "
        "(d) Haemoglobin is divided by 1000 in load(); confirm the unit. "
        "(e) commonCode.ipynb is an older copy of common.py; delete it to avoid confusion.",
        "Each one is a question an examiner could ask.",
        "Note the answers in the data dictionary (week 1 to 2 deliverable in the proposal).",
        "Check")

# ---------------------------------------------------------------- 8
h1("8. What has been set up on your computer")
table([
    ["Item", "Where", "What it is for"],
    ["Project files", r"e:\Grad DEPI\GP Codes, GP Dataset, GP Ideas", "Downloaded from the team's Drive folder"],
    ["Python environment", r"e:\Grad DEPI\.venv", "Private Python with every package the project needs, so "
     "it does not clash with other projects"],
    ["Package list", "requirements.txt", "pandas, scikit-learn, xgboost, lightgbm, shap, streamlit, duckdb, "
     "jupyter and others"],
    ["Jupyter kernel", "Name: AMR (.venv)", "Choose it in VS Code / Jupyter so notebooks use the environment"],
    ["Path fix", "GP Codes\\common.py", "Problem 1"],
    ["README", "README.md", "Short setup notes for the team"],
    ["This guide", r"docs\AMR_Project_Guide.pdf", "Built by docs\\make_figures.py and docs\\build_guide.py"],
], [3.3, 5.6, 7.5], bold_first_col=True)
box("Verified", "LogisticRegressionModel.ipynb was run from start to end on this computer. It reproduced the team's "
    "numbers exactly (mean test AUROC 0.753 empirical, 0.831 organism) and wrote results and 56 model files into "
    "GP Dataset\\results and GP Dataset\\models.", bg=OK_BG, edge=GREEN)

# ---------------------------------------------------------------- 9
h1("9. How to run everything yourself")
h3("Option A: VS Code (easiest)")
bullets([
    "Open the folder e:\\Grad DEPI in VS Code.",
    "Open GP Codes\\LogisticRegressionModel.ipynb.",
    "Top right, click the kernel name and choose <b>AMR (.venv)</b>.",
    "Click <b>Run All</b>. It takes a few minutes. Then do the same for DesicionTreeModel.ipynb, then "
    "Evaluation.ipynb.",
])
h3("Option B: terminal")
code(r"""
cd "e:\Grad DEPI"
.\.venv\Scripts\Activate.ps1          # turn on the environment
cd "GP Codes"
jupyter lab                            # opens Jupyter in the browser
""")
h3("If you ever need to rebuild the environment")
code(r"""
cd "e:\Grad DEPI"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m ipykernel install --user --name amr --display-name "AMR (.venv)"
""")
h3("Common errors")
table([
    ["Error", "Cause", "Fix"],
    ["ModuleNotFoundError: No module named 'sklearn'", "Wrong kernel", "Pick AMR (.venv) as the kernel"],
    ["ModuleNotFoundError: No module named 'common'", "Notebook not run from GP Codes", "Open the notebook from "
     "inside GP Codes"],
    ["FileNotFoundError: clean_full.csv", "Data not in GP Dataset", "Put it there, or set AMR_DATA_DIR"],
    ["Activate.ps1 cannot be loaded", "PowerShell script policy", "Run: Set-ExecutionPolicy -Scope CurrentUser "
     "RemoteSigned"],
], [5.6, 4.2, 6.6])

# ---------------------------------------------------------------- 10
h1("10. Next steps, in order, with code")
p("The order matters: fix the split before adding models, so every model is compared on the same test set.")

h2("Step 1. Talk to the team (this week)")
bullets([
    "Get the code that built clean_full.csv (problem 4).",
    "Agree on scope: urine only or all sample types (problem 6).",
    "Agree who does which of the steps below.",
])

h2("Step 2. Temporal split")
p("Add this function to common.py and call it right after load() in every notebook. Keep the old split in "
  "another column so you can compare.")
code("""
def temporal_split(df, train_until=2019, val_until=2021):
    df = df.copy()
    df["split_random"] = df["split"]
    df["split"] = np.select([df.year <= train_until, df.year <= val_until],
                            ["train", "val"], default="test")
    return df

# in each notebook:
df, info = load()
df = temporal_split(df)
""")
p("A patient can now have older cultures in train and newer ones in test. That is realistic: a hospital model "
  "is trained on past patients and used on the same patients later. Write this choice in the report.", SMALL)

h2("Step 3. XGBoost / LightGBM notebook")
p("Copy LogisticRegressionModel.ipynb to XGBoostModel.ipynb and change only the model part. Trees do not need "
  "scaling. scale_pos_weight handles the imbalance.")
code("""
from xgboost import XGBClassifier
MODEL_NAME = "xgb"
...
neg, pos = (ytr == 0).sum(), (ytr == 1).sum()
pipe = Pipeline([("prep", build_preprocessor(feats, scale=False)),
                 ("model", XGBClassifier(n_estimators=400, max_depth=depth, learning_rate=0.05,
                                         subsample=0.8, colsample_bytree=0.8,
                                         scale_pos_weight=neg / pos, eval_metric="auc",
                                         n_jobs=-1))]).fit(Xtr, ytr)
""")
p("Try max_depth in [4, 6] first. Save with MODEL_NAME = 'xgb' and Evaluation.ipynb will include it automatically. "
  "Also add class_weight='balanced' as an option in the logistic regression notebook. A quick test of exactly "
  "this code for Ciprofloxacin, on the temporal split, gave test AUROC 0.738.")

h2("Step 4. Leakage audit")
p("For every feature group in section 3.3, write one line in a table: when is it measured, and is it before the "
  "culture order time? Use the ARMD README and the cleaning code. This table goes straight into the report.")

h2("Step 5. Calibration and the recommendation function")
p("First make the probabilities honest with CalibratedClassifierCV (fit on validation data), then rank:")
code("""
from sklearn.calibration import CalibratedClassifierCV
from sklearn.frozen import FrozenEstimator          # keeps the trained model as it is
cal = CalibratedClassifierCV(FrozenEstimator(pipe), method="isotonic").fit(Xva, yva)

# Candidate drugs per sample type, ordered from narrow to broad.
# Agree this list with your supervisor or a pharmacist; WHO AWaRe groups are a good base
# (e.g. Access: Nitrofurantoin, Cefazolin, TMP/SMX, Ampicillin, Gentamicin;
#       Watch: Ciprofloxacin, Ceftriaxone, Piperacillin/Tazobactam, Meropenem, Vancomycin;
#       Reserve: Linezolid).
LADDER = {
    "URINE": ["Nitrofurantoin", "Trimethoprim/Sulfamethoxazole", "Cefazolin",
              "Amoxicillin/Clavulanic Acid", "Ciprofloxacin", "Ceftriaxone",
              "Piperacillin/Tazobactam", "Meropenem"],
}

def recommend(patient_row, sample_type, models, cutoff=0.80):
    ranked = []
    for ab in LADDER[sample_type]:
        p_works = 1 - models[ab].predict_proba(patient_row)[0, 1]
        ranked.append((ab, p_works))
    for ab, p_works in ranked:            # first drug on the ladder above the cut-off
        if p_works >= cutoff:
            return ab, ranked
    return None, ranked                   # nothing safe enough: tell the doctor
""")
p("Then measure it on the test set: how often did the recommended drug really work (lab = susceptible), and how often "
  "was it an Access drug? Compare with 'what if we always gave Ciprofloxacin' or 'always Ceftriaxone'. That "
  "comparison is the headline result of the project, like the Kanjilal et al. 2020 study in the proposal.")

h2("Step 6. SHAP explanations")
code("""
import shap
prep, model = pipe.named_steps["prep"], pipe.named_steps["model"]
X_test = prep.transform(Xte)
names = [n.split("__", 1)[1] for n in prep.get_feature_names_out()]
explainer = shap.TreeExplainer(model)                    # for XGBoost / LightGBM
sv = explainer(X_test)
shap.summary_plot(sv, X_test, feature_names=names)        # global: which features matter
shap.plots.waterfall(sv[0])                               # one patient: why this prediction
""")
p("For logistic regression use shap.LinearExplainer(model, X_train) instead.", SMALL)

h2("Step 7. Fairness")
code("""
test = df.loc[Xte.index]
test["p"] = pipe.predict_proba(Xte)[:, 1]
test["age_band"] = pd.cut(test.age_num, [0, 45, 65, 120], labels=["18-44", "45-64", "65+"])
for col in ["gender", "age_band"]:
    print(test.groupby(col, observed=True)
              .apply(lambda g: roc_auc_score(g[ab], g.p), include_groups=False))
""")

h2("Step 8. Streamlit dashboard")
code("""
# app.py   run with: streamlit run app.py
import streamlit as st, joblib, pandas as pd
st.title("Antibiotic recommendation (research prototype)")
age = st.selectbox("Age band", list(info["age_map"]))
sample = st.selectbox("Sample type", ["URINE", "BLOOD", "RESPIRATORY"])
prior_fq = st.checkbox("Took a fluoroquinolone before")
# ... build one row with all features, using info["fill"] for anything not asked
best, ranked = recommend(row, sample, models)
st.subheader(f"Suggested: {best}")
st.table(pd.DataFrame(ranked, columns=["Antibiotic", "P(works)"]))
""")
h2("Step 9. External validation (optional)")
p("Request access to ARMD-MGB on PhysioNet now, because approval takes time. If it arrives, run the saved models on "
  "it unchanged and report the scores. If it does not, list it as future work, as the proposal already allows.")

story.append(PageBreak())
h2("Suggested timeline")
table([
    ["Week", "Work", "Output"],
    ["1", "Steps 1 and 2: team meeting, cleaning code, temporal split, re-run baselines", "New baseline table"],
    ["2", "Step 3 and 4: XGBoost / LightGBM, leakage audit", "Model comparison, leakage table"],
    ["3", "Step 5: calibration and recommend(), evaluate against simple rules", "Main result of the project"],
    ["4", "Steps 6 and 7: SHAP and fairness", "Figures for the report"],
    ["5", "Step 8: dashboard, deploy to Streamlit Cloud", "Working demo"],
    ["6+", "Report, slides, clean GitHub repo", "Final deliverables"],
], [1.4, 10.4, 4.6], bold_first_col=True)

# ---------------------------------------------------------------- 11
story.append(Spacer(1, 10))
story.append(Paragraph("11. Questions to bring to the team and supervisor", H1))
bullets([
    "Who built clean_full.csv, and where is the code? Which raw ARMD files did it use?",
    "Is every feature measured before the culture order time? How were the time windows chosen?",
    "Urine only, or all three sample types?",
    "Which antibiotics should be candidates for each sample type, and in what narrow-to-broad order?",
    "What cut-off should count as 'likely to work': 80%, 85%, 90%?",
    "In gender, which value means female?",
    "Do we want external validation on ARMD-MGB? Who submits the PhysioNet request?",
    "Who owns each next step, and what is the deadline?",
])

# ---------------------------------------------------------------- appendix
h1("Appendix: numbers for every antibiotic")
per = pd.read_csv(DOCS / "per_antibiotic.csv", index_col=0).sort_values("n_tested", ascending=False)
rows = [["Antibiotic", "Cultures tested", "% resistant", "AUROC empirical", "AUROC organism"]]
for ab, r in per.iterrows():
    rows.append([ab, f"{int(r.n_tested):,}", f"{r.resistant_pct:.1f}", f"{r.empirical:.3f}", f"{r.organism:.3f}"])
table(rows, [5.6, 2.8, 2.4, 2.8, 2.8], bold_first_col=True)
p("AUROC values are for logistic regression on the test set of the current random split.", SMALL)
refs = [Paragraph("References", H2)]
for ref in [
    "Nateghi Haredasht F. et al. (2025). Antibiotic Resistance Microbiology Dataset (ARMD). Scientific Data 12:1299. "
    "doi:10.5061/dryad.jq2bvq8kp",
    "Wei Z., Kanjilal S. (2025). ARMD-MGB. PhysioNet. doi:10.13026/2r5k-b955",
    "Kanjilal S. et al. (2020). A decision algorithm to promote outpatient antimicrobial stewardship for "
    "uncomplicated UTI. Science Translational Medicine 12(568).",
    "World Health Organization. AWaRe classification of antibiotics (Access, Watch, Reserve).",
]:
    refs.append(Paragraph(ref, SMALL))
story.append(KeepTogether(refs))


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(INK2)
    if doc.page > 1:
        canvas.drawString(2 * cm, 1.2 * cm, "AMR prediction project: beginner's guide")
        canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, str(doc.page))
    canvas.setFillColor(GREEN)
    canvas.rect(A4[0] - 1.1 * cm, 2 * cm, 0.18 * cm, A4[1] - 4 * cm, stroke=0, fill=1)
    canvas.restoreState()


doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=2.2 * cm, rightMargin=2.2 * cm, topMargin=2 * cm,
                        bottomMargin=2 * cm, title="AMR prediction project: beginner's guide",
                        author="DEPI graduation team")
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print("written", OUT)
