# T06 review addendum: licences, cross-source issues, sources not used

Prepared 17/11/2026 by Đ.Minh (T06 lead) with AI assistance (see AI log); review: Tín (T06 supporter). Licence statements were checked on the dates shown; re-check before submission.

## A. Licences and attribution for the T04 sources (fills the [GHI RO] / [KIEM LAI] fields of the T04 cards)

| Source | Licence / terms (checked 17/11/2026) | Attribution to print under charts |
|---|---|---|
| Open-Meteo Historical Weather API (ERA5) and Flood API (GloFAS v4) | Open-Meteo states that API data are offered under CC BY 4.0, with credit, a link to the licence, an indication of changes, and a link wherever the data are displayed. The underlying ERA5 (Copernicus C3S) and GloFAS (Copernicus EMS) data carry Copernicus licences, linked from the same page. | "Weather data: Open-Meteo.com (CC BY 4.0), ERA5 (Copernicus C3S). Discharge: GloFAS v4 via Open-Meteo (Copernicus EMS)." |
| NOAA CPC Oceanic Niño Index | NOAA/NCEI open data policy: NOAA environmental data are in the public domain in the United States, unless explicitly exempt. | "ONI: NOAA Climate Prediction Center." |
| World Bank CCKP, CMIP6 0.25° (tas, historical, SSP2-4.5, SSP5-8.5) | World Bank Data Catalog: licensed under Creative Commons Attribution 4.0. | "Projections: World Bank Climate Change Knowledge Portal, CMIP6 ensemble (CC BY 4.0)." |
| Copernicus DEM GLO-30 | Free licence worldwide except Armenia and Azerbaijan. | "© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved." |
| geoBoundaries gbOpen VNM ADM1 (63 pre-2025 provinces) | CC BY 4.0 (Google Earth Engine catalogue entry for geoBoundaries). | Runfola, D. et al. (2020). geoBoundaries: A global database of political administrative boundaries. PLoS ONE 15(4): e0231866. |

## B. Issues found when joining the sources (all handled in `01_data.ipynb` and logged)

1. **Province spelling.** `climate_monthly.csv` and `climate_season_anom.csv` use names without diacritics (`Bac Lieu`); the DEM table, the event workbook and GSO use Vietnamese spelling; two GSO tables use U+00D0 for Đ. All keys are mapped to one spelling; an unknown name stops the notebook.
2. **Season windows.** GSO publishes Hè thu and Thu đông as one crop, so the master table uses a combined April–November climate window computed with T04's own `build_season`. The separate HT (Apr–Aug) and TĐ (Aug–Nov) windows remain in `climate_season.csv`. The Mùa window (Jun–Dec) is T04's assumption and still needs the crop calendar from the stakeholder interview or field interviews.
3. **T04 seasonal table reproduced.** Recomputing every season from `climate_monthly.csv` gives the delivered `climate_season_anom.csv` exactly (max difference below 1e-6).
4. **GloFAS minima are not usable.** Daily minima of 20–34 m³/s at Kratie in 2020 and 2024 are physically implausible for the Mekong mainstream, so `dry_min_m3s` is not carried into the clean tables. Dry-season means and their anomalies are kept; their direction in 2016 and 2020 is negative at both stations, as expected.
5. **Climate sampling version.** The master table uses the centroid version (the brief's definition). The rice-area points in `points_rice.csv` were entered approximately and are unverified; one An Giang point (Tri Tôn) falls in a grid cell of about 401 m elevation. Once the points are checked, set `CLIMATE_VERSION = 'paddy'` in `01_data.ipynb` and re-run.
6. **Event timing.** T05 assigns each dry season to its ending year (2015–16 → 2016), which matches the GSO harvest year of the Đông xuân crop. Event flags in `master_long` are attached to every season of that year but describe the dry season; they are most relevant to Đông xuân and early Hè thu.
7. **No record is not absence.** `ev_documented = 0` means that the T05 dossier documents no occurrence for that province and year, not that none happened. `ev_evidence` keeps the distinction between documented, scoped negative statements, context only and no record.

8. **Season reclassification (brief §2.4 trap).** In 2015 GSO moved 86,600 ha in Trà Vinh and 45,800 ha in Bạc Liêu from the Mùa series to Hè thu + Thu đông while the annual total did not change, so these are relabelled fields, not new ones. GSO footnotes do not mention it. `01_data.ipynb` detects such breaks, fits the Mùa and HT+TĐ trends of the affected provinces with a level shift from the break year, and flags the rows (`flag_season_reclass`). Comparisons of Mùa or HT+TĐ levels across 2015 in these provinces are not valid; ĐX and Cả năm are unaffected.
9. **Discharge baseline.** GloFAS starts in 1997, so the discharge anomalies use 1997–2020 (24 years), not the 1991–2020 baseline of the climate variables.
10. **Thu đông.** PX-Web publishes Hè thu and Thu đông together at province level, but GSO press releases give Thu đông separately for the ĐBSCL region (for example 2024: 717.9 thousand ha, 57.9 qt/ha, 4.16 Mt). A regional split can be added from those releases if a chart needs it.
11. **Agricultural employment share.** Not published by province in PX-Web (tables V02.08–V02.60 checked); `agri_income_share` (V14.28) is used as the livelihood-dependence indicator instead.
12. **Elevation.** Minderhoud et al. (2019) put the delta's mean elevation at about 0.8 m above local sea level, against about 2.6 m in earlier global elevation models. The Copernicus medians in `elevation_by_province.csv` (1.5–3.6 m) are of the biased kind, so the absolute low-lying shares are not reliable; use them as ranks or replace them with a corrected DEM.

## C. Primary data

The price audit (T08) and the field interviews had not been uploaded when this addendum was written. `price_audit.csv` is written with the agreed columns and no rows; the loader reads every CSV export placed in `evidence/price_audit/`. No primary value is typed, imputed or generated in code.

## D. Source audit (17/11/2026)

Every value in the clean tables was checked against its source; the evidence table is `data/qa/source_audit_2026-11-17.csv`.

- GSO: all 17 PX-Web tables re-downloaded and byte-identical to `data/raw`; every rice cell (5,580 values), socio-economic value (1,893) and FAOSTAT value (1,536) re-parsed by an independent script with no mismatch. Published GSO totals for 2024 match within 0.05%.
- Climate: ONI identical to the live NOAA file (921 values); a live Open-Meteo sample (900 values) identical to `climate_monthly.csv`; GloFAS dry-season statistics identical for all 58 station-years; SPEI-3 agrees with the reference `spei` package (r = 0.991–0.995).
- Events: all internal links and values consistent. Two cited shares confirmed in the UNDP source. The 2016 hectare values are early-season snapshots (S09, 07/03/2016) stored as primary values, and the 2020 values (S16) are 2019–20 syntheses across seasons; for Sóc Trăng and Kiên Giang they equal the MARD winter–spring figures, for Trà Vinh, Tiền Giang, Long An and Cà Mau they are larger. Use `rice_area_damage_share_pct` and `ev_documented`, not summed hectares.
- Cross-source check: the 2016 damage shares (UNDP/CCNDPC) and the GSO winter–spring yield anomalies rank the nine provinces almost identically (Spearman ρ = −0.92, p = 0.001).

## E. Sources tried and not used

| Source | What happened | Used instead |
|---|---|---|
| PX-Web JSON API (`/api/v1/vi/`) | Lists 8 databases; HTTP 404 for the agriculture database | PX-Web form requests (T03) |
| FAOSTAT query API | HTTP 401 without a token | Public bulk file for Asia (T03) |
| Topo DEM (Minderhoud et al. 2019) | Not obtained during T04 | Copernicus DEM GLO-30, with its surface-model bias noted in the T04 card |
| FAOSTAT China (area code 351) | No rows in the Asia bulk file | China omitted from the regional comparison |
| Agricultural employment share by province (PX-Web) | Not published by province; V02.42 is national only | `agri_income_share` from V14.28 |
