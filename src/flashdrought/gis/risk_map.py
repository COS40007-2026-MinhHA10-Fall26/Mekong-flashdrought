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
    map_risk_bins,
)

MAPS_DIR = get_project_root() / "reports" / "maps"

TIER_COLORS = {"LOW": "#4d8b6f", "MEDIUM": "#d97706", "HIGH": "#c0392b", "NO_DATA": "#b0b7bf"}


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


def _resolve_focus_index(
    preds: pd.DataFrame,
    times: pd.DataFrame,
    focus: str,
    meta_path: Path | None = None,
    med_cut: float = 0.01,
) -> tuple[int, int, dict[int, int], int]:
    """Return (t0_initial, t_latest_batch, peaks_by_year, t_2020_peak) indices inside ``times``."""
    by_pentad = preds.groupby(["year", "pentad"], as_index=False)["prob_flash_drought"].agg(
        mean="mean", max="max"
    )
    peaks: dict[int, int] = {}
    for yr in (2026, 2024, 2023, 2020, 2019):
        sub = by_pentad[by_pentad["year"] == yr]
        if len(sub):
            pk = sub.sort_values(["max", "mean", "pentad"], ascending=[False, False, True]).iloc[0]
            hit = times.index[(times.year == pk["year"]) & (times.pentad == pk["pentad"])]
            if len(hit):
                peaks[yr] = int(hit[0])

    t_peak2020 = peaks.get(2020, int(len(times) - 1))
    t_latest = int(len(times) - 1)
    t_batch_focus = t_latest
    if meta_path is not None and meta_path.exists():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            by, bp = meta.get("batch_peak_year"), meta.get("batch_peak_pentad")
            hit = times.index[(times.year == by) & (times.pentad == bp)]
            if len(hit):
                t_batch_focus = int(hit[0])
        except (OSError, ValueError, TypeError):
            pass

    if focus == "2020_peak":
        return t_peak2020, t_latest, peaks, t_peak2020

    # Open on Latest batch focus if it has any active alert; otherwise show the most recent drought peak
    # so wet-season baselines (e.g., Dec 2025) don't hide historical events on first load.
    batch_row = times.iloc[t_batch_focus]
    batch_max = by_pentad.loc[
        (by_pentad["year"] == batch_row.year) & (by_pentad["pentad"] == batch_row.pentad), "max"
    ]
    has_latest_alert = bool(len(batch_max) and float(batch_max.iloc[0]) >= med_cut)
    t0 = t_batch_focus if has_latest_alert or not peaks else next(iter(peaks.values()))
    return t0, t_latest, peaks, t_peak2020


def generate_region_risk_map(
    predictions_csv: Path,
    output_html: Path,
    boundaries_dir: Path = BOUNDARIES_DIR,
    focus: str = "latest",
) -> Path:
    """Write the province/district risk map HTML and return its path."""
    predictions_csv = Path(predictions_csv)
    preds = pd.read_csv(predictions_csv)
    times = (preds[["year", "pentad", "start_date", "end_date"]].drop_duplicates(["year", "pentad"])
             .sort_values(["year", "pentad"]).reset_index(drop=True))
    times["t"] = times.index
    bins = map_risk_bins()
    layers = {k: _layer_payload(preds, Path(boundaries_dir), k, times, bins) for k in LEVELS}

    meta_path = predictions_csv.parent / "risk_map_meta.json"
    t0, t_latest, peaks, t_peak2020 = _resolve_focus_index(preds, times, focus, meta_path, med_cut=bins[0])

    points = preds.drop_duplicates("point_id")[["point_id", "lat", "lon"]].round(3).to_dict("records")
    payload = {
        "times": times[["year", "pentad", "start_date", "end_date"]].astype(str).values.tolist(),
        "layers": layers,
        "points": points,
        "t0": t0,
        "tLatest": t_latest,
        "peaks": peaks,
        "tPeak2020": t_peak2020,
        "colors": TIER_COLORS,
        "bins": [round(b * 10000) for b in bins],
        "stroke": {"default": "#fafafa", "low": "#1f2933"},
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
<meta name="description" content="Interactive Mekong Delta flash-drought 7-day onset forecast map across provinces and districts."/>
<title>Mekong Delta Flash-Drought Risk Map</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>
  /* Hallmark · built: custom · genre: modern-minimal · scope: app · theme: mekong-editorial · pre-emit critique: P5 H5 E5 S5 R5 V4 · cut excessive panel clutter and unified tokens */
  :root {
    --bg-canvas: #e6eef3;
    --bg-surface: #fafafa;
    --bg-surface-soft: #f0f5f8;
    --bg-brand: #1e3a4c;
    --brand-primary: #2f5d7c;
    --accent-focus: #c9792b;
    --ink-primary: #1f2933;
    --ink-muted: #52606d;
    --ink-inverse: #fafafa;
    --border-rule: #d6e3ea;
    --border-strong: #9fb3c8;
    --panel-shadow: rgba(30, 58, 76, 0.14);
    --tier-high: #c0392b;
    --tier-med: #d97706;
    --tier-low: #4d8b6f;
    --tier-nodata: #b0b7bf;
    --font-display: Georgia, "Times New Roman", serif;
    --font-sans: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
    --space-1: 4px;
    --space-2: 8px;
    --space-3: 12px;
    --space-4: 16px;
    --space-5: 20px;
    --radius-sm: 4px;
    --radius-md: 8px;
  }
  html, body {
    margin: 0;
    height: 100%;
    overflow-x: clip;
    font-family: var(--font-sans);
    font-size: 13px;
    line-height: 1.45;
    color: var(--ink-primary);
    background: var(--bg-canvas);
  }
  #map {
    position: absolute;
    inset: 0;
    background: var(--bg-canvas);
  }
  .panel {
    position: absolute;
    z-index: 1000;
    background: var(--bg-surface);
    border: 1px solid var(--border-rule);
    border-radius: var(--radius-md);
    box-shadow: 0 4px 16px var(--panel-shadow);
    padding: var(--space-4);
    box-sizing: border-box;
  }
  #ctrl {
    top: var(--space-4);
    left: 56px;
    width: 360px;
    max-width: calc(100% - 72px);
  }
  .brand-tag {
    display: inline-block;
    padding: var(--space-1) var(--space-2);
    margin-bottom: var(--space-2);
    border-radius: var(--radius-sm);
    background: var(--bg-brand);
    color: var(--ink-inverse);
    font-family: var(--font-sans);
    font-variant-numeric: tabular-nums;
    font-size: 11px;
    font-weight: 600;
  }
  #ctrl h2 {
    margin: 0 0 var(--space-1) 0;
    font-family: var(--font-display);
    font-size: 17px;
    line-height: 1.25;
    color: var(--ink-primary);
    text-wrap: balance;
    overflow-wrap: break-word;
    min-width: 0;
  }
  #ctrl .sub {
    margin: 0 0 var(--space-3) 0;
    color: var(--ink-muted);
    font-size: 12px;
    line-height: 1.4;
  }
  #levels {
    display: flex;
    flex-direction: column;
    gap: var(--space-1);
    margin-bottom: var(--space-3);
  }
  #ctrl label.lvl {
    display: flex;
    align-items: center;
    gap: var(--space-2);
    padding: var(--space-1) var(--space-2);
    border-radius: var(--radius-sm);
    cursor: pointer;
    font-size: 12.5px;
    background: var(--bg-surface-soft);
    border: 1px solid var(--border-rule);
  }
  #ctrl label.lvl:hover {
    border-color: var(--brand-primary);
  }
  .row {
    display: flex;
    align-items: center;
    gap: var(--space-2);
    margin-top: var(--space-2);
  }
  .jump-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 5px;
    margin-top: var(--space-2);
    margin-bottom: var(--space-1);
  }
  .seg-row {
    display: flex;
    gap: 4px;
    margin-top: var(--space-2);
  }
  .seg-row button {
    flex: 1;
    font-size: 11.5px;
    padding: 4px 6px;
  }
  .row input[type=range] {
    flex: 1;
    accent-color: var(--brand-primary);
    cursor: pointer;
  }
  button {
    border: 1px solid var(--border-strong);
    background: var(--bg-surface);
    color: var(--ink-primary);
    border-radius: var(--radius-sm);
    padding: var(--space-1) var(--space-2);
    cursor: pointer;
    font-family: var(--font-sans);
    font-size: 12px;
    font-weight: 600;
    transition: background-color 120ms ease-out, border-color 120ms ease-out;
  }
  button:hover {
    background: var(--bg-surface-soft);
    border-color: var(--brand-primary);
  }
  button:active {
    transform: translateY(1px);
  }
  button:disabled {
    opacity: 0.45;
    cursor: not-allowed;
  }
  button.pill-primary {
    background: var(--brand-primary);
    color: var(--ink-inverse);
    border-color: var(--brand-primary);
  }
  button.pill-primary:hover {
    background: var(--bg-brand);
    border-color: var(--bg-brand);
  }
  button:focus-visible, input:focus-visible, label:focus-visible {
    outline: 2px solid var(--accent-focus);
    outline-offset: 2px;
  }
  #date {
    font-weight: 700;
    margin-top: var(--space-2);
    font-size: 13px;
    color: var(--ink-primary);
    font-variant-numeric: tabular-nums;
  }
  #summary {
    color: var(--ink-muted);
    font-size: 12px;
    margin-top: var(--space-1);
    font-variant-numeric: tabular-nums;
  }
  .tier-bar {
    display: flex;
    height: 6px;
    border-radius: var(--radius-sm);
    overflow: hidden;
    background: var(--border-rule);
    margin-top: var(--space-2);
    gap: 1px;
  }
  .tier-seg-high { background: var(--tier-high); }
  .tier-seg-med { background: var(--tier-med); }
  .tier-seg-low { background: var(--tier-low); }
  .pts-toggle {
    display: flex;
    align-items: center;
    gap: var(--space-2);
    font-size: 12px;
    color: var(--ink-muted);
    cursor: pointer;
  }
  #legend {
    bottom: var(--space-5);
    right: var(--space-4);
    width: 260px;
  }
  #legend .legend-title {
    font-weight: 700;
    margin-bottom: var(--space-2);
    color: var(--ink-primary);
  }
  #legend .sw {
    display: inline-block;
    width: 12px;
    height: 12px;
    border-radius: var(--radius-sm);
    margin-right: var(--space-2);
    vertical-align: -2px;
  }
  .sw-high { background: var(--tier-high); }
  .sw-med { background: var(--tier-med); }
  .sw-low { background: var(--tier-low); }
  .sw-nodata { background: var(--tier-nodata); }
  .sw-lowcov {
    border: 2px dashed var(--ink-primary);
    background: var(--bg-surface);
  }
  #legend .leg-item {
    margin: var(--space-1) 0;
    font-size: 12px;
    font-variant-numeric: tabular-nums;
  }
  #legend .note {
    color: var(--ink-muted);
    font-size: 11px;
    margin-top: var(--space-2);
    padding-top: var(--space-2);
    border-top: 1px solid var(--border-rule);
    line-height: 1.4;
  }
  .leaflet-tooltip.rt {
    font-family: var(--font-sans);
    font-size: 12px;
    line-height: 1.45;
    font-variant-numeric: tabular-nums;
  }
  .rt b {
    font-size: 13px;
  }
  @media (prefers-reduced-motion: reduce) {
    button { transition: none; }
  }
  @media (max-width: 640px) {
    #legend { display: none; }
    #ctrl { width: calc(100% - 68px); }
  }
</style>
</head>
<body>
<div id="map"></div>
<div class="panel" id="ctrl">
  <span class="brand-tag">LightGBM Warning Threshold: __HIGH__%</span>
  <h2>Flash-drought onset risk (next 7 days)</h2>
  <p class="sub">Calibrated probabilities from 34 ERA5-Land points across Mekong Delta units.</p>
  <div id="levels"></div>
  <div class="seg-row" role="group" aria-label="Region metric">
    <button id="mode-max" type="button" class="pill-primary">Region peak</button>
    <button id="mode-mean" type="button">Region average</button>
  </div>
  <div class="jump-row" id="jumps"></div>
  <div class="row">
    <button id="prev" type="button" title="Previous pentad">&#9664;</button>
    <input id="slider" type="range" min="0" step="1" aria-label="Forecast pentad slider"/>
    <button id="next" type="button" title="Next pentad">&#9654;</button>
    <button id="play" type="button">Play</button>
  </div>
  <div id="date"></div>
  <div id="summary"></div>
  <div class="tier-bar" id="tier-bar" aria-hidden="true"></div>
  <div class="row"><label class="pts-toggle"><input type="checkbox" id="showpts"/> Show 34 ERA5-Land grid points</label></div>
</div>
<div class="panel" id="legend">
  <div class="legend-title" id="leg-title">Risk tier (region peak)</div>
  <div class="leg-item"><span class="sw sw-high"></span>High: __HIGH__% or more (Warning tier)</div>
  <div class="leg-item"><span class="sw sw-med"></span>Medium: __MED__% to __HIGH__% (Advisory)</div>
  <div class="leg-item"><span class="sw sw-low"></span>Low: under __MED__%</div>
  <div class="leg-item"><span class="sw sw-nodata"></span>No data</div>
  <div class="leg-item"><span class="sw sw-lowcov"></span>Low coverage: no point within __LOWKM__ km</div>
  <div class="note">Boundaries: OCHA and Government of Viet Nam via geoBoundaries (CC BY 3.0 IGO), names from dvhcvn (March 2025). Provinces merged and districts dissolved on 1 July 2025; prior units remain selectable for the 2000 to 2026 record. Regions over __NODATAKM__ km from any grid point show No data.</div>
</div>
<script>
const D = __DATA__;
const map = L.map('map', {zoomSnap: 0.25}).setView([9.9, 105.6], 8);
const ESRI = 'https://server.arcgisonline.com/ArcGIS/rest/services/';
const esriAttr = 'Tiles: Esri, HERE, Garmin, OpenStreetMap contributors';
const lightGray = L.tileLayer(ESRI + 'Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}',
  {attribution: esriAttr, maxZoom: 16}).addTo(map);
const street = L.tileLayer(ESRI + 'World_Street_Map/MapServer/tile/{z}/{y}/{x}', {attribution: esriAttr, maxZoom: 19});
const satellite = L.tileLayer(ESRI + 'World_Imagery/MapServer/tile/{z}/{y}/{x}', {attribution: esriAttr, maxZoom: 19});
map.createPane('labels');
map.getPane('labels').style.zIndex = 650;
map.getPane('labels').style.pointerEvents = 'none';
const labels = L.tileLayer(ESRI + 'Canvas/World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}',
  {pane: 'labels', maxZoom: 16}).addTo(map);
L.control.layers({'Light gray': lightGray, 'Street map': street, 'Satellite': satellite},
                 {'Place names': labels}, {position: 'topright'}).addTo(map);

const tierOf = v => v < 0 ? 'NO_DATA' : v >= D.bins[1] ? 'HIGH' : v >= D.bins[0] ? 'MEDIUM' : 'LOW';
const pct = v => v < 0 ? 'n/a' : (v / 100).toFixed(2) + '%';
let level = 'province_2025', aggMode = 'max', t = D.t0, layer = null, timer = null;

const levelsEl = document.getElementById('levels');
Object.entries(D.layers).forEach(([k, L0]) => {
  levelsEl.insertAdjacentHTML('beforeend',
    `<label class="lvl"><input type="radio" name="lvl" value="${k}" ${k === level ? 'checked' : ''}/> ${L0.label}, ${L0.geojson.features.length} units</label>`);
});
levelsEl.addEventListener('change', e => { level = e.target.value; draw(); });

const jumpsEl = document.getElementById('jumps');
const jumpDefs = [['Latest', D.tLatest], ...Object.entries(D.peaks || {}).map(([y, idx]) => [`${y} peak`, idx])];
jumpDefs.forEach(([label, idx]) => {
  const b = document.createElement('button');
  b.type = 'button';
  b.textContent = label;
  b.dataset.t = String(idx);
  b.onclick = () => { t = idx; update(); };
  jumpsEl.appendChild(b);
});

function style(f) {
  const p = f.properties, v = D.layers[level][aggMode][p.rid][t];
  const low = p.coverage === 'low';
  return {fillColor: D.colors[tierOf(v)], fillOpacity: low ? 0.5 : 0.78,
          color: low ? D.stroke.low : D.stroke.default, weight: low ? 1.5 : 1, dashArray: low ? '4 3' : null};
}
function tip(f) {
  const p = f.properties, Ld = D.layers[level], mn = Ld.mean[p.rid][t], mx = Ld.max[p.rid][t];
  const active = aggMode === 'max' ? mx : mn;
  const parent = level === 'district_pre2025' ? `District of ${p.province} (now ${p.province_2025} province)`
               : level === 'province_2025' ? `Merged from: ${p.former_provinces}`
               : `Since July 2025: part of ${p.province_2025}`;
  return `<div class="rt"><b>${p.name}</b><br>${parent}<br>`
       + `Risk: <b>${tierOf(active).replace('_', ' ')}</b> (peak ${pct(mx)}, average ${pct(mn)})<br>`
       + `Grid points inside: ${p.n_points_inside}; nearest: ${p.nearest_point_km} km (${p.coverage})</div>`;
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
  document.getElementById('date').textContent = `Pentad ${p}, ${y} (${s} to ${e})`;
  const vals = Object.values(D.layers[level][aggMode]).map(a => a[t]);
  const n = k => vals.filter(v => tierOf(v) === k).length;
  const hi = n('HIGH'), med = n('MEDIUM'), lo = n('LOW'), tot = vals.length || 1;
  document.getElementById('summary').textContent =
    `${hi} high, ${med} medium, ${lo} low of ${vals.length} regions`;
  document.getElementById('tier-bar').innerHTML =
    `<div class="tier-seg-high" style="width:${(hi / tot * 100).toFixed(1)}%"></div>`
    + `<div class="tier-seg-med" style="width:${(med / tot * 100).toFixed(1)}%"></div>`
    + `<div class="tier-seg-low" style="width:${(lo / tot * 100).toFixed(1)}%"></div>`;
  document.getElementById('leg-title').textContent =
    aggMode === 'max' ? 'Risk tier (region peak)' : 'Risk tier (region average)';
  document.getElementById('mode-max').classList.toggle('pill-primary', aggMode === 'max');
  document.getElementById('mode-mean').classList.toggle('pill-primary', aggMode === 'mean');
  Array.from(jumpsEl.children).forEach(b => b.classList.toggle('pill-primary', Number(b.dataset.t) === t));
  slider.value = t;
  document.getElementById('prev').disabled = t <= 0;
  document.getElementById('next').disabled = t >= D.times.length - 1;
}
document.getElementById('mode-max').onclick = () => { aggMode = 'max'; update(); };
document.getElementById('mode-mean').onclick = () => { aggMode = 'mean'; update(); };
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
  {radius: 3.5, color: '#1f2933', weight: 1, fillColor: '#fafafa', fillOpacity: 1}).bindTooltip(q.point_id)));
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
    ap.add_argument("--focus", choices=["latest", "2020_peak"], default="latest")
    a = ap.parse_args()
    html = generate_region_risk_map(a.predictions, a.out / "region_risk_map.html", a.boundaries, focus=a.focus)
    csvs = aggregate_all_levels(a.predictions, a.out, a.boundaries)
    print(f"Map: {html}")
    for k, p in csvs.items():
        print(f"{k}: {p}")


if __name__ == "__main__":
    main()
