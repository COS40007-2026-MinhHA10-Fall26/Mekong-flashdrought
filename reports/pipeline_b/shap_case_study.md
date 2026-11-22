# Model Explainability & Physical Driver Analysis (Pipeline B - TreeSHAP)

## 1. Global Feature Hierarchy
TreeSHAP attribution evaluated on the hold-out test set (2019-2025) demonstrates that flash drought onset forecasts in the Mekong Delta are driven by three compounding physical mechanisms:

1. **`pentad_cos`** (Mean |SHAP| = 0.4189)
2. **`oni_lag1`** (Mean |SHAP| = 0.3238)
3. **`rzsm_pentad_percentile`** (Mean |SHAP| = 0.2721)
4. **`pentad_sin`** (Mean |SHAP| = 0.2468)
5. **`precip_mm`** (Mean |SHAP| = 0.2337)

## 2. Physical Consistency & Drought Dynamics
- **Atmospheric Evaporative Demand:** Rapid spikes in vapor pressure deficit and surface thermal anomalies accelerate soil desiccation, driving positive SHAP attribution towards early warning.
- **Root-Zone Soil Moisture Depletion:** Negative anomalies and acute multi-pentad moisture declines serve as the definitive physical criteria separating flash drought onset from transient dry spells.
- **Teleconnection Controls (ENSO):** Macro-climatic indices provide seasonal modulation, elevating baseline vulnerability during active El Nino phases.

## 3. Verified Local Event Case Study
- **Location & Time:** Station `pt_10.2_105.1`, Year 2019, Pentad 19.
- **Ground Truth:** Flash drought onset confirmed (`y_true = 1`).
- **Model Forecast:** Raw probability score $P = 0.1217$ against operational threshold $\tau^* = 0.0383$.
- **Detection Outcome:** `True Positive (TP - Successfully Detected)`.
