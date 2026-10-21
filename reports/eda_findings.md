# Key Findings from Exploratory Data Analysis (SCRUM-19)

### 1. Pronounced Seasonal Asymmetry
*   Root-zone soil moisture demonstrates a stark bimodal hydrological regime:
    - **Dry Season (Dec–Apr):** Drops steadily from ~0.20 to a nadir of ~0.08 $m^3/m^3$ in March–April.
    - **Wet Season (May–Nov):** Recharges rapidly to 0.28–0.34 $m^3/m^3$.
*   *Pipeline Impact:* Feature engineering must include seasonal harmonics (sin/cos of DOY) and pentad-relative anomaly features to allow models to recognize seasonal context.

### 2. Multi-day Rainfall Lag Response
*   Cross-correlation analysis demonstrates that root-zone soil moisture responds to cumulative rainfall over a 7 to 30 day window rather than instantaneous hourly rainfall.
*   *Pipeline Impact:* The model requires multi-scale backward accumulation features: 7-day, 14-day, and 30-day antecedent precipitation indices.

### 3. Coastal vs. Inland Divergence
*   Inland points exhibit larger seasonal temperature extremes and higher sensitivity to rapid desiccation compared to coastal points, which are buffered by marine air and tidal inundation.
*   *Pipeline Impact:* Geographic coordinates (lat, lon) and regional categorization (Coast vs. Inland) must be included as features and used for subgroup evaluation in Sprint 2.

### 4. ENSO / Synoptic Teleconnection
*   Historical dry extremes (2015–2016, 2019–2020) correspond to oceanic positive sea-surface temperature anomalies in the Niño 3.4 region.
*   *Pipeline Impact:* Integrating NOAA's ONI (Oceanic Niño Index) with appropriate operational lag is essential for medium-range predictive skill.
