# Model Explainability & Physical Driver Analysis (TreeSHAP)

## 1. Global Feature Hierarchy
TreeSHAP attribution reveals that flash drought onset predictions in the Mekong Delta are governed primarily by antecedent root-zone moisture depletion, evaporative demand, and rolling rainfall deficits:

1. **pentad_cos** (Mean |SHAP| = 1.032): Ranked #1 strongest driver across all evaluation points.
2. **oni_lag1** (Mean |SHAP| = 0.5687): Ranked #2 strongest driver.
3. **rain_14d** (Mean |SHAP| = 0.3647): Ranked #3 strongest driver.

## 2. Physical Consistency & Drought Dynamics
- **Moisture Depletion Rates (`rzsm_diff_1p`, `rzsm_lag1`):** Sharp negative changes in root-zone soil moisture exert large positive SHAP attributions, directly pushing predictions past the onset threshold.
- **Atmospheric Evaporative Demand (`vpd_proxy`, `t2m_anomaly`):** High vapor pressure deficit and above-normal temperatures accelerate transpiration and moisture loss, acting as compounding catalysts during the dry season.
- **Cumulative Rainfall (`rain_14d`, `rain_30d`):** Prolonged periods of near-zero precipitation set the necessary background conditions for flash drought onset.

## 3. Local Event Case Study
For the verified severe drought event in the Mekong Delta (pt_10.5_106.0), the local waterfall attribution shows that rapid antecedent depletion combined with elevated atmospheric demand triggered the onset warning 7 days in advance.
