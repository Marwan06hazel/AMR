# AMR Early Prediction & Antibiotic Recommendation

Graduation project (DEPI, Data Science track). Predicts, at the moment a culture sample is taken, the chance that
the bacteria will be resistant to each of 28 antibiotics, then recommends the narrowest antibiotic that is likely
to work. Data: Stanford ARMD (Nateghi Haredasht et al., 2025).

> Research prototype. Not for clinical use.

## Folder layout

```
app/             Streamlit dashboard: app.py, build_assets.py, assets/ (the final models), requirements.txt
data/            clean_full.csv, clean_info.json
  raw/           raw ARMD files from Dryad (for the cleaning step, not included)
models/          trained models, one folder per algorithm, plus final/ (calibrated)   [created by the notebooks]
notebooks/       the 9 notebooks, common.py (shared code) and training.py (shared training loop)
  legacy/        the team's original commonCode.ipynb
results/         result tables and figures/                                          [created by the notebooks]
archive/         random_split/: the team's original random-split run, kept for comparison
docs/            report, slides, guides, the scripts that build them, proposal/ and ideas/
                 (AMR_Project_Guide.pdf and guide_*.csv describe the starting point, not the final results)
Dockerfile       runs the dashboard in a container
```

## Setup (Windows)

```powershell
cd "e:\Grad DEPI"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m ipykernel install --user --name amr --display-name "AMR (.venv)"
```

## Run order (all notebooks in `notebooks/`, kernel "AMR (.venv)")

| # | Notebook | What it does |
|---|----------|--------------|
| 1 | LogisticRegressionModel | baseline, 28 antibiotics x 2 modes |
| 2 | DesicionTreeModel | baseline |
| 3 | RandomForestModel | class_weight balanced_subsample |
| 4 | XGBoostModel | scale_pos_weight |
| 5 | LightGBMModel | class_weight balanced |
| 6 | Evaluation | compares all models (AUROC, PR-AUC, F1 ...) |
| 7 | Recommendation | best model per drug, calibration, ladders, recommend(), evaluation vs fixed rules |
| 8 | Explainability | SHAP plots |
| 9 | Fairness | AUROC and recommendation success by sex and age band |

Then build and run the dashboard:

```powershell
python dashboard\build_assets.py
streamlit run dashboard\app.py
```

Report and slides (write the team and supervisor names at the top of both build scripts first):

```powershell
python docs\report_figures.py
python docs\screenshot_dashboard.py      # needs the dashboard running on port 8765
python docs\build_report.py              # docs\AMR_Final_Report.pdf
python docs\build_slides.py              # docs\AMR_Presentation.pptx
```

## Main design choices

* **Temporal split** (`common.py`): train <= 2019, validation 2020-2021, test 2022-2024.
  `load(split="random")` gives the team's original split for comparison.
* **Leakage rule**: only information available before the culture order time. The `organism` mode uses the
  current culture's organism and is reported only as an upper bound.
* **Model selection** on validation AUROC; test years are used once, for the final numbers.
* **Recommendation**: per sample type, a narrow-to-broad list ordered by WHO AWaRe (Access, Watch, Reserve).
  A drug stays on the list only if the lab tested it on at least 35% of that sample type and its model reaches
  validation AUROC 0.65. `recommend()` returns the first drug whose calibrated chance of working reaches the
  threshold (80%, 85% or 90%), or no recommendation.
* **Gender coding**: man = 1, woman = 0.

## Deploying the dashboard

Streamlit Community Cloud: push the repo to GitHub, then on share.streamlit.io create an app with main file
`app/app.py`. `app/requirements.txt` pins the library versions the models were saved with.

Docker (after `python appuild_assets.py`):

```powershell
docker build -t amr-dashboard .
docker run -p 8501:8501 amr-dashboard
```

Then open http://localhost:8501 (add `?example=1` for the example patient).
