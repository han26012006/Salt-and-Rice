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
