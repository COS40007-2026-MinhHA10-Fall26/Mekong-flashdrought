# Data Dictionary: Mekong Delta Flash Drought Dataset (Unified 2000–2026)

**Unit:** COS40007 — Artificial Intelligence Engineering  
**Subsystem:** AI/ML Engineering Subsystem (Group 1)
**Task ID:** `SCRUM-21` (Data dictionary and documentation)  
**Dataset File:** `ai_ml/data/processed/flash_drought_dataset.parquet`  
**Total Records:** 66,198 rows (34 monitoring points × 1,947 pentads)  
**Time Coverage:** 2000-01-31 to 2026-10-01 (26.75 continuous years)  
**Storage Format:** Apache Parquet (snappy compression)  
**Version Tracking:** Git / DVC  

---

## 1. Identifiers and Metadata Columns

| Column Name | Data Type | Null Count | Description & Value Range |
| :--- | :--- | :--- | :--- |
| `point_id` | `string` | 0 | Unique spatial grid identifier formatted as `pt_<lat>_<lon>` (e.g., `pt_10.2_105.4`). |
| `lat` | `float64` | 0 | Latitude in decimal degrees (Range: 8.70 to 10.80°N). |
| `lon` | `float64` | 0 | Longitude in decimal degrees (Range: 104.80 to 106.60°E). |
| `year` | `int32` | 0 | Calendar year (2000 to 2026). |
| `pentad` | `int64` | 0 | Pentad index within the calendar year (1 to 73). |
| `start_date` | `timestamp[ns]` | 0 | Starting UTC timestamp of the 5-day pentad window. |
| `end_date` | `timestamp[ns]` | 0 | Ending UTC timestamp of the 5-day pentad window. |
| `n_days` | `int64` | 0 | Number of calendar days in pentad (5 days; 6 days for pentad 12 in leap years). |

---

## 2. Target and Label Columns

| Column Name | Data Type | Null Count | Description & Value Range |
| :--- | :--- | :--- | :--- |
| `is_onset` | `int32` | 0 | **1** if a rapid flash drought onset commences at this pentad, else **0**. |
| `onset_id` | `int32` | 0 | Sequential unique integer identifier for each distinct drought event. |
| `target_7d` | `float64` | 68 (right-censored) | **Primary ML Prediction Target:** **1** if an onset starts in $(t, t+7\text{d}]$ (pentad $t+1$ or $t+2$), else **0**. Final 2 pentads of series are `NaN` (right-censored). |

---

## 3. Predictor Feature Columns (24 Operational Predictors)

| Column Name | Data Type | Null Count | Min | Mean | Max | Unit | Description |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `rzsm` | `float64` | 0 | 0.080 | 0.372 | 0.505 | $m^3/m^3$ | Root-zone soil moisture ($0–100\text{ cm}$: $0.07L_1 + 0.21L_2 + 0.72L_3$). |
| `rzsm_lag1` | `float64` | 0 | 0.080 | 0.372 | 0.505 | $m^3/m^3$ | Root-zone soil moisture at lag 1 pentad (5 days prior). |
| `rzsm_lag2` | `float64` | 0 | 0.080 | 0.372 | 0.505 | $m^3/m^3$ | Root-zone soil moisture at lag 2 pentads (10 days prior). |
| `rzsm_lag3` | `float64` | 0 | 0.080 | 0.372 | 0.505 | $m^3/m^3$ | Root-zone soil moisture at lag 3 pentads (15 days prior). |
| `rzsm_lag4` | `float64` | 0 | 0.080 | 0.372 | 0.505 | $m^3/m^3$ | Root-zone soil moisture at lag 4 pentads (20 days prior). |
| `rzsm_lag5` | `float64` | 0 | 0.080 | 0.372 | 0.505 | $m^3/m^3$ | Root-zone soil moisture at lag 5 pentads (25 days prior). |
| `rzsm_lag6` | `float64` | 0 | 0.080 | 0.372 | 0.505 | $m^3/m^3$ | Root-zone soil moisture at lag 6 pentads (30 days prior). |
| `rzsm_diff_1p` | `float64` | 0 | -0.072 | 0.000 | 0.119 | $m^3/m^3$ | 5-day rate of change: $RZSM_t - RZSM_{t-1}$. |
| `rzsm_diff_2p` | `float64` | 0 | -0.112 | 0.000 | 0.154 | $m^3/m^3$ | 10-day rate of change: $RZSM_t - RZSM_{t-2}$. |
| `swvl1` | `float64` | 0 | 0.048 | 0.366 | 0.497 | $m^3/m^3$ | Topsoil layer 1 moisture ($0–7\text{ cm}$). |
| `swvl1_lag1` | `float64` | 0 | 0.048 | 0.366 | 0.497 | $m^3/m^3$ | Topsoil layer 1 moisture at lag 1 pentad. |
| `swvl1_lag2` | `float64` | 0 | 0.048 | 0.366 | 0.497 | $m^3/m^3$ | Topsoil layer 1 moisture at lag 2 pentads. |
| `swvl1_lag3` | `float64` | 0 | 0.048 | 0.366 | 0.497 | $m^3/m^3$ | Topsoil layer 1 moisture at lag 3 pentads. |
| `rain_7d` | `float64` | 0 | 0.003 | 39.905 | 280.261 | $mm$ | Backward rolling 7-day cumulative precipitation. |
| `rain_14d` | `float64` | 0 | 0.006 | 79.864 | 430.486 | $mm$ | Backward rolling 14-day cumulative precipitation. |
| `rain_30d` | `float64` | 0 | 0.063 | 170.702 | 629.627 | $mm$ | Backward rolling 30-day cumulative precipitation. |
| `t2m_c` | `float64` | 0 | 22.092 | 26.957 | 32.627 | $^\circ C$ | Mean 2-meter air temperature over pentad. |
| `t2m_anomaly` | `float64` | 0 | -3.432 | 0.145 | 4.218 | $^\circ C$ | Temperature anomaly relative to 2000–2014 pentad climatology. |
| `vpd_proxy` | `float64` | 0 | 0.551 | 3.785 | 12.054 | $^\circ C$ | Vapor pressure deficit proxy ($T_{2m} - D_{2m}$). |
| `ssrd_mj` | `float64` | 0 | 22.048 | 90.543 | 145.063 | $MJ/m^2$ | Accumulated surface solar radiation downwards. |
| `wind_ms` | `float64` | 0 | 0.766 | 2.731 | 9.190 | $m/s$ | Mean 10-meter wind speed: $\sqrt{u_{10}^2 + v_{10}^2}$. |
| `oni_lag1` | `float64` | 0 | -1.760 | 0.001 | 2.590 | $^\circ C$ | NOAA Oceanic Niño Index (SST anomaly), lagged 1 month. |
| `pentad_sin` | `float64` | 0 | -1.000 | -0.001 | 1.000 | --- | Sine cyclic encoding of pentad ($2\pi \cdot \text{pentad} / 73$). |
| `pentad_cos` | `float64` | 0 | -1.000 | -0.004 | 1.000 | --- | Cosine cyclic encoding of pentad ($2\pi \cdot \text{pentad} / 73$). |
| `rzsm_spatial_anomaly`| `float64` | 0 | -0.218 | 0.000 | 0.186 | $m^3/m^3$ | Departure from domain-wide regional mean at pentad $t$. |
| `dist_coast_km` | `float64` | 0 | 0.0 | 48.7 | 124.5 | $km$ | Shortest distance to the coastline. |
| `is_coastal` | `int64` | 0 | 0 | 0.235 | 1 | $\{0, 1\}$ | Binary indicator: 1 = Coastal zone ($\le 35\text{ km}$), 0 = Inland. |
