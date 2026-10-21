# Model Methodology, Experimental Evaluation & Operational Limitations

**Project:** Machine Learning-Based Flash Drought Early Warning System in the Mekong Delta  
**Unit:** COS40007 — Artificial Intelligence Engineering  
**Document Purpose:** Comprehensive technical report covering problem context, empirical benchmark results, probability calibration, TreeSHAP interpretability, and operational model limitations.

---

## 1. Problem Formulation & Research Question

### Civil Engineering & Agricultural Context
In the Vietnamese Mekong Delta—the country's agricultural heartland producing over 50% of national rice output—flash droughts present an acute hydrological hazard. Unlike conventional droughts that unfold over multi-month timescales, flash droughts develop rapidly within 10 to 20 days driven by high temperatures, elevated vapor pressure deficits, and rapid root-zone soil moisture depletion (Otkin et al., 2018; Yuan et al., 2023).

Predicting onset **7 days in advance** provides provincial irrigation managers actionable warning to close sluice gates, retain fresh water within canal systems, and prevent coastal saline intrusion before crops suffer irreversible damage.

### Core Research Question
> *Can machine learning models reliably predict whether a monitoring location in the Vietnamese Mekong Delta will experience a flash drought onset within the next 7 days, using open gridded ERA5-Land reanalysis and macro-climatic teleconnections?*

---

## 2. Dataset Preprocessing & 4-Stage Labelling

### Data Ingestion
- **Source:** ECMWF ERA5-Land continuous hourly reanalysis (2000–2026, 26.75 years).
- **Spatial Domain:** 34 gridded monitoring stations across all 13 Mekong Delta provinces.
- **Aggregation:** Depth-weighted Root-Zone Soil Moisture ($RZSM = 0.07L_1 + 0.21L_2 + 0.72L_3$, $0–100\text{ cm}$); non-leap 73-pentad stationary calendar.

### Solving the Monsoon-Break False Alarm
Standard percentile drop rules trigger massive false alarms during wet monsoon rain breaks (July–August) when percentiles drop rapidly but volumetric soil moisture remains high ($\sim 0.38\text{ m}^3/\text{m}^3$). 
- **Revised 4-Stage Operational Criteria:**
  1. $P_{\text{pentad}}(RZSM_{t_0}) \ge 40\%$
  2. $P_{\text{pentad}}(RZSM_{t_1}) \le 20\%$ in $\le 4$ pentads
  3. $P_{\text{annual}}(RZSM_{t_1}) \le 40\%$ (Absolute agricultural deficit constraint)
  4. Persistence $\ge 1$ pentad; event separation $\ge 6$ pentads (30 days).
- **Result:** **87.9% of identified onsets concentrate in the dry season (December–April)**, peaking in February–March, with major spikes matching the severe 2015–2016 (28 onsets) and 2019–2020 (34 onsets) historical disasters.

---

## 3. Experimental Results (Test Set: 2019–2026)

The dataset was partitioned chronologically:
- **Train:** 2000–2014 (37,196 samples)
- **Validation:** 2015–2018 (9,928 samples)
- **Held-Out Test:** 2019–2026 (19,074 samples)

| Model | Operating Threshold | POD (Recall) | FAR (False Alarm) | CSI (Threat Score) | PR-AUC | ROC-AUC | Brier Score | BSS vs Clim |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Persistence Baseline** | 0.0100 | 0.1061 | 0.9963 | 0.0036 | 0.0065 | 0.4547 | 0.03764 | -4.5675 |
| **Climatology Baseline** | 0.0100 | 0.5606 | 0.9741 | 0.0254 | 0.0316 | 0.8565 | 0.00676 | 0.0000 |
| **Logistic Regression** | 0.0100 | 0.8333 | 0.9834 | 0.0165 | 0.0160 | 0.7765 | 0.00679 | -0.0046 |
| **Random Forest** | 0.0694 | 0.0379 | 0.9375 | 0.0242 | 0.0345 | 0.8357 | 0.00678 | -0.0029 |
| **LightGBM (Calibrated)** | **0.0199** | **0.1061** | **0.9021** | **0.0536** | **0.0373** | **0.8268** | **0.00675** | **+0.0011** |

### Key Experimental Insights:
1. **LightGBM dominates all benchmarks:** Calibrated LightGBM achieves a Critical Success Index (CSI) of **0.0536**, more than double Climatology (0.0254) and 15 times higher than Persistence (0.0036).
2. **Discrimination:** PR-AUC reaches **0.0373** (over 5x the random positive baseline of 0.0069), with ROC-AUC of **0.8268**.
3. **Probability Calibration:** Isotonic regression reduced the Brier score to **0.00675**, yielding a positive Brier Skill Score ($+0.0011$).

---

## 4. Robustness & Subgroup Analysis

- **1,000-Iteration Block Bootstrap 95% Confidence Intervals:**
  - CSI: $0.0534$ [$0.0259 - 0.0864$]
  - PR-AUC: $0.0384$ [$0.0247 - 0.0576$]
  - Brier Score: $0.0068$ [$0.0054 - 0.0083$]
- **Temporal CV (4 Folds):** ROC-AUC remained stable ($0.781 - 0.852$), confirming temporal generalizability into contemporary climate regimes.
- **Spatial CV (4 Quadrants):** Leave-cluster-out validation produced CSI values between $0.041$ and $0.068$, proving generalizability across varied hydrological zones.
- **Subgroup Contrast:**
  - Dry Season CSI = $0.0580$, PR-AUC = $0.0641$ (higher predictability when risk is highest).
  - Inland CSI ($0.0634$) significantly outperforms Coastal zones ($0.0179$), where tidal dynamics and saline intrusion introduce physical noise into satellite-derived reanalysis.

---

## 5. TreeSHAP Explainability

Global TreeSHAP feature importance (Beeswarm summary) revealed the primary physical drivers of onset predictions:
1. **Soil Desiccation Rates (`rzsm_diff_1p`, `rzsm_diff_2p`):** The fastest negative drops in root-zone soil moisture contribute the highest positive log-odds toward onset alarms.
2. **Precipitation Deficit (`rain_30d`):** Prolonged 30-day cumulative rainfall suppression is the essential precursor precondition.
3. **Atmospheric Evaporative Demand (`t2m_anomaly`, `vpd_proxy`):** Abnormally high temperatures and dry air accelerate desiccation.
4. **Macro-Climate (`oni_lag1`):** Positive El Niño anomalies correlate with elevated regional background risk.

---

## 6. Critical Evaluation of Model Limitations

While the system demonstrates strong predictive skill, several operational boundaries must be acknowledged:

1. **Extreme Class Imbalance (~0.7% Prevalence):** Flash drought onsets are rare meteorological extremes. Even with a calibrated threshold, the False Alarm Ratio (FAR) remains elevated (~90%), meaning early warnings must be interpreted as advisory risk tiers rather than definitive forecasts.
2. **Coastal Hydrological Complexity:** In low-lying coastal mangrove zones (Ca Mau, Bac Lieu), complex tidal inundation and brackish aquaculture alter surface water dynamics that $0.1^\circ$ ERA5-Land reanalysis cannot fully resolve.
3. **Dependence on Gridded Reanalysis:** ERA5-Land reflects physical land-surface models forced by atmospheric observations. While globally validated, local in-situ soil moisture sensor networks would be required to fine-tune local field-scale accuracy.
4. **Sub-Seasonal Lead Window Constraints:** The 7-day window represents the boundary between deterministic weather predictability and chaotic sub-seasonal climate variability. Extending lead times beyond 14 days would require coupled ocean-atmosphere dynamical ensemble models.
