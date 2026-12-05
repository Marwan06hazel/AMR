"""Builds docs/AMR_Final_Report.pdf from the saved results. Run after the notebooks, report_figures.py and
dashboard screenshots.   python docs/build_report.py"""
import json
import sys
from pathlib import Path

import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Spacer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pdfstyle import BODY, GREEN, H1, INK, INK2, OK_BG, SMALL, Doc, ParagraphStyle, footer_factory  # noqa: E402

# ---- edit these two lines, then run the script again -------------------------------------------------------------
TEAM = "Team members: ____________________"
SUPERVISOR = "Supervisor: ____________________"
# -------------------------------------------------------------------------------------------------------------------

DOCS = Path(__file__).resolve().parent
ROOT = DOCS.parent
FIG, RFIG = DOCS / "figures", ROOT / "results" / "figures"
RES = ROOT / "results"
OUT = DOCS / "AMR_Final_Report.pdf"

comp = pd.read_csv(DOCS / "model_comparison.csv", index_col=0)
rv = pd.read_csv(DOCS / "random_vs_temporal.csv")
wins = pd.read_csv(DOCS / "model_wins.csv")
final = pd.read_csv(RES / "final_models.csv")
rec = pd.read_csv(RES / "recommendation_results.csv")
nitro = pd.read_csv(RES / "nitrofurantoin_escalation.csv")
fair = pd.read_csv(RES / "fairness_by_group.csv")
fair_rec = pd.read_csv(RES / "fairness_recommendation.csv")
shap_top = pd.read_csv(RES / "shap_top_features.csv")
ladders = json.load(open(RES / "ladders.json"))["ladders"]
by_sample = pd.read_csv(DOCS / "by_sample_type.csv")


def r(sample, strategy):
    return rec[(rec["sample"] == sample) & (rec.strategy == strategy)].iloc[0]


lr_rand = rv[(rv["mode"] == "empirical")].random.iloc[0]
lr_temp = rv[(rv["mode"] == "empirical")].temporal.iloc[0]
best_emp = comp.auroc_empirical.idxmax()
u80, u85, u90 = (r("URINE", f"model + ladder, threshold {t}%") for t in (80, 85, 90))
b80, p80 = r("BLOOD", "model + ladder, threshold 80%"), r("RESPIRATORY", "model + ladder, threshold 80%")
nit_ok = nitro[nitro.group.str.contains("OK")].iloc[0]
nit_esc = nitro[nitro.group.str.contains("escalate")].iloc[0]
fsum = fair.groupby(["attribute", "group"]).auroc.mean().round(3)

d = Doc()
title_style = ParagraphStyle("t", parent=H1, fontSize=26, leading=32, textColor=INK)

# ------------------------------------------------------------------ cover
d.space(5 * cm)
d.p("DEPI graduation project, Data Science track", ParagraphStyle("k", parent=BODY, textColor=GREEN,
                                                                  fontName="Helvetica-Bold"))
d.p("Early prediction of antibiotic resistance and narrow-spectrum antibiotic recommendation", title_style)
d.p("Final report", ParagraphStyle("s", parent=BODY, fontSize=13, leading=18, textColor=INK2))
d.space(1.5 * cm)
d.p(TEAM)
d.p(SUPERVISOR)
d.p("December 2026", SMALL)

# ------------------------------------------------------------------ abstract
d.h1("Abstract")
d.p("When a patient has a bacterial infection, the lab needs 2 to 3 days to report which antibiotics work, so the first "
    "antibiotic is chosen without that answer (empirical therapy). We built a machine learning system that, at the time "
    "the culture is ordered, predicts the probability of resistance to each of 28 antibiotics and recommends the "
    "narrowest antibiotic that is likely to work. We used the Stanford Antibiotic Resistance Microbiology Dataset "
    "(ARMD): 132,654 urine, blood and respiratory cultures from 66,847 adult patients, 2007 to 2024.")
d.p(f"We trained Logistic Regression, Decision Tree, Random Forest, XGBoost and LightGBM models for every antibiotic, "
    f"trained on 2007 to 2019, tuned on 2020 to 2021 and tested on 2022 to 2024. {best_emp} gave the best mean test "
    f"AUROC ({comp.auroc_empirical.max():.3f}) using only information known before the culture. The best model per "
    f"antibiotic, calibrated on the validation years, reached a mean test AUROC of {final.test_auroc.mean():.3f}.")
d.p(f"The recommendation step walks a narrow-to-broad list based on the WHO AWaRe classification and picks the first "
    f"drug whose calibrated chance of working reaches a threshold. On urine cultures from the test years, it chose a "
    f"drug that worked in {u85['success_%']:.1f}% of checkable cases at the 85% threshold while choosing WHO Access "
    f"(narrow) drugs {u85['access_%']:.0f}% of the time. Always giving Nitrofurantoin worked in "
    f"{r('URINE', 'always Nitrofurantoin')['success_%']:.1f}%, always Ciprofloxacin in "
    f"{r('URINE', 'always Ciprofloxacin')['success_%']:.1f}% and always Ceftriaxone in "
    f"{r('URINE', 'always Ceftriaxone')['success_%']:.1f}%. SHAP explanations, a fairness analysis by sex and age, and a "
    f"Streamlit dashboard complete the prototype.")

# ------------------------------------------------------------------ 1 intro
d.h1("1. Introduction")
d.h2("1.1 Problem")
d.p("Antimicrobial resistance (AMR) is listed by the WHO among the largest threats to global health. In hospitals, "
    "the first antibiotic is usually chosen before the culture and susceptibility result is available. If the "
    "bacteria are resistant to that drug, treatment is delayed. To avoid this, doctors often start with broad "
    "antibiotics, and overuse of broad antibiotics drives further resistance.")
d.h2("1.2 Objective")
d.bullets([
    "Predict, at the time the culture is ordered, the probability that the bacteria are resistant to each antibiotic.",
    "Recommend the narrowest antibiotic that is likely to work, not the strongest one.",
    "Explain each recommendation, check fairness across sex and age groups, and provide a dashboard.",
    "Validate on later years than the training data (temporal validation), because resistance changes over time.",
])
d.h2("1.3 Related work")
d.p("Reviews have collected dozens of machine learning studies on AMR prediction (36 studies in a 2024 review, "
    "29 in a review up to 2022). The best known is Kanjilal et al. (2020, Science Translational Medicine), who "
    "built a decision algorithm for uncomplicated urinary tract infections at Harvard and MIT. Compared with "
    "clinicians, it reduced second-line antibiotic use by 67% and reduced inappropriate antibiotic choices by 18%. The "
    "reviews point out that most studies are retrospective, preprocess data in different ways, and are rarely tested "
    "on other time periods or hospitals. This project uses a temporal split and an explicit leakage rule to address "
    "two of these gaps.")

# ------------------------------------------------------------------ 2 data
d.h1("2. Data")
d.h2("2.1 Source")
d.p("ARMD (Nateghi Haredasht et al., 2025, Scientific Data) contains de-identified microbiology cultures from "
    "Stanford Health Care with linked patient history. We used a cleaned, joined table with one row per culture: "
    "132,654 cultures, 66,847 patients, years 2007 to 2024, 132 columns.")
d.table([["Sample type", "Cultures", "Share"], ["Urine", "97,181", "73%"], ["Respiratory", "21,844", "16%"],
         ["Blood", "13,629", "10%"]], [6, 4, 4])
d.h2("2.2 Targets")
d.p("28 antibiotic columns, each 1 = resistant, 0 = susceptible, empty = not tested. The lab chooses which drugs to "
    "test based on the organism, so a culture has results for 11.75 of the 28 drugs on average. Each model is "
    "trained only on rows where its antibiotic was tested. Resistance ranges from 0.6% (Ertapenem) to 51% "
    "(Erythromycin), so the classes are imbalanced.")
d.fig(FIG / "resistance.png", 10, "Figure 1. Share of tested cultures that were resistant, per antibiotic.")
d.h2("2.3 Features")
d.p("The main (empirical) models use 99 features. The current culture's organism is not one of them, because the lab "
    "reports it about one day after the sample is taken.")
d.table([
    ["Group", "Examples", "Count"],
    ["Care context", "inpatient / outpatient, sample type, ward (ER, ICU, inpatient, outpatient), recent "
     "nursing home stay", "7"],
    ["Demographics", "age band, sex (man = 1, woman = 0), area deprivation index", "4"],
    ["Earlier antibiotics", "18 antibiotic classes, 9 subclasses, number of exposures, days since last", "29"],
    ["Earlier procedures", "urinary catheter, central line, dialysis, ventilation, surgery, IV nutrition", "7"],
    ["Earlier organisms", "16 organism groups found in earlier cultures, days since", "17"],
    ["Earlier resistance", "19 antibiotics with an earlier resistant result, count", "20"],
    ["Vitals and labs", "heart rate, temperature, blood pressure, WBC, creatinine, lactate and others", "15"],
], [3.6, 10.6, 2.4], bold_first_col=True)

# ------------------------------------------------------------------ 3 methods
d.h1("3. Methods")
d.fig(FIG / "pipeline_final.png", 16.5, "Figure 2. The complete system.")
d.h2("3.1 Leakage rule")
d.p("Every input must be known before the culture order time. Earlier antibiotics, earlier cultures and earlier "
    "resistance are counted only before the order date. The current organism is used only in a separate "
    "'organism known' scenario, reported as an upper bound.")
d.h2("3.2 Temporal split")
d.p("The team's first version split patients at random, which mixes all years into training and test. We replaced it "
    "with a split by year, so the test set is the future relative to training:")
d.table([["Set", "Years", "Cultures", "Used for"], ["Train", "2007 to 2019", "89,874", "fitting the models"],
         ["Validation", "2020 to 2021", "20,115", "choosing settings, the best model and calibration"],
         ["Test", "2022 to 2024", "22,665", "final numbers, used once"]], [2.6, 3.2, 2.6, 8.2], bold_first_col=True)
d.fig(FIG / "split.png", 15.5, "Figure 3. Left: the original random split. Right: the temporal split used here.")
d.h2("3.3 Models")
d.p("For each of the 28 antibiotics and each of two modes (empirical, organism known) we trained five model types. "
    "Settings were chosen by validation AUROC.")
d.table([
    ["Model", "Settings tried", "Imbalance handling"],
    ["Logistic Regression", "C in {0.1, 1}; scaled numbers", "none (threshold chosen later)"],
    ["Decision Tree", "depth {4, 6, 8, 12} x min leaf {50, 200}", "none"],
    ["Random Forest", "200 trees, depth {10, 16}, min leaf 20", "class_weight = balanced_subsample"],
    ["XGBoost", "300 trees, depth {4, 6}, learning rate 0.05", "scale_pos_weight = negatives / positives"],
    ["LightGBM", "300 trees, leaves {15, 63}, learning rate 0.05", "class_weight = balanced"],
], [3.6, 7, 6], bold_first_col=True)
d.p("Text columns are one-hot encoded and missing values were filled during cleaning ('time since' features use the "
    "maximum value to mean 'never').")
d.h2("3.4 Calibration")
d.p("Class weights change the scale of the predicted probabilities. Because the recommendation uses a probability "
    "cut-off, each final model is calibrated with isotonic regression on the validation years.")
d.h2("3.5 Recommendation algorithm")
d.p("For each sample type we start from a clinically ordered list of single antibiotics, narrow to broad, following "
    "the WHO AWaRe groups (Access, then Watch, then Reserve). A drug stays on the list only if (1) the lab tested it "
    "on at least 35% of training cultures of that sample type, so its prediction describes most patients and not a "
    "special subgroup, and (2) its model reaches a validation AUROC of at least 0.65. The algorithm returns the first "
    "drug on the list whose calibrated probability of working is at least the threshold (80%, 85% or 90%), or no "
    "recommendation.")
d.table([["Sample type", "Final candidate list (narrow to broad)"]] +
        [[k.title(), ", ".join(v)] for k, v in ladders.items()], [3, 13.6], bold_first_col=True)
d.code("""
def recommend(p_works, ladder, threshold=0.80):
    for ab in ladder:                      # narrow -> broad
        if p_works[ab] >= threshold:
            return ab
    return None                            # nothing safe enough: do not force a choice
""")
d.h2("3.6 Evaluation")
d.bullets([
    "Models: AUROC and PR-AUC on the test years (accuracy is misleading with imbalance).",
    "Recommendation: on test cultures, the share where the recommended drug was susceptible in the lab "
    "(only when the lab tested it), and the share of WHO Access drugs. Compared with always giving one fixed drug.",
    "Explainability: SHAP values for the main candidate drugs.",
    "Fairness: AUROC and recommendation success by sex and by age band (18-44, 45-64, 65+).",
])

# ------------------------------------------------------------------ 4 results
d.h1("4. Results")
d.h2("4.1 Model comparison (test years 2022 to 2024)")
rows = [["Model", "AUROC empirical", "AUROC organism", "PR-AUC empirical", "PR-AUC organism"]]
for name, row in comp.iterrows():
    rows.append([name, f"{row.auroc_empirical:.3f}", f"{row.auroc_organism:.3f}", f"{row.pr_auc_empirical:.3f}",
                 f"{row.pr_auc_organism:.3f}"])
best_row = list(comp.index).index(best_emp) + 1
d.table(rows, [4.2, 3.1, 3.1, 3.1, 3.1], bold_first_col=True, highlight_rows=[best_row])
d.p(f"Values are means over the 28 antibiotics. {best_emp} is best in the empirical mode. Boosting models are best "
    f"when the organism is known. All tree ensembles beat the two baselines. The best model was chosen per antibiotic "
    f"on validation AUROC: " + ", ".join(f"{m} {n}" for m, n in zip(wins.iloc[:, 0], wins.iloc[:, 1])) + ".")
d.fig(FIG / "model_comparison.png", 16, "Figure 4. Mean test AUROC and PR-AUC per model.")
d.h2("4.2 Random split versus temporal split")
d.p(f"With the original random split, Logistic Regression reached a mean test AUROC of {lr_rand:.3f}. With the "
    f"temporal split, the same model reaches {lr_temp:.3f}. The drop shows that a random split overestimates how "
    f"well a model will work on future patients, because resistance patterns change over time. This is why all "
    f"results in this report use the temporal split.")
d.fig(FIG / "random_vs_temporal.png", 12, "Figure 5. Logistic Regression test AUROC per antibiotic, random vs "
      "temporal split.")
d.h2("4.3 Final models per antibiotic")
d.fig(FIG / "final_models.png", 12.5, f"Figure 6. Test AUROC of the final calibrated model per antibiotic "
      f"(mean {final.test_auroc.mean():.3f}). Colour: WHO AWaRe group.")
d.p("Drugs that are mostly tested on one type of bacteria (Amikacin, Meropenem, Linezolid, Vancomycin) have high "
    "AUROC. The drugs most used for urinary infections (Nitrofurantoin, Trimethoprim/Sulfamethoxazole, "
    "Amoxicillin/Clavulanic acid) are harder to predict, at about 0.66 to 0.68.")
d.h2("4.4 Calibration")
brier_gain = (1 - final.brier_calibrated.mean() / final.brier_raw.mean()) * 100
d.p(f"Isotonic calibration lowered the mean Brier score by {brier_gain:.0f}% on the test years. After calibration, "
    f"the mean predicted resistance is close to the real rate for most antibiotics (for example Ciprofloxacin "
    f"{final.set_index('antibiotic').mean_pred_R['Ciprofloxacin']:.3f} predicted vs "
    f"{final.set_index('antibiotic').real_R['Ciprofloxacin']:.3f} observed).")
d.fig(RFIG / "calibration.png", 16.5, "Figure 7. Calibration curves before (orange) and after (blue) calibration.")

d.h1("5. Recommendation results")
d.fig(FIG / "recommendation_results.png", 16.5, "Figure 8. Share of checkable test cultures where the recommended "
      "drug worked in the lab, and the share of WHO Access drugs. Blue: our system. Grey: always one fixed drug.")
rows = [["Sample", "Strategy", "Worked (lab)", "Access", "Checkable", "Recommended"]]
hl = []
for _, x in rec.iterrows():
    if x.strategy.startswith("model"):
        hl.append(len(rows))
    rows.append([x["sample"].title(), x.strategy.replace("model + ladder", "System"), f"{x['success_%']:.1f}%",
                 f"{x['access_%']:.0f}%", f"{x['evaluable_%']:.0f}%", f"{x['recommended_%']:.0f}%"])
d.table(rows, [2.2, 5.8, 2.2, 1.7, 2.0, 2.7], highlight_rows=hl)
d.h2("5.1 Urine")
d.p(f"At the 80% threshold the system chose a drug that worked in {u80['success_%']:.1f}% of checkable cultures, "
    f"using Access drugs {u80['access_%']:.0f}% of the time. Every fixed Access rule worked less often (78.1%). At "
    f"85% it reached {u85['success_%']:.1f}%, above always-Ceftriaxone ({r('URINE', 'always Ceftriaxone')['success_%']:.1f}%), "
    f"a broader Watch drug, while still choosing Access drugs {u85['access_%']:.0f}% of the time. At 90% it reached "
    f"{u90['success_%']:.1f}%. Only always-Meropenem, a last-line carbapenem, did better, and using it for every "
    f"urinary infection is the overuse that stewardship tries to stop.")
d.p(f"The model also separates risk well for the first-line drug. When it judged Nitrofurantoin safe (at least 80%), "
    f"{nit_ok.lab_resistant_pct:.1f}% of those cultures were resistant. When it escalated to the next drug, "
    f"{nit_esc.lab_resistant_pct:.1f}% were resistant, more than twice as many.")
d.h2("5.2 Blood and respiratory")
d.p(f"For blood cultures the system worked in {b80['success_%']:.1f}% of checkable cases at 80%, above "
    f"always-Ceftriaxone ({r('BLOOD', 'always Ceftriaxone')['success_%']:.1f}%), mostly by choosing Ceftriaxone and "
    f"moving to Piperacillin/Tazobactam for high-risk patients. For respiratory cultures it reached "
    f"{p80['success_%']:.1f}%, above always-Levofloxacin ({r('RESPIRATORY', 'always Levofloxacin')['success_%']:.1f}%) "
    f"and always-Meropenem ({r('RESPIRATORY', 'always Meropenem')['success_%']:.1f}%). For these sample types no "
    f"Access drug passed the data rules, so all recommendations are Watch drugs, and only about half of the "
    f"recommendations could be checked against a lab result.")
d.box("Choosing the threshold",
      "80% gives the most narrow-drug choices, 90% the highest success. We suggest 85% as the default: for urine it "
      "beats always-Ceftriaxone while keeping 92% of recommendations in the Access group. The dashboard lets the user "
      "switch between the three.", bg=OK_BG, edge=GREEN)

# ------------------------------------------------------------------ 6 SHAP
d.h1("6. Explainability (SHAP)")
top3 = shap_top[shap_top["rank"] <= 3].groupby("antibiotic").feature.apply(lambda s: ", ".join(s))
d.table([["Antibiotic", "Three most important features"]] + [[a, f] for a, f in top3.items()], [5.4, 11.2],
        bold_first_col=True)
d.p("The strongest feature for most drugs is an earlier resistant result to the same drug or a related one, which "
    "matches clinical knowledge. Recent antibiotic exposure (days since last antibiotic), earlier organisms (for "
    "example Klebsiella raises Nitrofurantoin resistance, E. coli lowers it) and age follow. The current organism "
    "never appears, because it is not a feature, which is the leakage check the proposal planned.")
d.fig(RFIG / "shap_Nitrofurantoin.png", 12, "Figure 9. SHAP summary for Nitrofurantoin. Red = high feature value. "
      "Points to the right push the prediction towards resistance.")
d.fig(RFIG / "shap_Ciprofloxacin.png", 12, "Figure 10. SHAP summary for Ciprofloxacin.")
d.fig(RFIG / "shap_waterfall_cipro.png", 12, "Figure 11. SHAP waterfall: why one patient got a high predicted "
      "Ciprofloxacin resistance.")

# ------------------------------------------------------------------ 7 fairness
d.h1("7. Fairness")
d.table([["Group", "Mean test AUROC (28 antibiotics)"],
         ["Female", f"{fsum[('sex', 'Female')]:.3f}"], ["Male", f"{fsum[('sex', 'Male')]:.3f}"],
         ["Age 18-44", f"{fsum[('age_band', '18-44')]:.3f}"], ["Age 45-64", f"{fsum[('age_band', '45-64')]:.3f}"],
         ["Age 65+", f"{fsum[('age_band', '65+')]:.3f}"]], [6, 6], bold_first_col=True)
d.p("Average discrimination is similar between men and women (difference about 0.01) and slightly lower for "
    "patients aged 65 and over. Larger gaps appear for a few drugs with small test groups (for example Penicillin "
    "and Meropenem). What matters most for patients is the recommendation itself, and its success rate is similar "
    "across groups:")
fr = fair_rec.rename(columns={fair_rec.columns[1]: "group"})
d.table([["Sample", "Group", "Checkable", "Worked (lab)"]] +
        [[x.culture_description.title(), x.group, f"{x.evaluable:,}", f"{x.success_pct:.1f}%"]
         for x in fr.itertuples()], [3.5, 3.5, 3.5, 3.5])
d.fig(RFIG / "fairness_gaps.png", 11, "Figure 12. AUROC gap per antibiotic: male minus female, and 65+ minus 18-44.")

# ------------------------------------------------------------------ 8 dashboard
d.h1("8. Dashboard")
d.p("A Streamlit app (app/app.py) lets a user enter what is known when the sample is taken: sample type, age "
    "band, sex, care setting, earlier antibiotic classes, earlier resistant results, earlier organisms and "
    "procedures. It shows the recommendation with its WHO AWaRe group, the full narrow-to-broad list with each "
    "drug's chance of working, the main SHAP factors behind the recommendation and, if the first-line drug was "
    "skipped, why. A second tab shows resistance trends by year, and a third the model card and limitations. "
    "Every page states that it is a research prototype.")
d.fig(FIG / "dashboard_patient.png", 16, "Figure 13. Dashboard: recommendation for a urine sample with earlier "
      "Nitrofurantoin resistance.")
d.fig(FIG / "dashboard_stats.png", 16, "Figure 14. Dashboard: resistance trends.")

# ------------------------------------------------------------------ 9 discussion
d.h1("9. Discussion and limitations")
d.bullets([
    "All data come from one hospital system, Stanford Health Care in the United States. A hospital in Egypt has "
    "different resistance rates and would need retraining on local data. External validation on ARMD-MGB (Boston) "
    "was not done in this version.",
    "Success can be measured only when the lab tested the recommended drug (about 93% of urine cases, about half for "
    "blood and respiratory). The lab chooses what to test, which can bias both training and evaluation.",
    "The prototype recommends one drug. Empirical treatment of blood and lung infections often combines two drugs "
    "(for example adding Vancomycin for Gram-positive cover).",
    "The candidate lists follow WHO AWaRe and lab testing frequency, but an infectious disease doctor or pharmacist "
    "has not reviewed them. For example, Gentamicin is an Access drug but injectable, and at higher thresholds it is "
    "often recommended for urine cultures.",
    "Features were taken from a cleaned version of ARMD with fixed history windows. Comparing other windows (30, 90, "
    "365 days) requires rebuilding the table from the raw files.",
    "The study is retrospective. The evaluation compares with fixed rules, not with what doctors prescribed.",
])

d.h1("10. Conclusion and future work")
d.p(f"Using only information available before the culture order, the system predicts resistance for 28 antibiotics "
    f"with a mean test AUROC of {final.test_auroc.mean():.3f} on later years than it was trained on. Turned into a "
    f"narrow-to-broad recommendation, it chose a drug that worked more often than every fixed narrow-drug rule for "
    f"urine, and at the 85% threshold more often than always giving Ceftriaxone, while keeping most choices in the "
    f"WHO Access group. Temporal validation showed that a random split overestimates performance by about "
    f"{lr_rand - lr_temp:.2f} AUROC.")
d.h2("Future work")
d.bullets([
    "Rebuild the feature table from raw ARMD files and compare history windows of 30, 90 and 365 days.",
    "External validation on ARMD-MGB (PhysioNet) and, with the supervisor, on Egyptian hospital data.",
    "Review the candidate lists with an infectious disease specialist; add oral-only lists for outpatients and "
    "two-drug options for blood and lung infections.",
    "A hospital dashboard that tracks resistance trends for the infection control team.",
    "Apply the same pipeline to veterinary antibiotic resistance.",
])

d.h2("References")
for ref in [
    "Nateghi Haredasht F. et al. (2025). Antibiotic Resistance Microbiology Dataset (ARMD). Scientific Data 12:1299. "
    "doi:10.5061/dryad.jq2bvq8kp",
    "Wei Z., Kanjilal S. (2025). ARMD-MGB. PhysioNet. doi:10.13026/2r5k-b955",
    "Kanjilal S. et al. (2020). A decision algorithm to promote outpatient antimicrobial stewardship for "
    "uncomplicated UTI. Science Translational Medicine 12(568).",
    "Kherabi Y. et al. (2024). Machine learning to predict antimicrobial resistance: future applications in clinical "
    "practice? Infectious Diseases Now 54(3).",
    "Ardila C.M. et al. (2025). Machine learning for predicting AMR in critical and high-priority pathogens: a "
    "systematic review. PLOS One.",
    "World Health Organization. The WHO AWaRe (Access, Watch, Reserve) antibiotic book and classification.",
    "Lundberg S.M., Lee S.-I. (2017). A unified approach to interpreting model predictions. NeurIPS.",
]:
    d.p(ref, SMALL)

doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=2.2 * cm, rightMargin=2.2 * cm, topMargin=2 * cm,
                        bottomMargin=2 * cm, title="AMR prediction and recommendation: final report")
foot = footer_factory("AMR prediction and antibiotic recommendation: final report")
doc.build(d.story, onFirstPage=foot, onLaterPages=foot)
print("written", OUT)
