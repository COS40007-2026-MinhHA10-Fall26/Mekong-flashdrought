"""Interactive Leaflet/Folium drought risk map generator for the Mekong Delta.

Generates a standalone, watermark-free interactive Leaflet risk map (risk_map.html)
using Esri World Street Map, OpenStreetMap, and Esri World Imagery layers (no API key required).
Displays all 34 monitoring stations with calibrated 7-day flash drought probabilities,
hydrological indicators, and alert statuses in full academic English.
"""

from pathlib import Path

import pandas as pd


def generate_interactive_risk_map(
    predictions_csv: Path,
    output_html: Path,
) -> Path:
    """Generate a clean, watermark-free interactive HTML map of Mekong Delta flash drought risk.

    Uses Esri World Street Map, OpenStreetMap, and Esri World Imagery tiles (zero API key required)
    with custom styled markers, interactive popups, and layer controls in full English.

    Args:
        predictions_csv: Path to 'risk_map_predictions.csv'.
        output_html: Destination HTML path ('risk_map.html').

    Returns:
        Path: Destination HTML path.
    """
    df = pd.read_csv(predictions_csv)
    # Take the latest available pentad for each point to display current operational risk state
    latest_df = df.sort_values(["year", "pentad"]).groupby("point_id").last().reset_index()

    markers_js = []
    for row in latest_df.itertuples():
        prob = float(getattr(row, "prob_flash_drought", 0.0))
        lat = float(row.lat)
        lon = float(row.lon)
        pid = str(row.point_id)
        year = int(getattr(row, "year", 2026))
        pentad = int(getattr(row, "pentad", 55))
        start_d = str(getattr(row, "start_date", ""))
        end_d = str(getattr(row, "end_date", ""))

        rzsm_val = getattr(row, "rzsm", None)
        rzsm_str = f"{float(rzsm_val):.3f} m³/m³" if pd.notna(rzsm_val) else "N/A"

        if prob >= 0.02:
            color = "#e74c3c"
            badge = "HIGH RISK (ALERT)"
            badge_class = "badge-high"
        elif prob >= 0.01:
            color = "#f39c12"
            badge = "MODERATE (WATCH)"
            badge_class = "badge-mod"
        else:
            color = "#27ae60"
            badge = "LOW (NORMAL)"
            badge_class = "badge-low"

        popup_content = (
            f"<div class='station-popup'>"
            f"<h4>Monitoring Station: {pid}</h4>"
            f"<p class='meta'>Coordinates: <b>{lat:.2f}°N, {lon:.2f}°E</b></p>"
            f"<p class='meta'>Window: Pentad {pentad}/{year} ({start_d[:10]} to {end_d[:10]})</p>"
            f"<hr/>"
            f"<div class='status-row'><span class='badge {badge_class}'>{badge}</span></div>"
            f"<table class='popup-table'>"
            f"<tr><td>Calibrated Probability:</td><td><b>{prob * 100:.2f}%</b></td></tr>"
            f"<tr><td>Root-Zone Soil Moisture:</td><td><b>{rzsm_str}</b></td></tr>"
            f"<tr><td>Forecast Lead Horizon:</td><td><b>7 Days (1–2 Pentads)</b></td></tr>"
            f"</table>"
            f"</div>"
        )

        markers_js.append(
            f"L.circleMarker([{lat}, {lon}], {{"
            f"radius: 9, fillColor: '{color}', color: '#ffffff', weight: 2, opacity: 1, fillOpacity: 0.85"
            f"}}).bindPopup(`{popup_content}`).addTo(stationsLayer);"
        )

    markers_block = "\n    ".join(markers_js)

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <title>Mekong Delta Flash Drought Early Warning Risk Map (2000-2026)</title>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
    <style>
        body, html {{ margin: 0; padding: 0; height: 100%; font-family: 'Inter', sans-serif; }}
        #map {{ width: 100%; height: 100%; background: #e5e9ec; }}
        
        .header-panel {{
            position: absolute;
            top: 15px;
            left: 60px;
            background: rgba(255, 255, 255, 0.95);
            backdrop-filter: blur(8px);
            padding: 10px 18px;
            border-radius: 8px;
            box-shadow: 0 4px 14px rgba(0,0,0,0.15);
            z-index: 1000;
            max-width: 480px;
        }}
        .header-panel h2 {{ margin: 0 0 4px 0; font-size: 15px; color: #1e293b; font-weight: 700; }}
        .header-panel p {{ margin: 0; font-size: 11.5px; color: #64748b; line-height: 1.4; }}
        
        .legend {{
            position: absolute;
            bottom: 25px;
            right: 20px;
            background: rgba(255, 255, 255, 0.96);
            backdrop-filter: blur(8px);
            padding: 14px 18px;
            border-radius: 8px;
            box-shadow: 0 4px 14px rgba(0,0,0,0.15);
            z-index: 1000;
            font-size: 12px;
            color: #1e293b;
        }}
        .legend-title {{ font-weight: 700; font-size: 12.5px; margin-bottom: 8px; color: #0f172a; }}
        .legend-item {{ display: flex; align-items: center; margin-bottom: 6px; }}
        .legend-dot {{ width: 13px; height: 13px; border-radius: 50%; border: 2px solid white; box-shadow: 0 1px 3px rgba(0,0,0,0.3); margin-right: 8px; flex-shrink: 0; }}
        .legend-note {{ font-size: 10.5px; color: #94a3b8; margin-top: 8px; border-top: 1px solid #e2e8f0; padding-top: 6px; }}

        .station-popup h4 {{ margin: 0 0 4px 0; font-size: 14px; color: #0f172a; font-weight: 700; }}
        .station-popup .meta {{ margin: 0 0 3px 0; font-size: 11px; color: #64748b; }}
        .station-popup hr {{ border: 0; border-top: 1px solid #e2e8f0; margin: 8px 0; }}
        .badge {{ display: inline-block; padding: 4px 10px; border-radius: 12px; font-size: 10.5px; font-weight: 700; color: white; }}
        .badge-high {{ background: #e74c3c; }}
        .badge-mod {{ background: #f39c12; }}
        .badge-low {{ background: #27ae60; }}
        .popup-table {{ width: 100%; font-size: 11px; margin-top: 8px; border-collapse: collapse; }}
        .popup-table td {{ padding: 3px 0; color: #334155; }}
        .popup-table td:last-child {{ text-align: right; color: #0f172a; }}
    </style>
</head>
<body>
    <div class="header-panel">
        <h2>Mekong Delta Flash Drought Early Warning System</h2>
        <p>AI/ML 7-Day Lead Prediction · 34 Gridded ERA5-Land Stations (2000–2026)</p>
    </div>

    <div id="map"></div>

    <div class="legend">
        <div class="legend-title">Flash Drought Risk (Calibrated)</div>
        <div class="legend-item"><span class="legend-dot" style="background: #e74c3c;"></span><b>High Risk</b> (&ge; 2.0%)</div>
        <div class="legend-item"><span class="legend-dot" style="background: #f39c12;"></span><b>Moderate Risk</b> (1.0% - 2.0%)</div>
        <div class="legend-item"><span class="legend-dot" style="background: #27ae60;"></span><b>Low / Normal</b> (&lt; 1.0%)</div>
        <div class="legend-note">Regional Climatological Prevalence: ~0.7%</div>
    </div>

    <script>
        var esriStreet = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{{z}}/{{y}}/{{x}}', {{
            maxZoom: 18,
            attribution: 'Tiles &copy; <a href="https://www.esri.com/">Esri</a>'
        }});

        var osm = L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
            maxZoom: 18,
            attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        }});

        var esriSat = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{{z}}/{{y}}/{{x}}', {{
            maxZoom: 18,
            attribution: 'Tiles &copy; Esri'
        }});

        var map = L.map('map', {{
            center: [9.85, 105.75],
            zoom: 8,
            layers: [esriStreet]
        }});

        var baseMaps = {{
            "Esri Street Map": esriStreet,
            "OpenStreetMap Standard": osm,
            "Esri World Satellite Imagery": esriSat
        }};

        var stationsLayer = L.layerGroup().addTo(map);

        {markers_block}

        var overlayMaps = {{
            "34 Monitoring Stations": stationsLayer
        }};

        L.control.layers(baseMaps, overlayMaps, {{ position: 'topright' }}).addTo(map);
    </script>
</body>
</html>
"""
    output_html.parent.mkdir(parents=True, exist_ok=True)
    output_html.write_text(html_content, encoding="utf-8")
    return output_html


# Backward-compatibility alias
generate_folium_reference_map = generate_interactive_risk_map


if __name__ == "__main__":
    from flashdrought.config import ProjectConfig

    cfg = ProjectConfig()
    maps_dir = cfg.reports_dir / "maps"
    pred_csv = maps_dir / "risk_map_predictions.csv"
    if not pred_csv.exists():
        pred_csv = maps_dir / "risk_map_predictions_test.csv"

    if pred_csv.exists():
        generate_interactive_risk_map(pred_csv, maps_dir / "risk_map.html")
