"""Administrative boundary layers for the Mekong Delta.

Layers (data/external/boundaries/, committed):
    province_2025      6 provinces since 1 July 2025 (Resolution 202/2025/QH15)
    province_pre2025   13 provinces used until June 2025 (matches the 2000-2025 study period)
    district_pre2025   131 districts; the district level was abolished on 1 July 2025

Rebuild from the public sources (downloads to a temporary folder, writes the three layers):
    python -m flashdrought.gis.boundaries
"""

from __future__ import annotations

import json
import re
import tempfile
import unicodedata
import urllib.request
from dataclasses import dataclass
from pathlib import Path

import geopandas as gpd
import pandas as pd

from flashdrought.config import get_project_root

BOUNDARIES_DIR = get_project_root() / "data" / "external" / "boundaries"
GEOBOUNDARIES_URL = (
    "https://media.githubusercontent.com/media/wmgeolab/geoBoundaries/main/releaseData/gbOpen/VNM/"
    "{L}/geoBoundaries-VNM-{L}_simplified.geojson"
)
DVHCVN_URL = "https://raw.githubusercontent.com/daohoangson/dvhcvn/master/data/dvhcvn.json"
UTM_CRS = 32648  # WGS 84 / UTM zone 48N, metres

OLD_PROVINCES = ["An Giang", "Bạc Liêu", "Bến Tre", "Cà Mau", "Cần Thơ", "Đồng Tháp", "Hậu Giang",
                 "Kiên Giang", "Long An", "Sóc Trăng", "Tiền Giang", "Trà Vinh", "Vĩnh Long"]
# Resolution 202/2025/QH15, effective 1 July 2025
PROVINCE_2025 = {"An Giang": "An Giang", "Kiên Giang": "An Giang", "Cà Mau": "Cà Mau", "Bạc Liêu": "Cà Mau",
                 "Cần Thơ": "Cần Thơ", "Sóc Trăng": "Cần Thơ", "Hậu Giang": "Cần Thơ",
                 "Đồng Tháp": "Đồng Tháp", "Tiền Giang": "Đồng Tháp",
                 "Vĩnh Long": "Vĩnh Long", "Bến Tre": "Vĩnh Long", "Trà Vinh": "Vĩnh Long",
                 "Long An": "Tây Ninh"}


@dataclass(frozen=True)
class AdminLevel:
    """One boundary layer: file name, id/name columns and display label."""

    key: str
    file: str
    id_col: str
    name_col: str
    label: str


LEVELS: dict[str, AdminLevel] = {
    "province_2025": AdminLevel(
        "province_2025", "mekong_provinces_2025.geojson", "province_2025_id", "province_2025",
        "Province (2025)"),
    "province_pre2025": AdminLevel(
        "province_pre2025", "mekong_provinces_pre2025.geojson", "province_id", "province",
        "Province (before July 2025)"),
    "district_pre2025": AdminLevel(
        "district_pre2025", "mekong_districts_pre2025.geojson", "district_id", "district",
        "District (before July 2025)"),
}


def load_regions(level: str, boundaries_dir: Path = BOUNDARIES_DIR) -> gpd.GeoDataFrame:
    """Load one boundary layer (EPSG:4326)."""
    return gpd.read_file(Path(boundaries_dir) / LEVELS[level].file)


def _ascii(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.replace("Đ", "D").replace("đ", "d")).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", s.lower()).strip()


def _core(name: str) -> tuple[str, str]:
    """Split an official unit name into (core name, unit type)."""
    s = _ascii(name)
    for t in ("thanh pho ", "thi xa ", "huyen ", "quan "):
        if s.startswith(t):
            return s[len(t):], t.strip()
    return s, ""


def _slug(s: str) -> str:
    return _ascii(s).replace(" ", "_")


def build_boundaries(out_dir: Path = BOUNDARIES_DIR) -> None:
    """Download the sources and write the three Mekong boundary layers.

    Geometry: geoBoundaries VNM ADM1/ADM2 (OCHA ROAP / Government of Viet Nam, 2020, CC BY 3.0 IGO).
    Names and province membership: official unit list (dvhcvn, data date 01/03/2025). It restores
    Vietnamese names and fixes districts the 2020 province layer puts in the wrong province.
    Provinces are built by merging districts, so district and province borders always nest.
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for level in ("ADM1", "ADM2"):
            urllib.request.urlretrieve(GEOBOUNDARIES_URL.format(L=level), tmp / f"{level}.geojson")
        urllib.request.urlretrieve(DVHCVN_URL, tmp / "dvhcvn.json")
        a1 = gpd.read_file(tmp / "ADM1.geojson")
        a2 = gpd.read_file(tmp / "ADM2.geojson")
        dv = json.loads((tmp / "dvhcvn.json").read_text(encoding="utf-8"))

    official = {}
    for p in dv["data"]:
        pname = next((o for o in OLD_PROVINCES if _ascii(o) == re.sub(r"^(tinh|thanh pho) ", "", _ascii(p["name"]))), None)
        if pname:
            official[pname] = [(*_core(d["name"]), d["name"]) for d in p["level2s"]]

    a1["shapeName"] = a1.shapeName.str.strip()
    prov = a1[a1.shapeName.isin(OLD_PROVINCES)][["shapeName", "geometry"]].rename(columns={"shapeName": "province"})
    prov = prov.to_crs(UTM_CRS)
    prov["geometry"] = prov.buffer(0)
    a2 = a2.to_crs(UTM_CRS)
    a2["geometry"] = a2.buffer(0)
    a2["did"] = range(len(a2))

    ov = gpd.overlay(a2[["did", "shapeName", "geometry"]], prov, how="intersection", keep_geom_type=True)
    ov["a"] = ov.area
    full = a2.set_index("did").area
    ov = ov[ov.a / ov.did.map(full) > 0.02]  # ignore sliver overlaps
    share = ov.groupby("did").a.sum() / full.loc[ov.did.unique()]

    rows = []
    for did in share[share > 0.5].index:  # districts mostly inside the Delta
        raw = a2.loc[a2.did == did, "shapeName"].iloc[0]
        core, typ = _core(raw)
        hit = None
        for pv in ov[ov.did == did].sort_values("a", ascending=False).province:
            m = [o for o in official[pv] if o[0] == core and (not typ or o[1] == typ or {typ, o[1]} <= {"thi xa", "thanh pho"})]
            m = m or [o for o in official[pv] if o[0] == core]
            if len(m) > 1:
                m = [o for o in m if o[1] == "huyen"] or m
            if m:
                hit = (pv, m[0][2])
                break
        pv, vi = hit or (ov[ov.did == did].sort_values("a").province.iloc[-1], raw)
        rows.append({"did": did, "province": pv, "district": vi, "district_ascii": raw})

    dist = gpd.GeoDataFrame(pd.DataFrame(rows).merge(a2[["did", "geometry"]], on="did"), crs=a2.crs)
    dist["province_2025"] = dist.province.map(PROVINCE_2025)
    dist["province_id"] = dist.province.map(_slug)
    dist["district_id"] = dist.province_id + "__" + dist.district.map(_slug)
    provs = dist.dissolve(by="province", as_index=False)[["province", "geometry"]]
    provs["province_2025"] = provs.province.map(PROVINCE_2025)
    provs["province_id"] = provs.province.map(_slug)
    p25 = dist.dissolve(by="province_2025", as_index=False)[["province_2025", "geometry"]]
    p25["former_provinces"] = p25.province_2025.map(
        lambda n: ", ".join(sorted(k for k, v in PROVINCE_2025.items() if v == n)))
    p25["province_2025_id"] = p25.province_2025.map(_slug)

    def save(g: gpd.GeoDataFrame, level: str, cols: list[str]) -> None:
        g = g[cols + ["geometry"]].copy()
        g["area_km2"] = (g.area / 1e6).round(1)
        g = g.to_crs(4326)
        g["geometry"] = g.simplify(0.001, preserve_topology=True)
        g.to_file(out_dir / LEVELS[level].file, driver="GeoJSON")
        print(f"{level}: {len(g)} units -> {out_dir / LEVELS[level].file}")

    save(provs.sort_values("province"), "province_pre2025", ["province_id", "province", "province_2025"])
    save(dist.sort_values(["province", "district"]), "district_pre2025",
         ["district_id", "district", "district_ascii", "province", "province_2025"])
    save(p25.sort_values("province_2025"), "province_2025", ["province_2025_id", "province_2025", "former_provinces"])


if __name__ == "__main__":
    build_boundaries()
