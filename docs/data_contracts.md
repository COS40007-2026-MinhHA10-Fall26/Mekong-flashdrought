# AI/ML Data Contracts, Drift Baselines & Quality Gates

**Project:** Machine Learning-Based Flash Drought Early Warning System in the Mekong Delta  
**Unit:** COS40007 — Artificial Intelligence Engineering  
**Subsystem:** MLOps & Continuous Delivery Infrastructure  
**Document Purpose:** Technical specification of feature schemas, baseline reference distributions, automated drift detection algorithms, and CI/CD quality gates.

---

## 1. MLOps System Overview

To guarantee long-term operational reliability in sub-seasonal drought forecasting, the system establishes formal data contracts, continuous statistical monitoring for environmental distribution shifts, and automated continuous integration testing gates.

```mermaid
flowchart LR
    subgraph Data_Contract["1. Data Contract & Ingestion"]
        A["New Pentad Data"] --> B["Schema Validation<br/>(24 Feature Checks)"]
    end
    
    subgraph Drift_Engine["2. Drift Detection Engine"]
        B --> C["PSI Algorithm<br/>(Threshold: 0.25)"]
        B --> D["KS Divergence Test<br/>(p-value < 0.01)"]
        C & D --> E{"Drift Detected?"}
    end
    
    subgraph Action["3. Automated Pipeline Actions"]
        E -- "Yes" --> F["Log Alert to Monitoring<br/>& Queue Calibration"]
        E -- "No" --> G["Execute Inference<br/>& Update Risk Map"]
    end
```

---

## 2. Feature Schema & Data Contracts

All incoming pentad records must strictly conform to the following schema constraints prior to model inference:

| Feature Name | Data Type | Physical Units | Valid Range | Physical Description |
| :--- | :--- | :--- | :--- | :--- |
| `rzsm_lag1` .. `rzsm_lag6` | `float32` | $\text{m}^3/\text{m}^3$ | $[0.0, 0.70]$ | Antecedent root-zone soil moisture ($0-100\text{ cm}$) at lags 1 to 6 pentads |
| `swvl1_lag1` .. `swvl1_lag3` | `float32` | $\text{m}^3/\text{m}^3$ | $[0.0, 0.70]$ | Topsoil moisture ($0-7\text{ cm}$) at lags 1 to 3 pentads |
| `rzsm_diff_1p` | `float32` | $\text{m}^3/\text{m}^3$ | $[-0.50, 0.50]$ | 1-pentad backward depletion rate ($RZSM_t - RZSM_{t-1}$) |
| `rzsm_diff_2p` | `float32` | $\text{m}^3/\text{m}^3$ | $[-0.50, 0.50]$ | 2-pentad backward depletion rate ($RZSM_t - RZSM_{t-2}$) |
| `rain_7d`, `rain_14d`, `rain_30d`| `float32` | $\text{mm}$ | $[0.0, 1000.0]$ | Backward cumulative rainfall sums over 7, 14, and 30 calendar days |
| `t2m_anomaly` | `float32` | $^\circ\text{C}$ | $[-10.0, 10.0]$ | Pentad temperature departure from 2000–2014 station baseline |
| `vpd_proxy` | `float32` | $^\circ\text{C}$ | $[0.0, 25.0]$ | Dewpoint depression ($T_{2m} - D_{2m}$) representing evaporative demand |
| `ssrd_mj` | `float32` | $\text{MJ}/\text{m}^2$ | $[0.0, 200.0]$ | 5-day cumulative surface solar radiation downward |
| `wind_ms` | `float32` | $\text{m}/\text{s}$ | $[0.0, 30.0]$ | 5-day mean 10m wind speed magnitude |
| `pentad_sin`, `pentad_cos` | `float32` | dimensionless | $[-1.0, 1.0]$ | Cyclical harmonic encoding of annual pentad index ($1-73$) |
| `rzsm_spatial_anomaly` | `float32` | $\text{m}^3/\text{m}^3$ | $[-0.40, 0.40]$ | Local RZSM deviation from contemporaneous domain-wide mean |
| `oni_lag1` | `float32` | $^\circ\text{C}$ | $[-3.0, 3.0]$ | NOAA Oceanic Niño Index lagged by 1 month |
| `dist_coast_km` | `float32` | $\text{km}$ | $[0.0, 250.0]$ | Distance to nearest Mekong Delta coastline |
| `is_coastal` | `int8` | binary | $\{0, 1\}$ | Indicator flag ($\le 35\text{ km}$ from coast) |

---

## 3. Drift Detection Framework

The monitoring subsystem benchmarks incoming operational distributions against the stationary baseline ($2000–2014$) stored in `configs/reference_distributions.json`.

### 1. Population Stability Index (PSI)
For each continuous predictor, observations are binned into deciles determined by the reference distribution:

$$PSI = \sum_{b=1}^{10} (A_b - E_b) \times \ln\left(\frac{A_b}{E_b}\right)$$

- **Threshold Gates:**
  - $PSI < 0.10$: Stable distribution; no action required.
  - $0.10 \le PSI < 0.25$: Moderate drift; warning logged to dashboard.
  - $PSI \ge 0.25$: Severe drift; alert flagged, requires re-calibration.

### 2. Kolmogorov-Smirnov (KS) Test
A two-sample non-parametric test comparing the cumulative distribution functions $F_{\text{ref}}(x)$ and $F_{\text{curr}}(x)$:
$$D = \sup_x |F_{\text{ref}}(x) - F_{\text{curr}}(x)|$$
- **Trigger:** $p\text{-value} < 0.01$ indicates statistically significant distribution shift.

---

## 4. Automated CI/CD Testing Gates

The repository contains 9 automated unit tests (`tests/`) integrated into CI:

| Test File | Target Functionality | Pass Criteria |
| :--- | :--- | :--- |
| `test_data_quality.py` | Schema assertion, null checks, physical range audit | Zero null values; all predictors within physical boundaries |
| `test_labels.py` | Right-censoring $NaN$ handling, onset cooldown separation | Final 2 pentads of each series are $NaN$; no overlapping onsets $< 6$ pentads |
| `test_leakage.py` | Strict temporal causality audit | Features at pentad $t$ correlate strictly with past observations |
| `test_drift_ops.py` | PSI and KS drift algorithmic verification | Identical distributions yield $PSI < 0.05$; shifted distributions trigger alert |

---

## 5. Model Retraining Strategy

- **Cadence:** Annual retraining occurs at the conclusion of each calendar year once complete 73-pentad reanalysis records become available.
- **Drift-Triggered Re-calibration:** If $PSI \ge 0.25$ persists across primary soil moisture predictors for 3 consecutive pentads, the post-hoc Isotonic Calibration curve is re-fit on the most recent 3-year sliding window.
