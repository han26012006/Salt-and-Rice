# Data cards · P12 Salt and Rice

Merged by `notebooks/01_data.ipynb`; edit the files in `data/task_parts/`. Order: GSO/NSO and FAOSTAT (T03), ERA5, GloFAS, ONI, DEM, CCKP (T04), drought–salinity events (T05), T06 review addendum (licences, cross-source issues, sources tried and not used).


---

<!-- part: data_cards_T03.md -->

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


---

<!-- part: T04_era5_openmeteo.md -->

# Data card: ERA5 qua Open-Meteo Historical API
- Nguon: Open-Meteo Historical Weather API (https://open-meteo.com/en/docs/historical-weather-api); du lieu goc ERA5 (ECMWF/Copernicus C3S). Model dung: `era5`.
- Bien: precipitation_sum (mm/ngay), temperature_2m_max, temperature_2m_mean (C), et0_fao_evapotranspiration (mm/ngay). Mui gio Asia/Bangkok.
- Do phan giai: ERA5 ~25 km (ERA5-Land ~9 km); khong phai tram do truc tiep.
- Thoi gian: 1981-01-01 den 2025-12-31. Truy cap/ chay: 2026-11-16 00:40.
- Diem lay mau: centroid tinh + 3 diem dai dien vung lua (points_rice.csv); phien ban `paddy` = trung binh cac diem. [CAN KIEM TRA toa do diem lua]
- Xu ly: ngay -> thang (tong mua, tong ET0, TB nhiet, so ngay Tmax>=35C tinh tung diem roi lay TB); thang thieu >10% ngay -> NaN; vu theo cua so thang (SEASONS trong script); chuan 1991-2020, kiem do nhay 1981-2010.
- Gioi han: luoi tho lam min cuc tri (mua lon, nong cuc bo); ET0 la tinh toan tu tai phan tich, khong do truc tiep; vung ven bien co the lan o bien.
- Giay phep/ghi nguon: theo dieu khoan Open-Meteo (CC BY 4.0, dung phi thuong mai co gioi han goi/ngay) va Copernicus. [KIEM LAI dieu khoan truoc khi nop]
- Ghi chu: Open-Meteo snap toa do ve luoi 0.25 do, 52 diem con 34 o doc lap; nhieu diem paddy cung o voi centroid. Kien Giang centroid bi day ve (9.75, 105.0) do mat na dat/bien. Diem An Giang Tri Ton nam trong o co do cao ~401 m. ERA5 ~25 km, khong phai tram do.
- Cua so vu MUA (T6-T12) la gia dinh cua nguoi lam, can xac nhan voi T02/T08.


---

<!-- part: T04_glofas_openmeteo.md -->

# Data card: Luu luong song (GloFAS v4 qua Open-Meteo Flood API)
- Nguon: Open-Meteo Flood API (https://open-meteo.com/en/docs/flood-api), du lieu GloFAS v4 (Copernicus Emergency Management Service / ECMWF).
- Bien: river_discharge (m3/s), ngay. Tram: Kratie ((12.475, 105.975)) va Tan Chau ((10.8, 105.24)); API tu snap vao o luoi ~5 km gan nhat.
- Thoi gian: 1981-01-01 den 2025-12-31; truy cap/chay: 2026-11-16 00:40.
- LUU Y QUAN TRONG: day la luu luong MO PHONG (reanalysis), khong phai so do tram. Kiem huong tin hieu voi 2016 va 2020 (script in ra); neu o luoi snap lech song chinh, doi toa do trong STATIONS.
- Xu ly: TB T1-T4 moi nam; anomaly % va z so voi 1991-2020.
- Ghi chu da kiem tra: chuoi GloFAS chi co gia tri tu 1997 (truoc do khong co so), nen discharge_dry.csv bat dau 1997 (29 nam/tram). Gia tri 99999 duoc coi la thieu.
- Kratie: o luoi mac dinh gan toa do tram (12.488, 106.018) nam tren nhanh phu (luu luong ~0), da chon o dong chinh (12.475, 105.975), TB nam ~11.300 m3/s. Tan Chau: o (10.80, 105.24), gia tri mua kho thap co the bat on, nen doi chieu them.
- Kiem huong: Kratie 2016 -26%, 2020 -55%; Tan Chau 2016 -29%, 2020 -56% (deu am, dung huong).


---

<!-- part: T04_oni_noaa.md -->

# Data card: ONI (Oceanic Nino Index)
- Nguon: NOAA CPC https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt. Chi so TB truot 3 thang cua anomaly SST vung Nino 3.4 (chuan truot 30 nam).
- Phan loai: >= +0.5 El Nino; <= -0.5 La Nina; con lai Neutral. (Dinh nghia chinh thuc NOAA yeu cau >=5 mua lien tiep; o day chi dung nguong de gan nhan theo vu.)
- Gan vao vu: TB ONI cac thang trung tam trong cua so vu.
- Truy cap/chay: 2026-11-16 00:40.


---

<!-- part: T04_dem_lowland.md -->

# Data card: DEM va ti le dien tich thap trung (tuy chon)
- DEM: Topo DEM (Minderhoud et al. 2019) hoac Copernicus DEM GLO-30. [GHI RO file nao + nguon tai + ngay tai]
- Luu y: Copernicus DEM la mo hinh be mat (gom cay/nha), lech duong o ĐBSCL; Topo DEM da hieu chinh lech nay.
- Ranh gioi tinh: [GHI RO nguon: GADM/geoBoundaries... lop 63 tinh cu hay 34 tinh moi]
- Ti le: pixel <= 0.5 / 1 / 2 m tren pixel hop le trong tinh. Tham chieu do cao: [KIEM TRA datum cua DEM]

## Da thuc hien (2026-11-16)
- DEM: Copernicus GLO-30 (DSM, ~30 m, do cao theo EGM2008), tai tu AWS Open Data (copernicus-dem-30m), ghep cac o N08-N11, E104-E107.
- Ranh gioi: geoBoundaries gbOpen VNM ADM1 (63 tinh cu, truoc sap nhap 2025), loc 13 tinh DBSCL.
- Chi so: ti le dien tich pixel co do cao <= 0.5 / 1 / 2 m, do cao TB va trung vi.
- HAN CHE: Copernicus la mo hinh be mat (DSM, gom cay va nha) nen o dong bang co xu huong CAO hon dia hinh that vai chuc cm den ~1-2 m; ti le "thap trung" co the bi danh thap. Da giac ranh gioi gom ca mat nuoc/bai trieu ven bien (do cao ~0), nen cac tinh ven bien (Ca Mau, Bac Lieu, Ben Tre) bi cao hon. An Giang/Kien Giang co nui/dao nen mean >> median, dung median hoac ti le thay mean. Neu nhom co Topo DEM (Minderhoud 2019) nen doi chieu.


---

<!-- part: T04_cckp_context.md -->

# Data card: World Bank CCKP (hinh boi canh)
- Nguon: World Bank Climate Change Knowledge Portal (https://climateknowledgeportal.worldbank.org). CSV tai tay roi chuan hoa ve year/scenario/median[/p10/p90].
- [GHI RO: bien, kich ban SSP, mo hinh/ensemble, vung (VN hay ĐBSCL), ky tham chieu, ngay tai]
- Chi dung lam boi canh mo dau cau chuyen, khong dua vao phan tich dinh luong.

## Da thuc hien (2026-11-16)
- Nguon: World Bank CCKP, kho du lieu cong khai S3 `wbg-cckp` (data/cmip6-x0.25/tas/ensemble-all-{historical,ssp245,ssp585}), file timeseries-tas-annual-mean, thong ke median, p10, p90 cua ensemble CMIP6 (luoi 0.25 do).
- Xu ly: TB khong gian trong khung vi do 8.4-11.0, kinh do 104.4-107.0 (khung bao DBSCL, gom ca bien ven bo); khong phai trung binh theo tinh.
- Ket qua: cckp_tas_delta.csv (year, scenario, median, p10, p90) va cckp_context.png. Historical 1950-2014, SSP2-4.5 va SSP5-8.5 2015-2100. Vung mau = p10-p90 giua cac mo hinh.
- Bien: nhiet do TB nam (tas). Neu nhom muon luong mua thi lap lai voi bien pr.


---

<!-- part: data_card_events.md -->

# Data card — Drought and salinity event dataset

## 1. Provenance and dataset development

The sources include disaster-management and agricultural agency reports, government directives and plans, UN/UNDP/UNICEF/IFRC reports and joint assessments, scientific studies, cited monitoring records, and journalism drawing on technical authorities or field reporting. The `Sources` sheet records the author or organisation, publication date, URL, evidence locator, information origin, access date, access status and notes on conditions of use.

Each numerical statement is retained in `Observations` with an observation ID, metric, unit, qualifier, scope and source. `Events` is the selection and interpretation layer by province, year and hazard type; it does not reproduce every figure in each document. Approximate bar heights are not converted into exact hectares, populations or households lacking water are not converted into damaged area, and area at risk is not treated as observed damage.

The access date stored in Excel is 14 November 2026. Source publication dates may specify only a year or month; missing date components are not invented. Publication year can differ from occurrence year: for example, a 2023 article describes 2022 monitoring, and a 2025 review describes 2024 events.

## 2. Temporal and geographical scope and coverage

**Study frame:** 1998–2024. `Events` actually contains records for 12 years: **1998, 2002, 2003, 2004, 2005, 2010, 2011, 2016, 2018, 2020, 2022 and 2024**. This is not a complete annual series. `Observations` has no quantitative observation for 2018; that year is supported by scoped statements in the sources.

**Geography:** the 13 Mekong Delta provinces and centrally governed city under the naming system preceding the 2025 administrative reorganisation: An Giang, Bạc Liêu, Bến Tre, Cà Mau, Cần Thơ, Đồng Tháp, Hậu Giang, Kiên Giang, Long An, Sóc Trăng, Tiền Giang, Trà Vinh and Vĩnh Long. These historical names are join conventions, not a claim that all 13 boundaries remained unchanged throughout 1998–2024. For older documents, check the province name and described location before mapping them; do not assume every year has been reallocated using GIS boundaries.

**`REGION` is retained** in `Observations` for regional or river-system measurements. It is not a fourteenth province. There are nine REGION rows; read their `river`, `scope`, salinity threshold and qualifier. Do not join REGION to a province–year key or assign its entire value to every river-adjacent province. Any other combined geographical labels must also be interpreted within their source scope rather than divided equally.

The 2015–2016, 2019–2020 and 2023–2024 dry seasons are assigned to their ending years: 2016, 2020 and 2024. An annual label does not establish exposure in every rice season of that year.

## 3. Workbook structure and size

| Sheet | Row meaning or purpose | Size |
|---|---|---|
| `Summary` | Summary and selected-year matrix; D = drought, S = salinity, ? = insufficient evidence, not zero. | Presentation layer; use the detailed records for analysis. |
| `Events` | A year × historical province × hazard/status combination, keyed by `event_id`. | 106 rows: 52 drought, 53 salinity and one flood. |
| `Observations` | A source- and scope-specific quantitative statement, keyed by `observation_id`. | 73 rows: 42 ha, 15 km, 10 percent and six g/L. |
| `Sources` | A document, keyed by `source_id`. | 34 sources, S01–S34. |

Of the 106 rows, 97 are `documented`; nine contain scoped negative statements, context or insufficient evidence. Having inventory rows for all 13 provinces does not mean all experienced a positive event or quantified damage. A combined drought–salinity episode can have two hazard rows, so 97 rows do not represent 97 independent physical episodes.

There are 24 groups with a `primary` role: 23 rows contain `rice_damage_ha`, while one Sóc Trăng 2024 row contains only complete-loss area in `rice_area_total_loss_ha`. There are 19 `reference_only` rows and 63 `not_quantified` rows. The 24 groups are not 24 directly additive damage-area totals.

**English-edition compatibility:** the original tabs `TongQuan`, `SuKien`, `QuanTrac` and `Nguon` are named `Summary`, `Events`, `Observations` and `Sources` in this edition. The display field `event_type_vi` is renamed `event_type_label`, with English labels. The canonical `event_type`, all join keys, IDs, numerical values and URLs are retained. Province names and other geographical proper names may retain Vietnamese spelling for reliable joins. Scripts using the old tab names or display-field name must use the new names.

## 4. Fields and units

| Field group | Meaning and rules |
|---|---|
| `event_id`, `year`, `province_old`, `event_type` | Event keys and scope; `event_type` is drought, salinity or flood. |
| `event_type_label` | English display label; use `event_type` as the canonical hazard category. |
| `event_status`, `event_present`, `widespread_event_present`, `severe_event_present`, `absence_scope` | Separate occurrence evidence from negatives limited by severity or reporting period. Do not collapse them into a context-free binary flag. |
| `rice_damage_ha` | Hectares; interpret with `rice_damage_metric`, `rice_damage_scope`, `rice_damage_qualifier` and `rice_damage_observation_id`. The field name does not make all values the same type of damage. |
| `rice_area_total_loss_ha` and companion fields | Hectares completely lost, with separate observation ID and scope; this can be a subset of damaged area. |
| `rice_area_damage_share_pct` and companion fields | Percentage of rice area damaged or lost using the source denominator; not percentage yield reduction. |
| `salinity_intrusion_km` | River- and date-specific salinity-front distance in kilometres; read with `river`, `salinity_threshold_g_l`, `intrusion_scope`, `intrusion_qualifier`, `intrusion_measure_type` and `intrusion_observation_id`. |
| `emergency_declared`, `emergency_source_id` | Value 1 indicates matching declaration evidence. A blank means no matching evidence in this dossier, not confirmed absence of a declaration. |
| `verification`, `independent_source_count`, `verification_note` | Corroboration of occurrence, not a substitute for checking numerical accuracy. |
| `severity_verification` | Evidential support for quantification; trace the specific observation ID. |
| `impact_group_id`, `impact_value_role` | Shared impact group and value-owning row; prevent duplicate addition across drought and salinity. |
| `source_1/2`, URL, locator, `notes`, `accessed_date` | Source traceability, evidence locations, exceptions and stored access date. |

The units in `Observations` are **ha, km, percent and g/L**. `percent` is stored on a 0–100 scale, not 0–1. Thresholds of 1 g/L and 4 g/L are not interchangeable. Some sources use ‰, represented by the workbook's g/L convention; retain the original context rather than implying an exact conversion across all measurement methods. Salinity concentration in g/L is not intrusion distance in km.

### Distinguishing area measures

| `Observations.metric` | Interpretation |
|---|---|
| `rice_area_damaged`, `rice_area_direct_damage` | Damaged or directly damaged rice area under the source definition. |
| `rice_area_affected`, `rice_area_salt_affected`, `rice_area_drought_affected`, `rice_area_water_shortage` | Area affected generally, by salinity, by drought or by water shortage; not automatically complete loss. |
| `rice_area_reduced_yield`, `rice_area_damaged_or_reduced_yield` | Area with reduced yield or in a combined damage/reduced-yield category; hectares are not the amount of yield reduction. |
| `rice_area_total_loss` | Completely lost rice area. |
| `rice_area_unplanted` | Area not planted; keep separate from damaged rice already planted. |
| `share_rice_area_damaged_or_lost` | Share of rice area damaged or lost; do not add across provinces with different denominators. |
| `intrusion_distance` | Salinity-front distance by threshold and river. |
| `station_salinity`, `station_max_salinity` | Station concentration; a station maximum is not a province-wide or full-season maximum. |

Retain qualifiers: `exact_reported` means the number as printed, not zero measurement error; `approximate` means approximately; `nearly` means nearly; `greater_than` means more than; `up_to` means up to; `range_upper_bound_*` means the upper bound of the range encoded in the qualifier; `reported_reach` means a reported salinity front; `derived_sum_disjoint_components` means a sum derived from non-overlapping components. Keep qualifiers when exporting charts or CSV files.

## 5. Extraction, verification and review

The workflow identifies the correct document and location; distinguishes occurrence year from publication date; extracts each metric with its unit and scope; stores quantitative statements in `Observations`; selects appropriate values for `Events`; checks the origin of information; and records discrepancies and unknowns rather than filling them by assumption.

Hân's manual review is recorded as completed based on the information Hân supplied when finalising the dataset. AI assisted preparation and structural checking; this assistance remains part of its provenance. No review date or signature is assigned where it has not been supplied. Review does not extend the scope of the original evidence.

| `verification` | Rows | Interpretation |
|---|---:|---|
| `verified` | 10 | At least two occurrence-evidence streams distinguished by origin: Bến Tre 2016 and Bến Tre/Cà Mau/Kiên Giang/Trà Vinh 2020, each with drought and salinity rows. |
| `single-source` | 93 | One usable stream, or independence of the second source has not been established. Includes some scoped negatives. |
| `not_assessed` | 3 | Context/risk or insufficient evidence; not a verified finding of no occurrence. |

Two URLs do not automatically mean two independent sources. S08 includes Ben Tre field reporting and S13 includes assessments in four provinces, but reproduced administrative statistics still constitute one stream for a number. In the workbook, `severity_verification` has 53 `single-source` and 53 `not_quantified` rows; no quantified row is independently labelled `verified`. Rereading a source alone does not raise its verification level.

## 6. Status, blanks and scoped negative statements

| `event_status` | Rows | Use |
|---|---:|---|
| `documented` | 97 | Evidence of occurrence; `event_present=1`. |
| `no_severe_event_reported` | 2 | Tiền Giang winter–spring 2017–2018 up to the bulletin date: no severe drought/salinity, not absence throughout the year. |
| `no_widespread_event_reported` | 2 | Vĩnh Long 2018: no widespread drought/salinity; local occurrence is not excluded. |
| `no_direct_salinity_impact_reported` | 2 | An Giang/Đồng Tháp 2020: a statement within S11's reporting scope, not an annual negative. |
| `risk_context_only` | 2 | An Giang/Đồng Tháp 2024: risk or response planning, not counted as observed occurrence. |
| `not_documented` | 1 | Đồng Tháp 2016: insufficient province-specific evidence in the sources used. |

Non-positive rows retain a blank `event_present`; separate severity flags can be zero when supported within the exact source scope. A blank may mean no matching number, not applicable, or a value stored on a primary row; read both status and role. Do not convert blanks into zero. Good yields do not establish absence of drought/salinity, and distance from the coast does not establish absence of drought.

## 7. Rules for intrusion distances and damage figures

**Salinity fronts:** use `salinity_intrusion_km`, which has five values in `Events`, rather than `salinity_intrusion_max_km`. They are approximately 60 km for Bến Tre 2005, approximately 60 km for Bến Tre 2010, a reported 88 km on the Hàm Luông for Bến Tre 2020, up to 110 km on the Vàm Cỏ for Long An 2020, and the 45 km upper bound of a 30–45 km range for Sóc Trăng 2024. Each is time-, threshold- and river-specific; none is asserted to be a full-season provincial maximum. `Observations` retains 15 distance observations, including REGION values and several rivers; not every observation is selected into `Events`.

**Duplicate prevention:** `primary` identifies the row storing an additive value; `reference_only` points to the same `impact_group_id` without repeating the area. Primary ownership is a storage rule, not a conclusion that only the hazard on that row caused the damage. Percentage values can still appear on reference rows; do not SUM percentages.

For example, Cà Mau 2020 has drought and salinity rows, but 20,495.1 ha is stored only once. The 2020 `rice_damage_ha` total in `Events` is **63,636.8 ha**, equal to the sum of unique groups in the selected S16 series. S16 prints **63,636.7 ha**, a **0.1 ha** difference; preserve the original values rather than forcing a match. Do not add 20,495.1 ha again because two hazards are present.

Do not add complete-loss area to total damage if it is a subset. Sóc Trăng 2024 has 33 ha at the March snapshot and 43 ha at the April snapshot; the latter is not 33 + 43. Bến Tre 2005 is an explicitly documented derived sum: 6,525 ha with reduced yield + a separate 301 ha completely lost = 6,826 ha, traced through O070 and its component notes.

**Joining:** `Events` is not unique by province–year because several hazards can be present. Before joining to rice data, create a province–year table with explicit selection/grouping rules. Avoid direct joins that multiply rows; do not join REGION as a province. If an annual figure is repeated across seasons, do not SUM those copies. A 13 × 27 = 351 province–year framework, if created for the pipeline, is only a technical scaffold; this workbook does not contain complete measured data for all 351 keys.

## 8. Dossier quality checks

The two accompanying documents were checked against the attached workbook for row counts, column names, source/observation IDs, references and the 2020 total. The statistics in this card describe this edition. The source catalogue identifies which documents support each event and observation ID so recipients can reopen the appropriate location rather than rely on an unannotated URL list.

Structural consistency and traceability do not guarantee error-free original documents, replace field measurements or reconcile every definition. Some Trà Vinh 2020 figures differ by source, season or period; the S16 series is selected for consistency, not asserted to be the sole definitive final value.

## 9. Limitations and appropriate interpretation

- Coverage varies by year and province with public documentation and retrievability; do not estimate actual disaster frequency from row counts while ignoring missing data.
- Historical place names, province-splitting dates and reporting boundaries can differ; complete historical reallocation to one fixed boundary system is not guaranteed.
- Damage figures can differ by date, season, severity and denominator; do not sum all observations or compare them as one definition.
- Most quantitative evidence has one information stream; administrative numbers repeated in newspapers are not independent measurements.
- River/station salinity fronts, thresholds and reporting times do not represent exposure of an entire province or all its rice area.
- There is only one flood-context row, for Vĩnh Long 2018; this is not a complete flood inventory.
- A blank emergency declaration does not mean none occurred; some statuses are supported by reports without original decision numbers.
- Salinity barriers, crop calendars and adaptation affect losses; salinity occurrence does not imply a fixed yield reduction.
- Do not use this table alone for causal attribution, compensation, insurance or real-time operational warnings.
- URLs and page content can change; record the source ID, locator, access date and workbook edition received.


---

<!-- part: T06_card_addendum.md -->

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
