"""GIS layer: flash-drought risk on administrative borders (province / district) instead of grid points.

Modules:
    boundaries  boundary layers (data/external/boundaries/) and how to rebuild them
    regions     area-weighted aggregation of grid-point predictions to regions
    risk_map    interactive province / district risk map (reports/maps/region_risk_map.html)

Commands:
    python -m flashdrought.gis.risk_map     # map + region_risk_<level>.csv from risk_map_predictions.csv
    python -m flashdrought.gis.boundaries   # rebuild the boundary files from the public sources
"""
