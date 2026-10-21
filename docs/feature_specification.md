# Feature Specification Document (SCRUM-20)

**Unit:** COS40007 — Artificial Intelligence Engineering  
**Subsystem:** AI/ML Engineering Subsystem (Group 1)
**Task ID:** `SCRUM-20` (Feature specification & engineering)  

---

## 1. Overview and Scientific Rationale

Flash droughts are characterized by a rapid reduction in root-zone soil moisture driven by below-normal precipitation combined with abnormally high atmospheric evaporative demand (Otkin et al., 2018; Yuan et al., 2023). Predicting the onset of flash droughts **up to 7 days ahead (1–2 pentads)** requires capturing multi-scale physical processes:

1. **Hydrological Soil Memory & Inertia:** Antecedent root-zone soil moisture states ($0–100\text{ cm}$) across multiple past pentads (lags 1 through 6, representing 5 to 30 days past).
2. **Soil Desiccation Velocity:** 5-day and 10-day differences in soil moisture ($RZSM_t - RZSM_{t-1}$ and $RZSM_t - RZSM_{t-2}$) capturing rapid dry-down rates.
3. **Cumulative Precipitation Deficits:** Multi-window backward rolling rainfall accumulations (7, 14, and 30 days).
4. **Atmospheric Drying Capacity:** 2-meter air temperature anomalies relative to the stationary climatological baseline, vapor pressure deficit proxy (dewpoint depression: $T_{2m} - D_{2m}$), downward solar radiation flux, and wind speed.
5. **Macro-Climatic Teleconnections:** NOAA Oceanic Niño Index (ONI), lagged by 1 full month to reflect real-world operational forecast availability.
6. **Phenological Seasonality:** Harmonic cyclic encodings ($\sin, \cos$ of pentad index) capturing regular tropical monsoon seasonal cycles.
7. **Spatial and Agro-Ecological Context:** Geographic coordinates, distance to the coastline, and coastal versus inland binary classification.

---

## 2. Feature Definitions and Engineering Specifications

| Feature Name | Definition / Formula | Source Variable & Level | Temporal Aggregation / Lookback | Unit | Leakage Safeguard |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `rzsm` | Depth-weighted root-zone soil moisture ($0.07L_1 + 0.21L_2 + 0.72L_3$) | ERA5-Land swvl1, swvl2, swvl3 | Pentad mean at $t$ | $m^3/m^3$ | Computed at observation time $t$ |
| `rzsm_lag1` to `rzsm_lag6` | Historical root-zone soil moisture at $t-1, \dots, t-6$ | `rzsm` | Lags 1 to 6 pentads (5 to 30 days past) | $m^3/m^3$ | Purely past data ($\le t-1$) |
| `swvl1_lag1` to `swvl1_lag3` | Historical topsoil moisture at $t-1, \dots, t-3$ | `swvl1` | Lags 1 to 3 pentads (5 to 15 days past) | $m^3/m^3$ | Purely past data ($\le t-1$) |
| `rzsm_diff_1p` | 5-day rate of change: $RZSM_t - RZSM_{t-1}$ | `rzsm` | Difference over 1 pentad | $m^3/m^3 / 5\text{d}$ | Current minus past |
| `rzsm_diff_2p` | 10-day rate of change: $RZSM_t - RZSM_{t-2}$ | `rzsm` | Difference over 2 pentads | $m^3/m^3 / 10\text{d}$ | Current minus past |
| `rain_7d` | 7-day cumulative rainfall | ERA5-Land total_precipitation | Backward rolling 7 calendar days to end of pentad $t$ | $mm$ | Ends strictly at last day of pentad $t$ |
| `rain_14d` | 14-day cumulative rainfall | ERA5-Land total_precipitation | Backward rolling 14 calendar days | $mm$ | Ends strictly at last day of pentad $t$ |
| `rain_30d` | 30-day cumulative rainfall | ERA5-Land total_precipitation | Backward rolling 30 calendar days | $mm$ | Ends strictly at last day of pentad $t$ |
| `t2m_c` | Pentad mean 2-meter air temperature | ERA5-Land 2m_temperature | Mean at pentad $t$ ($K - 273.15$) | $^\circ C$ | Observation time $t$ |
| `t2m_anomaly` | Temperature departure: $T2M_t - \mu_{T2M, \text{pentad}}^{\text{Train}}$ | `t2m_c` vs. baseline climatology | Pentad anomaly relative to 2000–2014 baseline | $^\circ C$ | Baseline fit **only** on Train split |
| `vpd_proxy` | Vapor pressure deficit proxy: $\max(0, T2M_t - D2M_t)$ | ERA5-Land 2m_temp, 2m_dewpoint | Mean at pentad $t$ | $^\circ C$ | Higher value = drier air / higher evaporative demand |
| `ssrd_mj` | Total surface solar radiation downwards | ERA5-Land ssrd | Sum over pentad ($J/m^2 \to MJ/m^2$) | $MJ/m^2$ | Observation time $t$ |
| `wind_ms` | 10-meter wind speed: $\sqrt{u_{10}^2 + v_{10}^2}$ | ERA5-Land u10, v10 | Mean at pentad $t$ | $m/s$ | Observation time $t$ |
| `oni_lag1` | NOAA CPC Oceanic Niño Index (3-month SST anomaly) | NOAA CPC ONI table | Backward 1-month lag relative to observation month | $^\circ C$ | Strictly lagged by 1 month to match NOAA public release schedule |
| `pentad_sin`, `pentad_cos` | Cyclic seasonal harmonic: $\sin, \cos(2\pi \cdot \text{pentad} / 73)$ | Pentad index within year | Cyclic harmonic encoding | $[-1, 1]$ | Deterministic calendar function |
| `rzsm_spatial_anomaly` | Departure from domain spatial average at pentad $t$ | `rzsm` across all 34 stations | Cross-sectional spatial anomaly | $m^3/m^3$ | Synchronous across spatial network at time $t$ |
| `dist_coast_km` | Shortest distance to the coastline | Geographic boundary analysis | Static spatial attribute | $km$ | Station coordinate |
| `is_coastal` | Binary indicator: 1 = Coastal zone ($\le 35\text{ km}$), 0 = Inland | Geographic boundary analysis | Static binary flag | $\{0, 1\}$ | Fixed classification |

---

## 3. Data Leakage Prevention Audit

1. **Temporal Separation:** No feature computation utilizes observations from future times $> t$.
2. **Rolling Rainfall Windows:** Rolling rainfall accumulations are computed strictly looking backward from the final midnight timestamp of pentad $t$.
3. **Climatological Baselines:** All reference distributions (soil moisture quantiles, temperature means) are fitted **exclusively on the Train partition (2000–2014)** and frozen. They are then applied forward to Validation (2015–2018) and Test (2019–2026).
4. **Operational Teleconnection Lag:** The NOAA ONI index is lagged by at least 1 month, mirroring real-world public release schedules.
