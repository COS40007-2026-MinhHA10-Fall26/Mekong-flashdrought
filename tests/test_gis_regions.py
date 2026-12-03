"""Tests for aggregating grid-point predictions to administrative regions."""


import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
from shapely.geometry import box

from flashdrought.gis.boundaries import LEVELS, load_regions
from flashdrought.gis.regions import aggregate_predictions, build_point_weights, map_risk_bins, risk_bins, risk_category
from flashdrought.gis.risk_map import generate_region_risk_map


def _two_regions():
    # two 0.5 x 0.5 degree squares side by side
    return gpd.GeoDataFrame({"rid": ["west", "east"]},
                            geometry=[box(105.0, 10.0, 105.5, 10.5), box(105.5, 10.0, 106.0, 10.5)], crs=4326)


def test_weights_sum_to_one_and_nearest_point_dominates():
    """Weights sum to 1 and a region is taken from the point nearest to it."""
    pts = pd.DataFrame({"point_id": ["a", "b"], "lat": [10.25, 10.25], "lon": [105.25, 105.75]})
    w = build_point_weights(pts, _two_regions(), "rid")
    assert np.allclose(w.groupby("region_id").weight.sum(), 1.0)
    west = w[w.region_id == "west"].set_index("point_id").weight
    assert west["a"] == pytest.approx(1.0, abs=1e-6)  # Voronoi split falls exactly on the shared border


def test_area_weighted_mean():
    """A region split evenly between two points gets their average."""
    pts = pd.DataFrame({"point_id": ["a", "b"], "lat": [10.25, 10.25], "lon": [105.25, 105.75]})
    one = gpd.GeoDataFrame({"rid": ["all"]}, geometry=[box(105.0, 10.0, 106.0, 10.5)], crs=4326)
    w = build_point_weights(pts, one, "rid")
    preds = pd.DataFrame({"point_id": ["a", "b"], "year": 2020, "pentad": 17, "start_date": "2020-03-22",
                          "end_date": "2020-03-26", "prob_flash_drought": [0.01, 0.03]})
    out = aggregate_predictions(preds, w, risk_bins(0.0199))
    assert out.prob_mean.iloc[0] == pytest.approx(0.02, abs=1e-4)
    assert out.prob_max.iloc[0] == pytest.approx(0.03)
    assert out.risk_category.iloc[0] == "HIGH"


def test_risk_category_thresholds():
    """Same rule as handoff/predictions.py: HIGH >= tau, MEDIUM >= tau / 2."""
    bins = risk_bins(0.0199)
    assert bins == pytest.approx((0.00995, 0.0199))
    got = risk_category([0.0099, 0.00995, 0.0198, 0.0199, np.nan], bins)
    assert list(got) == ["LOW", "MEDIUM", "MEDIUM", "HIGH", "NO_DATA"]


def test_region_tiers_match_point_csv_rule():
    """A region whose only point is MEDIUM in the predictions CSV is MEDIUM on the map too."""
    pts = pd.DataFrame({"point_id": ["a"], "lat": [10.25], "lon": [105.25]})
    w = build_point_weights(pts, _two_regions().iloc[[0]], "rid")
    preds = pd.DataFrame({"point_id": ["a"], "year": 2020, "pentad": 17, "start_date": "2020-03-22",
                          "end_date": "2020-03-26", "prob_flash_drought": [0.0112]})
    assert aggregate_predictions(preds, w, risk_bins(0.0199)).risk_category.iloc[0] == "MEDIUM"


@pytest.mark.parametrize("level,n", [("province_2025", 6), ("province_pre2025", 13), ("district_pre2025", 131)])
def test_boundary_files(level, n):
    """Bundled boundary layers have the expected units, unique ids and valid shapes."""
    g = load_regions(level)
    assert len(g) == n
    assert g[LEVELS[level].id_col].is_unique
    assert g.geometry.is_valid.all()


def test_map_risk_bins_catches_advisory_plateau():
    """Map bins cap MEDIUM at 1.0% Advisory so Isotonic 1.85% outputs are not washed out to LOW."""
    bins = map_risk_bins(0.0383)
    assert bins == pytest.approx((0.01, 0.0383))
    assert list(risk_category([0.009, 0.0185, 0.0383], bins)) == ["LOW", "MEDIUM", "HIGH"]


def test_peak_score_mode_and_html_controls(tmp_path):
    """Peak aggregation flags localized hotspots and HTML embeds Peak/Average and year jumps."""
    pts = pd.DataFrame({"point_id": ["a", "b"], "lat": [10.25, 10.25], "lon": [105.25, 105.75]})
    one = gpd.GeoDataFrame({"rid": ["all"]}, geometry=[box(105.0, 10.0, 106.0, 10.5)], crs=4326)
    w = build_point_weights(pts, one, "rid")
    preds = pd.DataFrame({
        "point_id": ["a", "b"], "year": 2023, "pentad": 21,
        "start_date": "2023-04-11", "end_date": "2023-04-15",
        "prob_flash_drought": [0.001, 0.050],
    })
    out_peak = aggregate_predictions(preds, w, map_risk_bins(0.0383), score_col="prob_max")
    assert out_peak.risk_category.iloc[0] == "HIGH"
    assert out_peak.risk_category_peak.iloc[0] == "HIGH"

    csv_path = tmp_path / "preds.csv"
    df_real = pd.DataFrame([
        {"point_id": "pt_9.9_106.6", "lat": 9.9, "lon": 106.6, "year": 2024, "pentad": 18,
         "start_date": "2024-03-27", "end_date": "2024-03-31", "prob_flash_drought": 0.06},
        {"point_id": "pt_9.9_106.6", "lat": 9.9, "lon": 106.6, "year": 2025, "pentad": 72,
         "start_date": "2025-12-22", "end_date": "2025-12-26", "prob_flash_drought": 0.001},
        {"point_id": "pt_9.9_106.6", "lat": 9.9, "lon": 106.6, "year": 2026, "pentad": 20,
         "start_date": "2026-04-06", "end_date": "2026-04-10", "prob_flash_drought": 0.047},
    ])
    df_real.to_csv(csv_path, index=False)
    html_out = generate_region_risk_map(csv_path, tmp_path / "map.html")
    html = html_out.read_text(encoding="utf-8")
    assert "Region peak" in html and "Region average" in html and '"2026"' in html and '"2024"' in html
