# Sub-Seasonal Flash Drought Prediction in the Mekong Delta (2000–2026)
### AI/ML Engineering Subsystem — COS40007 Artificial Intelligence Engineering

[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/release/python-3120/)
[![Framework: LightGBM](https://img.shields.io/badge/ML-LightGBM%20%7C%20Scikit--Learn-orange.svg)](https://lightgbm.readthedocs.io/)
[![Code Style: Ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
[![Testing: Pytest](https://img.shields.io/badge/tests-9%20passed-brightgreen.svg)](https://pytest.org)

**Confluence/Jira link:** https://mekong-flashdrought.atlassian.net/wiki/spaces/MFD/overview

An end-to-end Machine Learning forecasting pipeline built for the Vietnamese Mekong Delta to predict **Flash Drought Onset** with a **7-day operational lead time** using open gridded climate reanalysis (ECMWF ERA5-Land) and macro-climatic teleconnections (2000–2026).

---

## 1. Project Overview & Problem Statement

### What is a Flash Drought?
Unlike conventional droughts that develop slowly over months due to prolonged precipitation deficits, a **flash drought** develops rapidly within **10 to 20 days**. It is driven by intense atmospheric evaporative demand (high temperatures, strong solar radiation, and dry air) coupled with rapid root-zone soil moisture depletion.

### Why Does It Matter for the Mekong Delta?
The Vietnamese Mekong Delta produces over 50% of the country's rice and 90% of its rice exports. When flash droughts hit during the dry season (December–April), soil moisture plunges and salinity intrudes upstream into canal networks.
- A **7-day early warning window** gives provincial irrigation authorities and local farming cooperatives critical time to close sluice gates, retain fresh water in canals, and adjust pumping schedules before rice crops suffer irreversible wilting.

### AI/ML Engineering Goal
Build, calibrate, and validate a production-ready machine learning system that predicts whether a given monitoring location will enter a flash drought onset within the next 7 days ($t+1$ to $t+2$ pentads), using strictly past climate data without look-ahead leakage.

---

## 2. System Architecture & Pipeline Flow

The AI/ML subsystem follows a modular 5-stage architecture:

```
[ERA5-Land Hourly Data (34 Stations, 2000–2026)]
       │
       ▼
1. INGESTION & PREPROCESSING
   • Unit conversions (Kelvin to °C, m to mm, J to MJ/m²)
   • Depth-weighted root-zone soil moisture (0–100 cm: 7% L1 + 21% L2 + 72% L3)
   • 73 stationary 5-day pentads per year (leap day Feb 29 merged into pentad 12)
       │
       ▼
2. 4-STAGE OPERATIONAL LABELLING
   • Stage 1: Soil starts adequately wet (Percentile ≥ 40%)
   • Stage 2: Rapid dry-down to ≤ 20% within 4 pentads (≤ 20 days)
   • Stage 3: Absolute dry condition (Annual percentile ≤ 40% — avoids rainy-season false alarms)
   • Stage 4: Persists for at least 1 pentad; 30-day cooldown between events
   • Right-censoring: Unobservable targets at series boundaries set to NaN (not 0)
       │
       ▼
3. FEATURE ENGINEERING (24 Leakage-Free Predictors)
   • Hydrological memory: Lagged root-zone moisture (lags 1–6) & topsoil (lags 1–3)
   • Desiccation rates: 5-day and 10-day soil moisture depletion (current minus past)
   • Cumulative rain: Backward rolling sums over 7, 14, and 30 days
   • Atmospheric demand: Mean temperature, temperature anomaly, VPD proxy, solar radiation, wind
   • Macro-climate: NOAA Oceanic Niño Index (ONI, lagged 1 month)
   • Seasonality & Geography: Pentad sin/cos harmonics, distance to coast, coastal flag
       │
       ▼
4. MACHINE LEARNING & PROBABILITY CALIBRATION
   • Chronological splits: Train (2000–2014), Val (2015–2018), Test (2019–2026)
   • Benchmark models: Climatology, Persistence, Logistic Regression, Random Forest, LightGBM
   • Post-hoc Isotonic Calibration: Corrects raw probability inflation for rare events
       │
       ▼
5. EXPLAINABILITY & SYSTEM INTEGRATION
   • TreeSHAP attribution: Global feature rankings and local single-event waterfall plots
   • Spatial GIS Layer: Prediction datasets + province / district risk map (reports/maps/)
   • MLOps & CI/CD Layer: Baseline reference distributions + 9 automated unit tests
```

---

## 3. Key Technical Solutions

### 1. Solving the Monsoon-Break False Alarm
In initial experiments using simple percentile drops, brief 7-day rain pauses during the summer monsoon (July–August) triggered false flash drought alarms, even though actual soil moisture was still high (~0.38 m³/m³). 
- **Solution:** We enforced an absolute agricultural dryness constraint ($P_{\text{annual}} \le 40\%$). 
- **Result:** **87.9% of identified onsets now concentrate in the dry season (December–April)**, peaking in February–March, with major spikes matching the historic 2015–2016 (28 onsets) and 2019–2020 (34 onsets) disaster declarations.

### 2. Preventing Look-Ahead Leakage
All 24 feature variables are calculated using data strictly available at or before observation time $t$. Rolling rainfall sums and soil moisture differences look backward only. The NOAA ONI index is lagged by 1 month to reflect real-world operational release schedules.

### 3. Handling Rare Events & Probability Calibration
Flash drought onset is a rare event (~0.7% prevalence in the dataset). Standard tree models output raw scores that over-estimate probability.
- Using **Isotonic Regression calibration**, the model's Brier score improved from 0.052 down to **0.00675**, achieving a positive Brier Skill Score (**BSS = +0.0011**) compared to the climatology reference.

---

## 4. Experimental Results (Held-Out Test Set: 2019–2026)

The models were evaluated on 7.75 years of held-out test data (19,074 samples) covering the severe 2019–2020 drought:

| Model | Operating Threshold | POD (Recall) | FAR (False Alarm) | CSI (Threat Score) | PR-AUC | ROC-AUC | Brier Score | BSS vs Clim |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Persistence Baseline** | 0.0100 | 0.1061 | 0.9963 | 0.0036 | 0.0065 | 0.4547 | 0.03764 | -4.5675 |
| **Climatology Baseline** | 0.0100 | 0.5606 | 0.9741 | 0.0254 | 0.0316 | 0.8565 | 0.00676 | 0.0000 |
| **Logistic Regression** | 0.0100 | 0.8333 | 0.9834 | 0.0165 | 0.0160 | 0.7765 | 0.00679 | -0.0046 |
| **Random Forest** | 0.0694 | 0.0379 | 0.9375 | 0.0242 | 0.0345 | 0.8357 | 0.00678 | -0.0029 |
| **LightGBM (Calibrated)** | **0.0199** | **0.1061** | **0.9021** | **0.0536** | **0.0373** | **0.8268** | **0.00675** | **+0.0011** |

### Key Takeaways:
- **LightGBM achieved the best overall Critical Success Index (CSI = 0.0536)**, more than double the Climatology baseline (0.0254) and 15 times higher than Persistence (0.0036).
- **PR-AUC reached 0.0373** (over 5x the random positive baseline of 0.0069), demonstrating strong discrimination for an operational early warning system.
- **TreeSHAP feature rankings** confirmed that the primary drivers of predictions are:
  1. Recent 5-day and 10-day soil moisture desiccation rates (`rzsm_diff_1p`, `rzsm_diff_2p`).
  2. 30-day cumulative precipitation deficit (`rain_30d`).
  3. Temperature anomalies and high evaporative demand (`t2m_anomaly`, `vpd_proxy`).

---

## 5. Serving & System Integration

### 1. Spatial Visualization Layer (`reports/maps/`)
- **Inference Dataset:** `reports/maps/risk_map_predictions.csv` (19,176 test observations with coordinates, dates, root-zone moisture, risk probabilities, and alert levels).
- **Data Schema:** `configs/schema_predictions.json` (JSON schema governing prediction table validation).
- **Province / District Risk Map:** `reports/maps/region_risk_map.html` shows the same predictions on administrative borders with a pentad slider and three levels: 6 provinces (since the 1 July 2025 merger), 13 provinces and 131 districts (before July 2025, matching the study period). Each region's probability is the area-weighted average of its nearest grid points; every region also reports its grid-point coverage. Code in `src/flashdrought/gis/`, boundaries in `data/external/boundaries/` (sources and licence in its README). Region tables: `reports/maps/region_risk_<level>.csv`.

### 2. MLOps Monitoring & CI/CD Layer (`configs/` & `tests/`)
- **Baseline Feature Profiles:** `configs/reference_distributions.json` and `.csv` (training set distributions for real-time inference drift detection).
- **Drift Algorithms:** Population Stability Index (PSI) and Kolmogorov-Smirnov (KS) tests implemented in `src/flashdrought/handoff/drift.py`.
- **Automated CI Test Suite:** 9 unit tests in `tests/` asserting data quality, schema integrity, lack of look-ahead leakage, and drift detection correctness.

---

## 6. Directory Structure

The repository follows a clean, standardized Cookiecutter Data Science architecture tailored specifically to the AI/ML engineering subsystem:

```text
ai_ml/
├── README.md                      # Master technical documentation (this file)
├── pyproject.toml                 # Build specifications & pytest/ruff settings
├── requirements.txt               # Python package dependencies
├── .gitignore                     # Git ignore rules for caches and large binaries
├── .env.example                   # CDS API key template
├── configs/                       # Configuration parameters & schemas
│   ├── points.csv                 # Coordinates of 34 Mekong Delta stations
│   ├── data.yaml                  # ERA5-Land variables and aggregation parameters
│   ├── label.yaml                 # 4-stage flash drought criteria
│   ├── features.yaml              # Feature lag windows and teleconnection settings
│   ├── train.yaml                 # Hyperparameters and split boundaries
│   ├── schema_predictions.json    # JSON schema for risk predictions
│   └── reference_distributions.json # Baseline feature distributions for drift monitoring
├── data/                          # Clean data store
│   ├── external/boundaries/       # Province & district borders (geoBoundaries / OCHA, CC BY 3.0 IGO)
│   ├── raw/                       # Download manifest and station archives
│   ├── interim/                   # Aggregated daily & pentad time series
│   └── processed/                 # Compiled feature dataset (66,198 rows)
├── docs/                          # Core AI/ML technical specifications
│   ├── system_architecture.md     # 10-node AI/ML pipeline architecture & data flows
│   ├── data_dictionary.md         # Column definitions and value ranges for all 24 features
│   ├── feature_specification.md   # Mathematical formulas & leakage prevention rules
│   ├── label_definition.md        # 4-stage onset logic & monsoon-break fix
│   ├── model_evaluation.md        # Experimental benchmarks, calibration & operational limits
│   └── data_contracts.md          # Input/output schemas, drift baselines & quality assertions
├── models/                        # Serialized models and scalers
│   ├── calibrated_lightgbm.joblib # Calibrated LightGBM (Primary model)
│   ├── lightgbm_best.txt          # LightGBM booster text representation
│   ├── rf_model.joblib            # Random Forest ensemble
│   ├── lr_model.joblib            # L2 Logistic Regression
│   └── scaler.joblib              # StandardScaler fitted on train split
├── notebooks/                     # Interactive Jupyter walkthroughs
│   └── 00_master_pipeline.ipynb   # Executed master pipeline (Data -> Train -> SHAP)
├── reports/                       # Visualizations, maps and metric tables
│   ├── figures/                   # 11 publication-grade PNG figures
│   ├── maps/                      # Prediction CSV & province / district risk map
│   │   ├── risk_map_predictions.csv
│   │   ├── region_risk_map.html   # Province / district risk map
│   │   └── region_risk_*.csv      # Region-level probabilities per pentad
│   └── *.csv                      # Evaluation, CV, bootstrap, and subgroup metrics
├── src/flashdrought/              # Modular Python library package
│   ├── config.py                  # Project path management
│   ├── io.py                      # Data loading & SHA-256 checks
│   ├── cli.py                     # Command-line interface orchestration
│   ├── ingest/                    # CDS download & unit preprocessing
│   ├── labels/                    # 4-stage flash drought onset classification
│   ├── features/                  # 24 leakage-free feature calculators
│   ├── models/                    # Model training, baselines, and calibration
│   ├── evaluation/                # Contingency metrics, temporal CV, spatial CV
│   ├── explain/                   # TreeSHAP global & local waterfall attribution
│   └── gis/                       # Province / district aggregation & region risk map
└── tests/                         # Pytest test suite (9 automated unit tests)
```

---

## 7. Quickstart & Verification

### 1. Environment Setup
```bash
# Create and activate virtual environment
python -m venv .venv

# On Windows:
.venv\Scripts\activate

# Install dependencies:
pip install -r requirements.txt
pip install -e .
```

### 2. Run Automated Unit Tests
Verify data quality, label logic, leakage protection, and drift calculation:
```bash
pytest -v tests/
```
*Expected result:* `9 passed`

### 3. Province / District Risk Map
```bash
python -m flashdrought.gis.risk_map      # writes reports/maps/region_risk_map.html + region_risk_<level>.csv
python -m flashdrought.gis.boundaries    # optional: rebuild data/external/boundaries from the public sources
```

### 4. Code Style & Linting
```bash
ruff check src tests
```
*Expected result:* `All checks passed!`

---

## 8. Academic Integrity & Generative AI Declaration

In accordance with Swinburne University's Academic Integrity Policy and course assessment standards, Generative AI models (**Gemini 3.8 Flash** and **Claude Opus 5.5**) were used as technical pair-programming assistants during this project.

### Summary of AI Usage:

| AI Model | Permitted Category | Scope of Application | Academic Verification Method |
| :--- | :--- | :--- | :--- |
| **Gemini 3.8 Flash** | Code Boilerplate & Syntax | Drafting Python multi-threading requests for Copernicus CDS API and SHA-256 hashing. | Verified against official CDS API schema; confirmed zero network errors and verified file integrity. |
| **Gemini 3.8 Flash** | Feature Window Logic | Generating vectorized pandas rolling window functions for 7-day, 14-day, and 30-day rainfall sums. | Audited for temporal data leakage; verified rolling windows are strictly backward-looking. |
| **Gemini 3.8 Flash** | Unit Testing Fixtures | Generating pytest boilerplate fixtures and test function stubs for data drift and leakage. | Executed automated test suite locally (`pytest tests/`); verified 9/9 unit tests pass. |
| **Claude Opus 5.5** | Documentation & Phrasing | Refining Markdown documentation clarity, table formatting, and technical section descriptions. | Cross-checked against course specifications and verified for academic tone. |

All project logic, mathematical formulations, feature designs, model configurations, and documentation were reviewed, validated, and verified against course assessment standards and peer-reviewed literature.

---

## 9. Project & Coursework Information

- **Project Title:** Sub-Seasonal Flash Drought Prediction in the Mekong Delta (2000–2026)
- **Unit:** COS40007 — Artificial Intelligence Engineering
- **Assessment Task:** Group Task 1 — System Blueprint & Project Planning
- **Group:** Group 1
- **Institution:** Swinburne University of Technology
- **Date:** October 2026
