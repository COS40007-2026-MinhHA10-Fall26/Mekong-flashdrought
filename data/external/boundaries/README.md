# Administrative boundaries – Mekong Delta

Used by `src/flashdrought/gis/` to show risk per province and district instead of per grid point (`python -m flashdrought.gis.risk_map`).

| File | Units | Notes |
|---|---|---|
| `mekong_provinces_2025.geojson` | 6 | Provinces since 1 July 2025 (Resolution 202/2025/QH15). Built by merging the old provinces below. Long An is now part of Tây Ninh; only the Long An area is in the study region. |
| `mekong_provinces_pre2025.geojson` | 13 | Provinces used until 30 June 2025 – matches the 2000–2025 study period. Built by merging districts, so borders nest exactly. |
| `mekong_districts_pre2025.geojson` | 131 | Districts (quận/huyện/thị xã/thành phố). The district level was abolished on 1 July 2025; these borders still describe the study period. |

2025 mergers: An Giang + Kiên Giang → **An Giang**; Cà Mau + Bạc Liêu → **Cà Mau**; Cần Thơ + Sóc Trăng + Hậu Giang → **Cần Thơ**; Đồng Tháp + Tiền Giang → **Đồng Tháp**; Vĩnh Long + Bến Tre + Trà Vinh → **Vĩnh Long**; Long An → **Tây Ninh**.

**Sources**
- Geometry: geoBoundaries VNM ADM1/ADM2 (OCHA ROAP / Government of Viet Nam, representative year 2020), CC BY 3.0 IGO. Cite: Runfola, D. et al. (2020) geoBoundaries: A global database of political administrative boundaries. *PLoS ONE* 15(4): e0231866.
- Official names and province membership: dvhcvn (github.com/daohoangson/dvhcvn), data date 01/03/2025. Used to restore Vietnamese names and to correct districts the 2020 province layer places in the wrong province (Châu Thành, Châu Thành A → Hậu Giang).

**Known limits**
- The 2020 geometry predates a few later district splits (official March 2025 counts: Hậu Giang 8, Kiên Giang 15, Trà Vinh 9 vs 7, 14, 8 here); the split areas are inside their parent district.
- Geometry simplified to ~100 m for web maps.

Rebuild from the sources (downloads to a temporary folder): `python -m flashdrought.gis.boundaries`
