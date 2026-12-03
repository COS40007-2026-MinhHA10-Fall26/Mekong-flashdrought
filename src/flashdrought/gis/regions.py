"""Aggregate grid-point flash-drought predictions to administrative regions.

The model predicts at 34 ERA5-Land grid points (~33 km apart). Users think in
provinces (tinh) and districts (quan/huyen), so this module turns point
predictions into one value per region:

1. Build a Voronoi cell around every grid point (each cell = the area closest
   to that point), clipped to the Mekong Delta.
2. Intersect the cells with each region polygon. A point's weight in a region
   is the share of the region's area that falls in that point's cell.
3. Region probability = area-weighted mean of its points' probabilities.

Coverage is reported with every region: how many grid points lie inside it and
how far its centre is from the nearest point. Districts are smaller than the
grid spacing, so most district values come from one or two neighbouring points
and are flagged as such.
"""

from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely import voronoi_polygons
from shapely.geometry import MultiPoint

from flashdrought.config import get_project_root
from flashdrought.gis.boundaries import BOUNDARIES_DIR, LEVELS, UTM_CRS, load_regions

LOW_COVERAGE_KM = 25.0  # no grid point within this distance of the region centre
NO_DATA_KM = 50.0  # too far from any grid point to show a value (e.g. Phu Quoc island)
DEFAULT_THRESHOLD = 0.0383  # Pipeline B LightGBM CSI-optimal threshold
ADVISORY_THRESHOLD = 0.01  # Pipeline B Advisory (Early Warning) cut-off from alert_tier_metrics.csv
EVAL_METRICS_JSON = get_project_root() / "artifacts" / "metrics" / "evaluation_metrics.json"
METRICS_CSV = get_project_root() / "reports" / "model_evaluation_metrics.csv"


def operating_threshold(metrics_csv: Path = METRICS_CSV, metrics_json: Path = EVAL_METRICS_JSON) -> float:
    """Return the model's alert threshold tau from Pipeline B JSON metrics, with CSV/default fallback."""
    if metrics_json.exists():
        try:
            payload = json.loads(metrics_json.read_text(encoding="utf-8"))
            tau = payload.get("test_evaluation", {}).get("operational_threshold")
            if tau is not None:
                return float(tau)
        except (OSError, ValueError, TypeError):
            pass
    try:
        m = pd.read_csv(metrics_csv)
        row = m[m["Model"].str.contains("LightGBM")]
        if not row.empty:
            return float(row["Threshold"].iloc[0])
    except (FileNotFoundError, KeyError):
        pass
    return DEFAULT_THRESHOLD


def risk_bins(threshold: float | None = None) -> tuple[float, float]:
    """MEDIUM / HIGH cut-offs, matching handoff/predictions.py: HIGH >= tau, MEDIUM >= tau / 2."""
    tau = operating_threshold() if threshold is None else threshold
    return (tau / 2, tau)


def map_risk_bins(threshold: float | None = None, advisory: float = ADVISORY_THRESHOLD) -> tuple[float, float]:
    """MEDIUM (Advisory) / HIGH (Warning) cut-offs for interactive GIS risk maps."""
    tau = operating_threshold() if threshold is None else threshold
    return (min(tau / 2, advisory), tau)


def risk_category(prob: pd.Series | np.ndarray, bins: tuple[float, float] | None = None) -> np.ndarray:
    """Map probabilities to LOW / MEDIUM / HIGH (same rule as the point predictions CSV)."""
    medium, high = risk_bins() if bins is None else bins
    p = np.asarray(prob, dtype=float)
    out = np.where(p >= high, "HIGH", np.where(p >= medium, "MEDIUM", "LOW"))
    return np.where(np.isnan(p), "NO_DATA", out)


def _voronoi_cells(points: gpd.GeoDataFrame, extent) -> gpd.GeoDataFrame:
    """Voronoi cell per point (UTM), clipped to the extent polygon."""
    cells = voronoi_polygons(MultiPoint(list(points.geometry)), extend_to=extent.envelope.buffer(50_000))
    cells = gpd.GeoDataFrame(geometry=list(cells.geoms), crs=points.crs)
    # voronoi_polygons does not keep input order: match each cell to the point inside it
    matched = gpd.sjoin(points[["point_id", "geometry"]], cells, predicate="within")
    cells = cells.loc[matched.index_right.values].copy()
    cells["point_id"] = matched.point_id.values
    cells["geometry"] = cells.intersection(extent)
    return cells.reset_index(drop=True)


def build_point_weights(points: pd.DataFrame, regions: gpd.GeoDataFrame, id_col: str) -> pd.DataFrame:
    """Area weights linking each region to the grid points that represent it.

    Args:
        points: DataFrame with point_id, lat, lon (one row per grid point).
        regions: region polygons (any CRS) with a unique ``id_col``.
        id_col: region identifier column.

    Returns:
        DataFrame with region_id, point_id, weight (sums to 1 per region),
        n_points_inside and nearest_point_km per region.
    """
    pts = points.drop_duplicates("point_id")
    pts = gpd.GeoDataFrame(pts[["point_id"]], geometry=gpd.points_from_xy(pts.lon, pts.lat), crs=4326).to_crs(UTM_CRS)
    reg = regions[[id_col, "geometry"]].to_crs(UTM_CRS).rename(columns={id_col: "region_id"})
    extent = reg.union_all()
    cells = _voronoi_cells(pts, extent)

    pieces = gpd.overlay(reg, cells, how="intersection", keep_geom_type=True)
    pieces["area"] = pieces.area
    w = pieces.groupby(["region_id", "point_id"], as_index=False)["area"].sum()
    w["weight"] = w.area / w.groupby("region_id").area.transform("sum")

    inside = gpd.sjoin(pts, reg, predicate="within").groupby("region_id").size()
    centres = reg.set_index("region_id").geometry.representative_point()
    nearest = centres.apply(lambda c: pts.distance(c).min() / 1000.0)
    cov = pd.DataFrame({"n_points_inside": inside.reindex(centres.index).fillna(0).astype(int),
                        "nearest_point_km": nearest.round(1)})
    return w[["region_id", "point_id", "weight"]].merge(cov, left_on="region_id", right_index=True)


def coverage_label(n_inside: int, nearest_km: float) -> str:
    """Describe how well grid points cover a region."""
    if nearest_km > NO_DATA_KM:
        return "no data"
    if n_inside == 0 and nearest_km > LOW_COVERAGE_KM:
        return "low"
    if n_inside == 0:
        return "neighbour points only"
    return "good"


def aggregate_predictions(
    predictions: pd.DataFrame,
    weights: pd.DataFrame,
    bins: tuple[float, float] | None = None,
    score_col: str = "prob_mean",
) -> pd.DataFrame:
    """Region-level probabilities for every pentad.

    Args:
        predictions: point predictions with point_id, year, pentad, start_date,
            end_date, prob_flash_drought (the risk_map_predictions.csv schema).
        weights: output of :func:`build_point_weights`.
        bins: MEDIUM / HIGH cut-offs; defaults to :func:`risk_bins`.
        score_col: aggregated column ('prob_mean' or 'prob_max') used for ``risk_category``.

    Returns:
        One row per (region_id, year, pentad) with prob_mean (area-weighted),
        prob_max (highest contributing point), risk_category, risk_category_peak, and coverage.
    """
    cols = ["point_id", "year", "pentad", "start_date", "end_date", "prob_flash_drought"]
    m = predictions[cols].merge(weights, on="point_id", how="inner")
    m["wp"] = m.weight * m.prob_flash_drought
    keys = ["region_id", "year", "pentad", "start_date", "end_date"]
    out = m.groupby(keys, as_index=False).agg(
        prob_mean=("wp", "sum"), weight_sum=("weight", "sum"), prob_max=("prob_flash_drought", "max"),
        n_points_inside=("n_points_inside", "first"), nearest_point_km=("nearest_point_km", "first"))
    out["prob_mean"] = out.prob_mean / out.weight_sum  # renormalise if a point is missing for a pentad
    out["coverage"] = [coverage_label(n, d) for n, d in zip(out.n_points_inside, out.nearest_point_km, strict=True)]
    nodata = out.coverage.eq("no data")
    out.loc[nodata, ["prob_mean", "prob_max"]] = np.nan
    out["risk_category"] = risk_category(out[score_col], bins)
    out["risk_category_peak"] = risk_category(out.prob_max, bins)
    return out.drop(columns="weight_sum").round({"prob_mean": 5, "prob_max": 5})


def aggregate_all_levels(
    predictions_csv: Path, out_dir: Path, boundaries_dir: Path = BOUNDARIES_DIR
) -> dict[str, Path]:
    """Write region_risk_<level>.csv for every administrative level."""
    preds = pd.read_csv(predictions_csv)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    bins = map_risk_bins()
    written = {}
    for key, spec in LEVELS.items():
        regions = load_regions(key, boundaries_dir)
        agg = aggregate_predictions(preds, build_point_weights(preds, regions, spec.id_col), bins=bins, score_col="prob_max")
        names = regions.drop(columns="geometry").rename(columns={spec.id_col: "region_id"})
        agg = names.merge(agg, on="region_id", how="right")
        path = out_dir / f"region_risk_{key}.csv"
        agg.to_csv(path, index=False)
        written[key] = path
    return written
