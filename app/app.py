"""AMR early prediction & antibiotic recommendation: research prototype dashboard.
Run locally:  streamlit run app/app.py"""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import streamlit as st

ASSETS = Path(__file__).resolve().parent / "assets"
st.set_page_config(page_title="AMR antibiotic recommendation (prototype)", layout="wide")


@st.cache_resource
def load_assets():
    meta = json.load(open(ASSETS / "meta.json"))
    models = {ab: joblib.load(ASSETS / "models" / f"{ab.replace('/', '_').replace(' ', '_')}.joblib")
              for ab in meta["targets"]}
    return meta, models


@st.cache_data
def load_tables():
    return (pd.read_csv(ASSETS / "final_models.csv"), pd.read_csv(ASSETS / "resistance_by_year.csv"),
            pd.read_csv(ASSETS / "recommendation_results.csv"))


META, MODELS = load_assets()
FINAL, STATS, REC = load_tables()
FEATS, FILL, AWARE, LADDERS = META["features"], META["fill"], META["aware"], META["ladders"]


def options(prefix):
    summary = {"n", "min_time", "min_days"}
    return [f[len(prefix):] for f in FEATS if f.startswith(prefix) and f[len(prefix):] not in summary]


def pretty(feature):
    rules = [("past_R_", "Earlier culture resistant to "), ("prior_abx_", "Earlier antibiotic class: "),
             ("prior_org_", "Earlier culture grew "), ("proc_", "Earlier procedure: "),
             ("sub_", "Earlier antibiotic subclass: "), ("hosp_ward_", "Ward: "),
             ("culture_description_", "Sample: "), ("ordering_mode_", "Ordered as: "),
             ("vit_median_", "Vital sign: "), ("lab_median_", "Lab value: ")]
    special = {"age_num": "Age", "gender": "Sex = male", "nursing_home_visit_culture": "Recent nursing home stay",
               "prior_abx_n": "Number of earlier antibiotic exposures", "past_R_n": "Number of earlier resistant results",
               "prior_abx_min_time": "Time since last antibiotic", "proc_min_time": "Time since last procedure",
               "prior_org_min_days": "Days since last positive culture", "adi_score": "Area deprivation index",
               "adi_missing": "Area deprivation index unknown", "has_vitals": "Vitals recorded",
               "has_labs": "Labs recorded"}
    if feature in special:
        return special[feature]
    for p, label in rules:
        if feature.startswith(p):
            return label + feature[len(p):].replace("_", " ")
    return feature.replace("_", " ")


def describe(feature, row):
    """Plain-language description of one feature with this patient's value."""
    raw = row.iloc[0]
    if feature == "gender":
        return f"Sex: {'male' if raw['gender'] == 1 else 'female'}"
    if feature == "age_num":
        return f"Age about {raw['age_num']:.0f}"
    for col in ["culture_description", "ordering_mode"]:
        if feature.startswith(col + "_"):
            level = feature[len(col) + 1:]
            label = "Sample" if col == "culture_description" else "Ordered as"
            return f"{label}: {level.lower()}" if raw[col] == level else f"{label}: not {level.lower()}"
    if feature in ("prior_abx_min_time", "proc_min_time", "prior_org_min_days"):
        if raw[feature] >= FILL[feature]:
            return pretty(feature) + ": none on record"
        return f"{pretty(feature)}: {raw[feature]:.0f} days"
    if feature in ("prior_abx_n", "past_R_n", "adi_score"):
        return f"{pretty(feature)}: {raw[feature]:.0f}"
    if feature in raw.index and set(np.unique([raw[feature]])) <= {0.0, 1.0}:
        return f"{pretty(feature)} = {'yes' if raw[feature] == 1 else 'no'}"
    return pretty(feature)


def explain(ab, row, top=5):
    """Top factors behind the predicted resistance for one patient (SHAP for trees, linear SHAP for LR)."""
    pipe = MODELS[ab].estimator.estimator
    prep, model = pipe.named_steps["prep"], pipe.named_steps["model"]
    x = prep.transform(row)
    names = [n.split("__", 1)[1] for n in prep.get_feature_names_out()]
    if hasattr(model, "coef_"):
        contrib = model.coef_[0] * (x[0] - np.array(META["lr_means"][ab]))
    else:
        import shap
        sv = shap.TreeExplainer(model)(x)
        vals = sv.values[0]
        contrib = vals[:, 1] if vals.ndim == 2 else vals
    s = pd.Series(contrib, index=names)
    s = s[s.abs() > 1e-6]
    s = s.reindex(s.abs().sort_values(ascending=False).index).head(top)
    s.index = [describe(f, row) for f in s.index]
    return s


st.title("Antibiotic resistance prediction and recommendation")
st.warning("Research prototype from a graduation project, trained on Stanford ARMD data (2007-2024). "
           "It is not a medical device and must not be used for real treatment decisions.")

tab_patient, tab_stats, tab_model = st.tabs(["Patient", "Resistance statistics", "About the model"])

# ?example=1 in the URL pre-fills a demo patient (for presentations)
EX = st.query_params.get("example") == "1"
AGES = list(META["age_map"])

with st.sidebar:
    st.header("Information known when the sample is taken")
    sample = st.selectbox("Sample type", ["URINE", "BLOOD", "RESPIRATORY"])
    age_band = st.selectbox("Age band", AGES, index=AGES.index("75-84 years") if EX else 4)
    sex = st.radio("Sex", ["Female", "Male"], horizontal=True)
    mode = st.selectbox("Ordered as", ["Outpatient", "Inpatient", "Unknown"])
    wards = st.multiselect("Ward", ["ER", "ICU", "IP", "OP"], help="ER = emergency, IP = inpatient ward, "
                                                                   "OP = outpatient clinic")
    nursing = st.checkbox("Recent nursing home stay")
    abx = st.multiselect("Antibiotic classes taken before", options("prior_abx_"),
                         default=["Fluoroquinolone", "Beta_Lactam"] if EX else [])
    abx_n = st.number_input("Number of earlier antibiotic orders", 0, 300, len(abx)) if abx else 0
    abx_days = st.number_input("Days since the last antibiotic (0 = unknown)", 0, 5000, 30 if EX else 0) if abx else 0
    past_r = st.multiselect("Earlier cultures were RESISTANT to", options("past_R_"),
                            default=["Nitrofurantoin", "Ciprofloxacin"] if EX else [])
    orgs = st.multiselect("Earlier cultures grew", options("prior_org_"), default=["Escherichia"] if EX else [])
    org_days = st.number_input("Days since that culture (0 = unknown)", 0, 5000, 0) if orgs else 0
    procs = st.multiselect("Earlier procedures", options("proc_"))
    threshold = st.select_slider("Required chance the drug works", [0.80, 0.85, 0.90], value=0.80,
                                 format_func=lambda v: f"{int(v * 100)}%")

row = {f: FILL.get(f, 0.0) for f in FEATS}
row.update({"culture_description": sample, "ordering_mode": mode, "age_num": META["age_map"][age_band],
            "gender": 1.0 if sex == "Male" else 0.0, "nursing_home_visit_culture": float(nursing),
            "has_vitals": 0.0, "has_labs": 0.0, "adi_missing": 1.0})
for w in wards:
    row[f"hosp_ward_{w}"] = 1.0
for a in abx:
    row[f"prior_abx_{a}"] = 1.0
TYPICAL = META["typical_days"]
row["prior_abx_n"] = float(abx_n)
if abx:
    row["prior_abx_min_time"] = float(abx_days or TYPICAL["prior_abx_min_time"])
for a in past_r:
    row[f"past_R_{a}"] = 1.0
row["past_R_n"] = float(len(past_r))
for o in orgs:
    row[f"prior_org_{o}"] = 1.0
if orgs:
    row["prior_org_min_days"] = float(org_days or TYPICAL["prior_org_min_days"])
for p in procs:
    row[f"proc_{p}"] = 1.0
if procs:
    row["proc_min_time"] = TYPICAL["proc_min_time"]
X = pd.DataFrame([row])[FEATS]

p_works = {ab: float(1 - m.predict_proba(X)[0, 1]) for ab, m in MODELS.items()}
ladder = LADDERS[sample]
choice = next((ab for ab in ladder if p_works[ab] >= threshold), None)

with tab_patient:
    left, right = st.columns([1, 1])
    with left:
        st.subheader("Recommendation")
        if choice:
            st.success(f"**{choice}**  \nWHO AWaRe group: **{AWARE[choice]}**  \n"
                       f"Predicted chance it works: **{p_works[choice]:.0%}**")
        else:
            st.error(f"No drug on the {sample.lower()} list reaches {threshold:.0%}. Do not force a choice: "
                     "consider specialist advice and wait for the culture result.")
        st.caption("Rule: go down the list from narrow to broad and stop at the first drug whose predicted chance "
                   "of working reaches the chosen level.")
        table = pd.DataFrame({"Step": range(1, len(ladder) + 1), "Antibiotic": ladder,
                              "AWaRe": [AWARE[a] for a in ladder],
                              "Chance it works": [f"{p_works[a]:.0%}" for a in ladder],
                              "Meets level": ["yes" if p_works[a] >= threshold else "no" for a in ladder]})
        st.dataframe(table, hide_index=True, width="stretch")
    with right:
        target = choice or ladder[0]
        st.subheader(f"Why: main factors for {target}")
        factors = explain(target, X)
        if factors.empty:
            st.write("No patient-specific factor stands out; the prediction is close to the average for this "
                     "sample type.")
        for f, v in factors.items():
            arrow = "raises" if v > 0 else "lowers"
            st.write(f"- {f}, which **{arrow}** the chance of resistance")
        if choice and ladder.index(choice) > 0:
            first = ladder[0]
            st.markdown(f"**Why not {first}?** Predicted chance it works is {p_works[first]:.0%}, below "
                        f"{threshold:.0%}.")
            for f, v in explain(first, X, 3).items():
                st.write(f"- {f}, which **{'raises' if v > 0 else 'lowers'}** the chance of resistance")
    with st.expander("All 28 antibiotics (read with care)"):
        st.caption("Each model learned only from cultures where the lab tested that drug. Drugs the lab tests on a "
                   "special group (for example Vancomycin on Gram-positive bacteria) can look better than they are. "
                   "That is why only the list above is used for the recommendation.")
        allt = pd.DataFrame({"Antibiotic": list(p_works), "AWaRe": [AWARE[a] for a in p_works],
                             "Chance it works": list(p_works.values())}).sort_values("Chance it works",
                                                                                      ascending=False)
        allt["Chance it works"] = allt["Chance it works"].map(lambda v: f"{v:.0%}")
        st.dataframe(allt, hide_index=True, width="stretch")

with tab_stats:
    st.subheader("Share of tested cultures that were resistant, by year")
    c1, c2 = st.columns(2)
    s_type = c1.selectbox("Sample type ", ["URINE", "BLOOD", "RESPIRATORY"])
    drugs = sorted(STATS[STATS["sample"] == s_type].antibiotic.unique())
    pick = c2.multiselect("Antibiotics", drugs, default=[d for d in ["Ciprofloxacin", "Ceftriaxone",
                                                                     "Trimethoprim/Sulfamethoxazole"] if d in drugs])
    view = STATS[(STATS["sample"] == s_type) & STATS.antibiotic.isin(pick)]
    st.line_chart(view.assign(year=view.year.astype(str)).pivot(index="year", columns="antibiotic",
                                                                values="resistant_pct"),
                  y_label="% resistant", x_label="year")
    st.caption("Only years with at least 100 tested cultures are shown.")

with tab_model:
    st.subheader("Final model per antibiotic")
    st.write(f"Chosen on validation AUROC (2020-2021), calibrated, and scored on the test years "
             f"{META['test_years']}.")
    st.dataframe(FINAL[["antibiotic", "model", "aware", "val_auroc", "test_auroc", "n_test"]],
                 hide_index=True, width="stretch")
    st.subheader("Recommendation results on the test years")
    st.dataframe(REC.drop(columns=["most_common"]), hide_index=True, width="stretch")
    st.subheader("Limitations")
    st.markdown("- Trained on one US hospital system; a hospital in Egypt would need retraining on local data.\n"
                "- Success can only be checked when the lab tested the recommended drug.\n"
                "- Real empirical therapy for blood and lung infections often uses two drugs; this prototype "
                "recommends one.\n"
                "- The candidate lists follow WHO AWaRe and lab testing frequency and were not reviewed by a "
                "clinician.")
