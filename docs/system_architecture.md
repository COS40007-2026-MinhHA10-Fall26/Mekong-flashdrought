# System Architecture & Pipeline Specification

**Project:** Machine Learning-Based Flash Drought Early Warning System in the Mekong Delta  
**Unit:** COS40007 — Artificial Intelligence Engineering  
**Subsystem:** AI/ML Engineering Core Pipeline  
**Document Purpose:** Complete architectural specification of the 10 core pipeline nodes, data flows, and subsystem integration boundaries.

---

## 1. End-to-End System Architecture

```mermaid
flowchart TD
    subgraph Data_Layer["1. Ingestion & Preprocessing (Sprint 1)"]
        N1["Node 1: CDS Ingestion Engine<br/>(ERA5-Land 34 points, 2000–2026)"] --> N2["Node 2: Hydrological Preprocessor<br/>(Hourly -> Daily -> Pentad, 0-100cm RZSM)"]
    end

    subgraph Label_Layer["2. Ground Truth & Validation (Sprint 1)"]
        N2 --> N3["Node 3: Flash Drought Labelling<br/>(Rapid P40->P20 drop in <=4 pentads + P40 annual deficit + persistence)"]
        N3 --> N4["Node 4: Label Sanity Validation<br/>(Dry-season share: 87.9%, El Niño 2015-16 & 2019-20 spikes)"]
    end

    subgraph Feature_Layer["3. Feature Pipeline (Sprint 1-2)"]
        N2 & N4 --> N5["Node 5: Feature Engineering<br/>(SM lags 1-6, dRZSM, 7/14/30d rain, T2m anom, VPD, NOAA ONI)"]
        N5 --> N6["Node 6: Parquet Packaging<br/>(66,198 clean samples, 24 predictors, no leakage)"]
    end

    subgraph Model_Layer["4. Modelling & Evaluation (Sprint 2)"]
        N6 --> N7["Node 7: Chronological Split<br/>(Train: 2000-14, Val: 2015-18, Test: 2019-26)"]
        N7 --> N8["Node 8: Baselines & Classifiers<br/>(Persistence, Climatology, LogReg, RF, LightGBM)"]
        N8 --> N9["Node 9: Multi-Metric Evaluation & Calibration<br/>(POD, FAR, CSI, PR-AUC, Isotonic Brier Calibration)"]
    end

    subgraph Serving_Layer["5. Explainability & Serving Integration (Sprint 3)"]
        N8 --> N10["Node 10: Model Explainability (TreeSHAP)<br/>(Global importance + Local drivers per prediction)"]
        N9 & N10 --> GIS_LAYER["Province / District Risk Map (GIS Layer)"]
        N6 & N9 --> MLOPS_LAYER["MLOps Drift Monitoring & CI/CD Pipeline"]
    end
```

---

## 2. Detailed Specification of the 10 Architectural Nodes

### Node 1: CDS Ingestion Engine
- **Input:** Copernicus CDS API credentials, coordinates of 34 Mekong Delta monitoring stations.
- **Processing:** Multi-threaded download with SHA-256 integrity checks, retry-backoff logic, rate limit handling.
- **Coverage:** Continuous hourly records from 01/01/2000 to 01/10/2026 (26.75 years).
- **Variables:** `swvl1`, `swvl2`, `swvl3`, `tp`, `t2m`, `d2m`, `ssrd`, `u10`, `v10`.
- **Output:** Raw NetCDF/ZIP archives with checksum manifest at `data/raw/manifest.csv`.

### Node 2: Hydrological Preprocessor
- **Input:** Hourly ERA5-Land series.
- **Processing:** Unit conversions (Kelvin to Celsius, m to mm, J/m² to MJ/m²). Depth-weighted root-zone soil moisture ($0-100\text{ cm}$):
  $$RZSM = 0.07 \cdot \text{swvl1} + 0.21 \cdot \text{swvl2} + 0.72 \cdot \text{swvl3}$$
  Hourly $\rightarrow$ Daily aggregations $\rightarrow$ Non-leap 73-pentad aggregation.
- **Output:** `data/interim/daily.parquet` (332,214 rows) and `data/interim/pentad.parquet` (66,402 rows).

### Node 3: Flash Drought Labelling
- **Input:** Pentad RZSM series, baseline climatology distributions (2000–2014).
- **Processing:** Vectorized 4-stage operational criteria:
  1. $P_{\text{pentad}}(RZSM_{t_0}) \ge 40\%$ (Antecedent wetness)
  2. $P_{\text{pentad}}(RZSM_{t_1}) \le 20\%$ within $\le 4$ pentads (Rapid dry-down)
  3. $P_{\text{annual}}(RZSM_{t_1}) \le 40\%$ (Absolute agricultural deficit constraint)
  4. Persistence $\ge 1$ pentad and minimum event cooldown $\ge 6$ pentads (30 days).
  - Target definition: $\text{target\_7d} = \max(\text{is\_onset}_{t+1}, \text{is\_onset}_{t+2})$.
  - Right-censoring: Unobservable targets at series boundaries set to `NaN`.
- **Output:** `data/processed/pentad_labeled.parquet`.

### Node 4: Label Sanity Verification
- **Input:** Labeled pentad series.
- **Processing:** Quantitative checks verifying dry season concentration (87.9%), peak timing (Pentads 10–18, Feb–Mar), and disaster alignment with the 2015–2016 and 2019–2020 El Niño events.
- **Output:** `reports/label_sensitivity_audit.csv`, `reports/figures/seasonal_pentad_distribution.png`.

### Node 5: Feature Engineering Pipeline
- **Input:** Pentad RZSM, daily meteorological variables, NOAA ONI table.
- **Processing:** Construction of 24 domain predictors strictly looking backward from time $t$:
  - Soil moisture memory (lags 1–6) & topsoil (lags 1–3).
  - 5-day and 10-day soil desiccation rates ($RZSM_t - RZSM_{t-1}$, $RZSM_t - RZSM_{t-2}$).
  - Multi-window rolling rainfall sums (7d, 14d, 30d).
  - Temperature departure, vapor pressure deficit proxy, solar radiation, wind speed.
  - 1-month lagged NOAA ONI teleconnection index.
  - Cyclic harmonic pentad encodings and distance to coastline.
- **Output:** In-memory feature dataframe.

### Node 6: Parquet Packaging
- **Processing:** Schema validation, null audit (zero missing predictors), type casting to `float32`/`int32`, snappy compression.
- **Output:** `data/processed/flash_drought_dataset.parquet` (66,198 clean rows × 35 columns).

### Node 7: Chronological Dataset Partitioning
- **Splits:**
  - **Train:** 2000–2014 (15 years, 37,196 samples) — stationary climatological baseline.
  - **Validation:** 2015–2018 (4 years, 9,928 samples) — hyperparameter tuning & calibration.
  - **Test:** 2019–2026 (7.75 years, 19,074 samples) — held-out meteorological verification.

### Node 8: Model Zoo & Classifiers
- **Baselines:** Climatology baseline (pentad empirical onset frequency), Persistence baseline.
- **Supervised ML Classifiers:**
  - L2 Logistic Regression (StandardScaler).
  - Balanced Random Forest (100 estimators, max depth 8).
  - Tuned LightGBM (early stopping, scale_pos_weight).
- **Output:** Serialized model artifacts in `models/`.

### Node 9: Multi-Metric Evaluation & Probability Calibration
- **Processing:** Isotonic Regression calibration fitted on validation split; computation of POD, FAR, CSI (Threat Score), PR-AUC, ROC-AUC, Brier Score, and Brier Skill Score (BSS).
- **Uncertainty & Robustness:** 1,000-resample Block Bootstrap 95% CIs, Expanding Window Temporal CV, Spatial Leave-Cluster-Out CV.
- **Output:** `reports/model_evaluation_metrics.csv`, `reports/figures/model_calibration_curve.png`.

### Node 10: Model Explainability & Serving Integration
- **Processing:** TreeSHAP global feature attribution (Beeswarm) and local single-event waterfall plots; generation of prediction tables and interactive GIS layers.
- **Output:**
  - GIS Layer: `reports/maps/risk_map_predictions.csv` (test-set point predictions written by `train`).
  - Region GIS Layer (`src/flashdrought/gis/`): `reports/maps/region_risk_map.html` and `reports/maps/region_risk_<level>.csv` – grid-point probabilities aggregated to provinces (2025 and pre-2025) and pre-2025 districts using Voronoi area weights; boundaries in `data/external/boundaries/`.
  - MLOps Layer: `configs/reference_distributions.json`, 9 automated CI unit tests.

---

## 3. Subsystem Integration Contracts

### 1. GIS & Spatial Visualization Interface
- **Format:** CSV with schema `configs/schema_predictions.json`.
- **Columns:** `point_id`, `lat`, `lon`, `year`, `pentad`, `start_date`, `end_date`, `rzsm`, `prob_flash_drought`, `pred_flash_drought`, `risk_category`.
- **Alert Levels (`risk_category`):** LOW (prob < τ/2), MEDIUM (τ/2 ≤ prob < τ), HIGH (prob ≥ τ), where τ = 0.0199 is the LightGBM threshold tuned for CSI on the validation years (`reports/model_evaluation_metrics.csv`). With τ = 0.0199: LOW < 0.995%, MEDIUM 0.995–1.99%, HIGH ≥ 1.99%; `pred_flash_drought` = 1 for HIGH.

### 2. Region (Province / District) Interface
- **Input:** the GIS prediction CSV above plus boundary layers in `data/external/boundaries/` (`mekong_provinces_2025`, `mekong_provinces_pre2025`, `mekong_districts_pre2025`).
- **Method:** each grid point's Voronoi cell is intersected with each region; region probability = area-weighted mean of its points' calibrated probabilities.
- **Output columns:** region id and names, `year`, `pentad`, `start_date`, `end_date`, `prob_mean` (area-weighted), `prob_max` (highest contributing point), `risk_category` (same τ rule as above, applied to `prob_mean`), `n_points_inside`, `nearest_point_km`, `coverage` (`good` / `neighbour points only` / `low` / `no data`).
- **Limit:** grid points are ~33 km apart, so only 31 of 131 districts contain a point; district values are estimates from neighbouring points.

### 3. MLOps & CI/CD Interface
- **Format:** JSON baseline profiles at `configs/reference_distributions.json`.
- **Drift Algorithms:** Population Stability Index (PSI) and Kolmogorov-Smirnov (KS) tests.
- **Automated Gates:** 9 automated pytest suites verifying schema validity, absence of data leakage, and drift detection precision.
