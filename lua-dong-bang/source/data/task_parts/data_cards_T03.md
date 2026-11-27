# Data cards · T03 (GSO rice, GSO socio-economic context, FAOSTAT)

Prepared 17/11/2026 by Đ.Minh (T03 lead) with AI assistance (see AI log); review: Thư (T03 supporter).
Pipeline: `t03_pipeline.py` (raw → clean, every step logged in `data/cleaning_log_T03.csv`).
Re-download: `download_gso.py`. T06 merges these cards into `data_cards.md`.

---

## 1. GSO/NSO rice statistics by province and season

| Field | Content |
|---|---|
| Origin | Cục Thống kê (NSO, formerly GSO), Bộ Tài chính. PX-Web statistical database, `https://pxweb.nso.gov.vn`, database "Nông nghiệp, lâm nghiệp và thủy sản". Tables V06.12–V06.24. |
| Retrieved | 17/11/2026 01:10 UTC. Every table's metadata says last updated 13/08/2026. |
| Licence / terms | Table metadata: "Bản quyền: Không" (no copyright claimed). NSO site terms ask users to cite www.nso.gov.vn when reusing information. Cite as: Cục Thống kê (2026), PX-Web table V06.xx, accessed 17/11/2026. |
| Coverage | CẢ NƯỚC, Đồng bằng sông Cửu Long (region total) and the 13 old ĐBSCL provinces; 1995–2024 plus "Sơ bộ 2025" (preliminary, old boundaries). Seasons: Cả năm (V06.13–15), Đông xuân (V06.16–18), Hè thu **và** Thu đông combined (V06.19–21), Mùa (V06.22–24). V06.12: national totals by season from 1990. |
| Units (as published) | Area: nghìn ha. Yield: tạ/ha. Production: nghìn tấn. Converted in code to ha, t/ha, t. |
| How the source collects it | Official crop statistics compiled by NSO from provincial statistics offices. All 13 tables carry the metadata flag "Thống kê chính thức: Không". |
| How we got it | PX-Web form request for each table: all years, the 15 units above (V06.19–21 list 37 units; all were downloaded and filtered in code), format JSON-stat. Byte size and SHA-256 of every file are in `data/raw/gso/gso_download_manifest.json`. |
| Clean output | `data/clean/gso_rice_long.csv` (1,860 rows = 15 units × 4 seasons × 31 years); key `unit_name, season_code, year`. |

**Known issues found (brief §2.4 traps and others)**

1. **Hè thu and Thu đông are one series.** The province tables publish "Hè thu và Thu đông" together; the autumn–winter crop cannot be separated. The national table V06.12 labels the same series "Lúa hè thu". Climate windows (T04) must use one combined summer–autumn–winter window or analyse Đông xuân and Hè thu+Thu đông only.
2. **Units.** Yield is in tạ/ha (1 tạ = 100 kg); area and production are in thousands. All conversions are logged.
3. **Boundary change 2004.** For 1995–2003 the Cần Thơ figures include Hậu Giang, and Hậu Giang is empty (GSO footnote). Use 2004 onward for province series, or the merged unit.
4. **Boundary change 2025.** See the crosswalk card. Under the new regions, Long An belongs to Tây Ninh in Đông Nam Bộ, so the "ĐBSCL" of 2025 statistics is not the 13-province delta. This project defines the study area as the 13 old provinces.
5. **2025 is preliminary** ("Sơ bộ 2025", 60 rows) and still in old boundaries. Flag it in every chart.
6. **Empty cells are not zeros.** 173 province × season × year cells are empty: 133 in the Mùa crop (no Mùa crop in several provinces), 22 in Đông xuân (Cà Mau in most years to 2018, Bạc Liêu 1995), plus Hậu Giang 1995–2003. They stay empty (NaN) because GSO does not say whether the crop was not grown or not reported.
7. **National series is internally inconsistent in six rows.** For CẢ NƯỚC Cả năm 1996–1998, 2007–2008 and Mùa 2008, the published yield does not equal production ÷ area even after rounding (1996: 0.8% gap). FAOSTAT production for 1996–1998 differs from GSO by 0.8–1.7%. No ĐBSCL province row has this problem. Flag: `flag_yield_mismatch`.
8. **Very small areas give unstable ratios.** Bến Tre Đông xuân area fell from 22.1 nghìn ha (1995) to under 1.1 nghìn ha in 2022–2024. Its yields of 0.05 t/ha (2016) and 0.04 t/ha (2020) are real crop failures, but a relative anomaly on such small areas is noisy. Weight provinces by area in delta-level analysis.
9. **Export encoding.** The server's PX and HTML exports are encoded ISO-8859-15 and lose Vietnamese letters ("Di?n t�ch"). JSON-stat is UTF-8 and was used instead; each JSON-stat file ends with a NUL character, kept in the raw file and stripped on load.
10. **Season label differs between tables.** V06.12 calls the national series "Lúa hè thu", but its values equal the "Hè thu và Thu đông" series of V06.19 for every year (checked in code).

**Checks passed:** the three season tables sum to Cả năm within 1% for every province-year; the 13 provinces sum to the ĐBSCL row within 0.5% for every season-year; no duplicate keys.

**Tried and not used:** the PX-Web JSON API (`/api/v1/vi/`) lists only 8 databases and returns 404 for the agriculture database; the cloud workspace cannot reach nso.gov.vn (proxy 403), so the requests were made from a browser.

---

## 2. GSO/NSO socio-economic context by province

| Field | Content |
|---|---|
| Origin | Same PX-Web site. V14.28 "Thu nhập bình quân đầu người một tháng … theo nguồn thu" and V14.47 "Tỷ lệ hộ nghèo" (database Y tế, văn hóa và MSDC); V02.03-07 "Dân số trung bình … thành thị nông thôn" and V02.01 "Diện tích, dân số và mật độ" (database Dân số và lao động). |
| Retrieved | 17/11/2026 01:11 UTC (V02.03-07 refetched the same minute, see issue 1). Last updated 20–26/08/2026. |
| Coverage | Income: 2010, 2012, 2014, 2016, 2018–2025. Poverty rate: 2006–2016 (with gaps), 2020–2025. Population: 1995–2025 (2025 preliminary). Area/density: 2011–2025. ĐBSCL region and 13 provinces; national total where published. |
| Units | Income: nghìn đồng per person per month, current prices. Poverty: % of households. Population: nghìn người. Area: km². |
| Clean output | `data/clean/socio_context.csv` (456 rows); key `unit_name, year`. Derived in code: `agri_income_share`, `rural_share`. |

**Known issues**

1. **Different letter for Đ.** The population tables write "Ðồng Tháp" with U+00D0 (Icelandic Eth), not U+0110. A name filter therefore dropped Đồng Tháp and the ĐBSCL row on the first download; fixed by normalising labels before matching.
2. **Double spaces** in names ("Kiên  Giang") in V14.28 and V14.47.
3. **Poverty line changes.** Rates before 2011, 2011–2015, 2016–2020 and from 2021 use different national poverty standards (income-based before 2016, multidimensional after). Compare provinces within one year, never trends across standards. Column `poverty_standard`.
4. **Income is in current prices.** Deflate before comparing years.
5. National income and poverty totals are labelled "TỔNG SỐ" and were not downloaded; only the region and provinces are present.

---

## 3. FAOSTAT · Production: Crops and livestock products (QCL)

| Field | Content |
|---|---|
| Origin | FAO. FAOSTAT bulk download, regional file `Production_Crops_Livestock_E_Asia.zip` (`https://bulks-faostat.fao.org/production/`). |
| Version | Bulk file last modified 31/12/2025 (dataset list: QCL updated 2025-12-31). Data to 2024. Zip SHA-256 and size in `data/raw/faostat/faostat_manifest.json`. |
| Licence | CC BY 4.0. Cite: FAO (2025). FAOSTAT: Production: Crops and livestock products. Accessed 17/11/2026. URL above. Licence CC BY 4.0. |
| Coverage | Item 27 "Rice" (CPC 0113, paddy); elements Area harvested (ha), Yield (kg/ha), Production (t); Viet Nam, Thailand, Cambodia, Lao PDR, Myanmar, Philippines, Indonesia, India; 1961–2024. |
| Clean output | `data/clean/faostat_rice_long.csv` (1,536 rows, with FAO flag per value); `data/clean/gso_vs_faostat_check.csv`. |

**Known issues**

1. **Area harvested ≠ area planted.** FAO area equals GSO area for most years but is up to 0.9% lower in 2019–2024 (2024: −0.90%), while production matches. Use GSO for all Vietnamese analysis; FAOSTAT only for the regional comparison and as a check.
2. All Viet Nam production values carry flag A (official figure), so FAOSTAT mostly republishes GSO and is not a fully independent source.
3. FAOSTAT's query API now returns HTTP 401 without a token; the public bulk file was used instead. Area code 351 (China) returned no rows in the Asia file and China, mainland (41) was not requested, so China is absent.

---

## 4. Crosswalk 2025

`data/clean/crosswalk_2025.csv`, 13 rows: old province → province after Nghị quyết 202/2025/QH15 (12/6/2025) → region under Nghị quyết 306/NQ-CP (05/10/2025).

| New province (2025) | Old provinces in this data | Region (2025) |
|---|---|---|
| An Giang | An Giang, Kiên Giang | Đồng bằng sông Cửu Long |
| Cần Thơ | Cần Thơ, Hậu Giang, Sóc Trăng | Đồng bằng sông Cửu Long |
| Vĩnh Long | Vĩnh Long, Bến Tre, Trà Vinh | Đồng bằng sông Cửu Long |
| Đồng Tháp | Đồng Tháp, Tiền Giang | Đồng bằng sông Cửu Long |
| Cà Mau | Cà Mau, Bạc Liêu | Đồng bằng sông Cửu Long |
| Tây Ninh | Long An (old Tây Ninh not in this data) | Đông Nam Bộ |

Decision: analysis on the 13 old provinces (keeps 1995–2025 series and 13 items for M6); `gso_rice_new2025.csv` gives the client view by new province, with yield recomputed as Σproduction ÷ Σarea. Tây Ninh is marked `partial`.

---

## 5. Data abstraction and dictionary · `gso_rice_long.csv`

Dataset type: table (flat), items = province × season × year.

| Column | Meaning | Attribute type | Direction | Key / value |
|---|---|---|---|---|
| unit_name | old province, region total or CẢ NƯỚC | categorical | — | key |
| unit_type | country / region / province | categorical | — | key (part of unit) |
| province_new_2025 | province after the 2025 merger | categorical | — | key (alternative) |
| region_new_2025 | region after Nghị quyết 306/NQ-CP | categorical | — | attribute |
| coastal | province borders the sea (8 of 13) | categorical (boolean) | — | attribute |
| season_code / season_vi | CA_NAM, DONG_XUAN, HE_THU_THU_DONG, MUA | categorical (ordered within the crop year) | — | key |
| year | calendar year of the GSO statistic | quantitative, time | sequential | key |
| year_label / is_preliminary | GSO year label; True for "Sơ bộ 2025" | categorical / boolean | — | attribute |
| area_ha | planted area | quantitative | sequential | value |
| production_t | paddy production | quantitative | sequential | value |
| yield_t_ha | reported yield (tạ/ha ÷ 10) | quantitative | sequential | value |
| yield_t_ha_calc | production ÷ area | quantitative | sequential | value (check) |
| area_kha, production_kt, yield_qha | values in published units | quantitative | sequential | value (audit) |
| flag_yield_mismatch | reported yield outside rounding range of production ÷ area | boolean | — | quality flag |
| boundary_note | Cần Thơ 1995–2003 includes Hậu Giang | text | — | quality flag |
| value_status | "empty in GSO", "zero in GSO" or blank | categorical | — | quality flag |
| source_tables | GSO tables used (area/yield/production) | text | — | provenance |

`socio_context.csv`: unit_name, year (keys); income_pc_month_kvnd, income_agri_pc_month_kvnd, poor_household_rate_pct, population_k, rural_population_k, land_area_km2, density_per_km2, agri_income_share, rural_share (quantitative, sequential values); poverty_standard, is_preliminary (attributes).
