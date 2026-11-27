# openmeteo_elevation_grid_0p05deg_2026-11-24.csv

* **What:** surface elevation (m) at 2,703 points, a regular 0.05° grid, lon 104.40–106.90 (51 columns) × lat 8.55–11.15 (53 rows), covering the 13 pre-2025 Mekong Delta provinces.
* **Source:** Open-Meteo Elevation API (`https://api.open-meteo.com/v1/elevation`), which returns the Copernicus DEM GLO-90 (90 m) value at each point. Copernicus DEM © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA; Open-Meteo data licence CC BY 4.0.
* **How collected:** 24/11/2026, by Đ.Minh with an AI assistant, through the browser (batched GET requests of ≤ 100 points, 62 s back-off after one HTTP 429). Values are integers as returned (m). Sea and open water return 0. Integrity check: n = 2,703, Σ = 11,059, Σ(i·v) = 21,660,324 matched between the browser array and this file.
* **Use:** M8 terrain view (C14) and its 2D twin (C13), `05_beyond_flat.ipynb`. Point samples, not cell means; a surface model (trees, buildings) that reads high in the delta (L10). Province shares derived from it are compared against the GLO-30 statistics in `province_dim.csv` as a check.
* **Do not edit** (data/raw is add-only).
