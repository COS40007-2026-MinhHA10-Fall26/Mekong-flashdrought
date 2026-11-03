"""Interactive province / district flash-drought risk map (standalone Leaflet HTML).

Shows the grid-point predictions on real administrative borders: 2025 provinces,
pre-2025 provinces and pre-2025 districts, with a pentad slider.

Usage (writes reports/maps/region_risk_map.html and region_risk_<level>.csv):
    python -m flashdrought.gis.risk_map
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from flashdrought.config import get_project_root
from flashdrought.gis.boundaries import BOUNDARIES_DIR, LEVELS, load_regions
from flashdrought.gis.regions import (
    LOW_COVERAGE_KM,
    NO_DATA_KM,
    aggregate_all_levels,
    aggregate_predictions,
    build_point_weights,
    risk_bins,
)

MAPS_DIR = get_project_root() / "reports" / "maps"

TIER_COLORS = {"LOW": "#27ae60", "MEDIUM": "#f39c12", "HIGH": "#e74c3c", "NO_DATA": "#b0b7bf"}


def _layer_payload(
    preds: pd.DataFrame, boundaries_dir: Path, key: str, times: pd.DataFrame, bins: tuple[float, float]
) -> dict:
    spec = LEVELS[key]
    regions = load_regions(key, boundaries_dir)
    agg = aggregate_predictions(preds, build_point_weights(preds, regions, spec.id_col), bins)
    agg = times.merge(agg, on=["year", "pentad"], how="left")
    # probabilities stored as integer basis points (1 = 0.01%) to keep the HTML small; -1 = no data
    vals, maxv = {}, {}
    for rid, g in agg.groupby("region_id"):
        g = g.set_index("t").reindex(range(len(times)))
        vals[rid] = [int(round(v * 10000)) if pd.notna(v) else -1 for v in g.prob_mean]
        maxv[rid] = [int(round(v * 10000)) if pd.notna(v) else -1 for v in g.prob_max]
    cov = agg.drop_duplicates("region_id").set_index("region_id")[["coverage", "n_points_inside", "nearest_point_km"]]
    regions = regions.rename(columns={spec.id_col: "rid", spec.name_col: "name"})
    for c in ("coverage", "n_points_inside", "nearest_point_km"):
        regions[c] = regions.rid.map(cov[c])
    regions["geometry"] = regions.geometry.simplify(0.0005, preserve_topology=True)
    return {"label": spec.label, "geojson": json.loads(regions.to_json(drop_id=True)), "mean": vals, "max": maxv}


def generate_region_risk_map(
    predictions_csv: Path, output_html: Path, boundaries_dir: Path = BOUNDARIES_DIR
) -> Path:
    """Write the province/district risk map HTML and return its path."""
    preds = pd.read_csv(predictions_csv)
    times = (preds[["year", "pentad", "start_date", "end_date"]].drop_duplicates(["year", "pentad"])
             .sort_values(["year", "pentad"]).reset_index(drop=True))
    times["t"] = times.index
    bins = risk_bins()
    layers = {k: _layer_payload(preds, Path(boundaries_dir), k, times, bins) for k in LEVELS}

    # open on the pentad with the highest Delta-wide risk in the 2020 drought (fallback: latest)
    delta = preds.groupby(["year", "pentad"]).prob_flash_drought.mean().reset_index()
    d2020 = delta[delta.year == 2020]
    start = d2020.loc[d2020.prob_flash_drought.idxmax()] if len(d2020) else delta.iloc[-1]
    t0 = int(times.index[(times.year == start.year) & (times.pentad == start.pentad)][0])

    points = preds.drop_duplicates("point_id")[["point_id", "lat", "lon"]].round(3).to_dict("records")
    payload = {
        "times": times[["year", "pentad", "start_date", "end_date"]].astype(str).values.tolist(),
        "layers": layers, "points": points, "t0": t0, "colors": TIER_COLORS,
        "bins": [b * 10000 for b in bins],
    }
    html = TEMPLATE.replace("__DATA__", json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
    html = html.replace("__HIGH__", f"{bins[1] * 100:.3g}").replace("__MED__", f"{bins[0] * 100:.3g}")
    html = html.replace("__LOWKM__", f"{LOW_COVERAGE_KM:.0f}").replace("__NODATAKM__", f"{NO_DATA_KM:.0f}")
    output_html = Path(output_html)
    output_html.parent.mkdir(parents=True, exist_ok=True)
    output_html.write_text(html, encoding="utf-8")
    return output_html


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Mekong Delta Flash-Drought Risk by Province and District</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>
  html,body{margin:0;height:100%;font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:#1e293b}
  #map{position:absolute;inset:0;background:#e5e9ec}
  .panel{position:absolute;z-index:1000;background:rgba(255,255,255,.96);border-radius:8px;box-shadow:0 4px 14px rgba(0,0,0,.15);padding:12px 14px;font-size:13px}
  #ctrl{top:12px;left:56px;width:340px;max-width:calc(100vw - 90px)}
  #ctrl h2{margin:0 0 4px;font-size:15px}
  #ctrl .sub{margin:0 0 10px;color:#64748b;font-size:12px;line-height:1.4}
  #ctrl label.lvl{display:block;margin:2px 0;cursor:pointer}
  .row{display:flex;align-items:center;gap:6px;margin-top:8px}
  .row input[type=range]{flex:1}
  button{border:1px solid #cbd5e1;background:#fff;border-radius:5px;padding:2px 8px;cursor:pointer;font-size:13px}
  #date{font-weight:600;margin-top:6px}
  #summary{color:#475569;font-size:12px;margin-top:2px}
  #legend{bottom:22px;right:12px;width:230px}
  #legend .sw{display:inline-block;width:14px;height:14px;border-radius:3px;margin-right:6px;vertical-align:-2px}
  #legend div{margin:3px 0}
  #legend .note{color:#64748b;font-size:11px;margin-top:8px;line-height:1.35}
  .leaflet-tooltip.rt{font-size:12px;line-height:1.4}
  .rt b{font-size:13px}
  @media (max-width:600px){#legend{display:none}}
</style>
</head>
<body>
<div id="map"></div>
<div class="panel" id="ctrl">
  <h2>Flash-drought onset risk (next 7 days)</h2>
  <p class="sub">Calibrated model probabilities from 34 ERA5-Land grid points, averaged over each region by area.</p>
  <div id="levels"></div>
  <div class="row"><button id="prev" title="Previous pentad">&#9664;</button><input id="slider" type="range" min="0" step="1"/><button id="next" title="Next pentad">&#9654;</button><button id="play">Play</button></div>
  <div id="date"></div>
  <div id="summary"></div>
  <div class="row"><label><input type="checkbox" id="showpts"/> Show grid points</label></div>
</div>
<div class="panel" id="legend">
  <div><b>Risk tier</b> (region average)</div>
  <div><span class="sw" style="background:#e74c3c"></span>High: __HIGH__% or more (model alert threshold)</div>
  <div><span class="sw" style="background:#f39c12"></span>Medium: __MED__% to __HIGH__%</div>
  <div><span class="sw" style="background:#27ae60"></span>Low: under __MED__%</div>
  <div><span class="sw" style="background:#b0b7bf"></span>No data</div>
  <div><span class="sw" style="border:2px dashed #334155;background:#fff;width:10px;height:10px"></span>Low coverage: no grid point within __LOWKM__ km</div>
  <div class="note">Boundaries: OCHA / Government of Viet Nam via geoBoundaries (CC BY 3.0 IGO); unit names from the official list (dvhcvn, March 2025). Provinces merged and the district level was abolished on 1 July 2025; district and pre-2025 province borders are shown because they match the 2000–2025 study period. Regions more than __NODATAKM__ km from any grid point are not estimated.</div>
</div>
<script>
const D = __DATA__;
const map = L.map('map', {zoomSnap: 0.25}).setView([9.9, 105.8], 8);
// Esri basemaps: no API key and no referrer needed, so they also work when the file is opened locally
const ESRI = 'https://server.arcgisonline.com/ArcGIS/rest/services/';
const esriAttr = 'Tiles &copy; Esri &mdash; Esri, HERE, Garmin, &copy; OpenStreetMap contributors';
const lightGray = L.tileLayer(ESRI + 'Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}',
  {attribution: esriAttr, maxZoom: 16}).addTo(map);
const street = L.tileLayer(ESRI + 'World_Street_Map/MapServer/tile/{z}/{y}/{x}', {attribution: esriAttr, maxZoom: 19});
const satellite = L.tileLayer(ESRI + 'World_Imagery/MapServer/tile/{z}/{y}/{x}', {attribution: esriAttr, maxZoom: 19});
// place-name labels drawn above the coloured regions
map.createPane('labels');
map.getPane('labels').style.zIndex = 650;
map.getPane('labels').style.pointerEvents = 'none';
const labels = L.tileLayer(ESRI + 'Canvas/World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}',
  {pane: 'labels', maxZoom: 16}).addTo(map);
L.control.layers({'Light gray': lightGray, 'Street map': street, 'Satellite': satellite},
                 {'Place names': labels}, {position: 'topright'}).addTo(map);

const tierOf = v => v < 0 ? 'NO_DATA' : v >= D.bins[1] ? 'HIGH' : v >= D.bins[0] ? 'MEDIUM' : 'LOW';
const pct = v => v < 0 ? 'n/a' : (v / 100).toFixed(2) + '%';
let level = 'province_2025', t = D.t0, layer = null, timer = null;

const levelsEl = document.getElementById('levels');
Object.entries(D.layers).forEach(([k, L0]) => {
  levelsEl.insertAdjacentHTML('beforeend',
    `<label class="lvl"><input type="radio" name="lvl" value="${k}" ${k === level ? 'checked' : ''}/> ${L0.label}, ${L0.geojson.features.length} units</label>`);
});
levelsEl.addEventListener('change', e => { level = e.target.value; draw(); });

function style(f) {
  const p = f.properties, v = D.layers[level].mean[p.rid][t];
  const low = p.coverage === 'low';
  return {fillColor: D.colors[tierOf(v)], fillOpacity: low ? 0.45 : 0.75,
          color: low ? '#334155' : '#ffffff', weight: low ? 1.5 : 1, dashArray: low ? '4 3' : null};
}
function tip(f) {
  const p = f.properties, Ld = D.layers[level], v = Ld.mean[p.rid][t], mx = Ld.max[p.rid][t];
  const parent = level === 'district_pre2025' ? `District of ${p.province} (now ${p.province_2025} province)`
               : level === 'province_2025' ? `Merged from: ${p.former_provinces}`
               : `Since July 2025: part of ${p.province_2025}`;
  return `<div class="rt"><b>${p.name}</b><br>${parent}<br>`
       + `Risk: <b>${tierOf(v).replace('_', ' ')}</b> — average ${pct(v)}, highest point ${pct(mx)}<br>`
       + `Grid points inside: ${p.n_points_inside}; nearest: ${p.nearest_point_km} km (coverage: ${p.coverage})</div>`;
}
function draw() {
  if (layer) map.removeLayer(layer);
  layer = L.geoJSON(D.layers[level].geojson, {style,
    onEachFeature: (f, l) => l.bindTooltip(() => tip(f), {sticky: true, className: 'rt'})}).addTo(map);
  if (ptsOn) ptsLayer.bringToFront();
  update();
}
function update() {
  layer.setStyle(style);
  const [y, p, s, e] = D.times[t];
  document.getElementById('date').textContent = `Pentad ${p}, ${y}  (${s} to ${e})`;
  const vals = Object.values(D.layers[level].mean).map(a => a[t]);
  const n = k => vals.filter(v => tierOf(v) === k).length;
  document.getElementById('summary').textContent =
    `${n('HIGH')} high, ${n('MEDIUM')} medium, ${n('LOW')} low of ${vals.length} regions`;
  slider.value = t;
}
const slider = document.getElementById('slider');
slider.max = D.times.length - 1;
slider.addEventListener('input', e => { t = +e.target.value; update(); });
document.getElementById('prev').onclick = () => { t = Math.max(0, t - 1); update(); };
document.getElementById('next').onclick = () => { t = Math.min(D.times.length - 1, t + 1); update(); };
document.getElementById('play').onclick = e => {
  if (timer) { clearInterval(timer); timer = null; e.target.textContent = 'Play'; return; }
  e.target.textContent = 'Pause';
  timer = setInterval(() => { t = (t + 1) % D.times.length; update(); }, 400);
};
const ptsLayer = L.layerGroup(D.points.map(q => L.circleMarker([q.lat, q.lon],
  {radius: 3.5, color: '#0f172a', weight: 1, fillColor: '#fff', fillOpacity: 1}).bindTooltip(q.point_id)));
let ptsOn = false;
document.getElementById('showpts').onchange = e => {
  ptsOn = e.target.checked; ptsOn ? ptsLayer.addTo(map) : map.removeLayer(ptsLayer);
};
draw();
</script>
</body>
</html>
"""


def main() -> None:
    """Command-line entry point."""
    ap = argparse.ArgumentParser(description="Province / district flash-drought risk map")
    ap.add_argument("--predictions", type=Path, default=MAPS_DIR / "risk_map_predictions.csv")
    ap.add_argument("--boundaries", type=Path, default=BOUNDARIES_DIR)
    ap.add_argument("--out", type=Path, default=MAPS_DIR)
    a = ap.parse_args()
    html = generate_region_risk_map(a.predictions, a.out / "region_risk_map.html", a.boundaries)
    csvs = aggregate_all_levels(a.predictions, a.out, a.boundaries)
    print(f"Map: {html}")
    for k, p in csvs.items():
        print(f"{k}: {p}")


if __name__ == "__main__":
    main()
