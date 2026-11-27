#!/usr/bin/env python3
"""
P12 Salt & Rice, T04: Lop khi hau & thuy van
============================================
Outputs (thu muc --out, mac dinh ./data):
  processed/climate_monthly.csv       thang x tinh x phien ban (centroid | paddy)
  processed/climate_season_anom.csv   vu x tinh x nam: anomaly mua/nhiet/ngay nong, SPEI-3, ONI
  processed/oni.csv                   ONI theo thang trung tam
  processed/discharge_dry.csv         luu luong mua kho (T1-T4) Kratie / Tan Chau, anomaly
  processed/elevation_by_province.csv ti le dien tich thap trung theo tinh (can --dem, --boundaries)
  processed/cckp_context.png          hinh boi canh du phong (can CSV CCKP tai tay, xem README)
  data_cards/*.md                     data card cho tung nguon
  raw/...                             cache JSON/TXT (chay lai se dung cache, khong goi lai API)

Chay:  python fetch_climate.py --steps all --out data
       python fetch_climate.py --steps climate,season --start 1991   (nhe hon, bo kiem do nhay 1981-2010)
"""
import argparse
import calendar
import datetime as dt
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from scipy import special, stats

# ----------------------------------------------------------------------------
# CAU HINH
# ----------------------------------------------------------------------------
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
FLOOD_URL = "https://flood-api.open-meteo.com/v1/flood"
ONI_URLS = [
    "https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt",
    "https://psl.noaa.gov/data/correlation/oni.data",
]
DAILY_VARS = ["precipitation_sum", "temperature_2m_max", "temperature_2m_mean",
              "et0_fao_evapotranspiration"]
BASE = (1991, 2020)   # chuan WMO
ALT = (1981, 2010)    # kiem do nhay
HOT_T = 35.0          # Tmax >= 35 C

# Cua so vu theo NAM THU HOACH Y: (lech nam, thang) bat dau -> ket thuc. Cac vu chong lan nhau
# (T8 thuoc ca HT va TD; T11 thuoc ca TD va DX) la co chu y: moi vu dung cua so khi hau cua rieng no.
# [CAN XAC NHAN] voi lich thoi vu thuc te tu T02/T08. MUA (lua mua) la gia dinh cua T04, chua co trong sheet.
SEASONS = {
    "DX": ((-1, 11), (0, 3)),
    "HT": ((0, 4), (0, 8)),
    "TD": ((0, 8), (0, 11)),
    "MUA": ((0, 6), (0, 12)),
}

# 13 tinh DBSCL cu. centroid = trung tam tinh (tam thanh pho/thi xa tinh ly). Cac diem 'paddy' = diem dai dien
# cac huyen trong lua chinh, toa do XAP XI lay theo tri nho, [CAN KIEM TRA tren ban do / lop dat lua
# (vd. ESA WorldCover cropland, MODIS) truoc khi chot]. Co the sua truc tiep points_rice.csv.
PROVINCES = {
    "Long An":     dict(c=(10.54, 106.41), p=[(10.78, 105.94, "Moc Hoa"), (10.60, 106.06, "Tan Thanh"), (10.60, 106.17, "Thu Thua")]),
    "Tien Giang":  dict(c=(10.36, 106.36), p=[(10.41, 106.12, "Cai Lay"), (10.34, 105.94, "Cai Be"), (10.50, 106.20, "Tan Phuoc")]),
    "Ben Tre":     dict(c=(10.24, 106.38), p=[(10.04, 106.60, "Ba Tri"), (10.17, 106.50, "Giong Trom"), (9.93, 106.52, "Thanh Phu")]),
    "Vinh Long":   dict(c=(10.25, 105.97), p=[(10.05, 105.99, "Tam Binh"), (10.12, 105.77, "Binh Tan"), (9.97, 105.92, "Tra On")]),
    "Tra Vinh":    dict(c=(9.93, 106.34),  p=[(9.80, 106.45, "Cau Ngang"), (9.70, 106.28, "Tra Cu"), (9.82, 106.23, "Tieu Can")]),
    "Dong Thap":   dict(c=(10.46, 105.63), p=[(10.53, 105.84, "Thap Muoi"), (10.62, 105.50, "Thanh Binh"), (10.35, 105.52, "Lap Vo")]),
    "An Giang":    dict(c=(10.37, 105.43), p=[(10.28, 105.25, "Thoai Son"), (10.57, 105.23, "Chau Phu"), (10.41, 105.00, "Tri Ton")]),
    "Kien Giang":  dict(c=(10.01, 105.08), p=[(9.90, 105.32, "Giong Rieng"), (9.73, 105.28, "Go Quao"), (10.11, 105.29, "Tan Hiep")]),
    "Can Tho":     dict(c=(10.03, 105.78), p=[(10.05, 105.58, "Thoi Lai"), (10.10, 105.43, "Co Do"), (10.17, 105.40, "Vinh Thanh")]),
    "Hau Giang":   dict(c=(9.78, 105.47),  p=[(9.68, 105.57, "Long My"), (9.80, 105.57, "Vi Thuy"), (9.78, 105.83, "Phung Hiep")]),
    "Soc Trang":   dict(c=(9.60, 105.97),  p=[(9.56, 105.99, "My Xuyen"), (9.50, 105.72, "Thanh Tri"), (9.79, 105.99, "Ke Sach")]),
    "Bac Lieu":    dict(c=(9.29, 105.72),  p=[(9.51, 105.40, "Hong Dan"), (9.43, 105.43, "Phuoc Long"), (9.24, 105.44, "Gia Rai")]),
    "Ca Mau":      dict(c=(9.18, 105.15),  p=[(9.35, 105.08, "Thoi Binh"), (9.10, 104.98, "Tran Van Thoi"), (8.95, 105.02, "Cai Nuoc")]),
}
STATIONS = {"Kratie": (12.475, 105.975), "Tan Chau": (10.80, 105.24)}  # GloFAS tu snap vao o luoi gan nhat
DRY_MONTHS = (1, 2, 3, 4)

# ----------------------------------------------------------------------------
# TIEN ICH
# ----------------------------------------------------------------------------
class DailyLimit(RuntimeError):
    pass


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def get_cached(url, params, cache_path, as_text=False):
    """GET co cache + retry. Gioi han ngay cua Open-Meteo -> DailyLimit (chay lai hom sau, cache giu nguyen)."""
    cache_path = Path(cache_path)
    if cache_path.exists():
        return cache_path.read_text(encoding="utf8") if as_text else json.loads(cache_path.read_text(encoding="utf8"))
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    for k in range(6):
        r = requests.get(url, params=params, timeout=180,
                         headers={"User-Agent": "UEH-P12-student-project (academic)"})
        if r.status_code == 200:
            cache_path.write_text(r.text, encoding="utf8")
            return r.text if as_text else r.json()
        waits = 0
        while r.status_code == 429 and "Hourly" in r.text and waits < 48:
            waits += 1
            log(f"  Hourly limit, doi 5 phut (lan {waits}/48) ...")
            time.sleep(300)
            r = requests.get(url, params=params, timeout=180,
                             headers={"User-Agent": "UEH-P12-student-project (academic)"})
        if r.status_code == 200:
            cache_path.write_text(r.text, encoding="utf8")
            return r.text if as_text else r.json()
        body = r.text[:300]
        if r.status_code == 429 and ("Daily" in body or "daily" in body):
            raise DailyLimit(body)
        if r.status_code in (429, 500, 502, 503, 504):
            wait = 15 * (k + 1)
            log(f"  HTTP {r.status_code}, doi {wait}s ... {body[:120]}")
            time.sleep(wait)
            continue
        raise RuntimeError(f"HTTP {r.status_code}: {body}")
    raise RuntimeError(f"Het so lan thu: {url}")


def snap_era5(v, step=0.25):
    """Open-Meteo/ERA5 tu lam tron toa do ve luoi 0.25 do (da kiem tren 11/11 phan hoi that)."""
    return round(round(v / step) * step, 4)


def fetch_daily(lat, lon, start, end, model, raw_dir):
    """Open-Meteo Historical API -> DataFrame ngay (index = date).
    Voi model era5 toa do duoc snap ve o luoi 0.25 do: cac diem cung o luoi chi goi API 1 lan (tiet kiem han muc)."""
    la, lo = (snap_era5(lat), snap_era5(lon)) if model == "era5" else (lat, lon)
    d_ = Path(raw_dir) / "era5"
    tag = f"{la:.3f}_{lo:.3f}_{start}_{end}_{model}.json"
    legacy = d_ / f"{lat:.3f}_{lon:.3f}_{start}_{end}_{model}.json"   # cache cu (chua snap)
    if not (d_ / tag).exists() and legacy.exists():
        (d_ / tag).write_text(legacy.read_text(encoding="utf8"), encoding="utf8")
    js = get_cached(ARCHIVE_URL, dict(latitude=la, longitude=lo, start_date=start, end_date=end,
                                      daily=",".join(DAILY_VARS), timezone="Asia/Bangkok", models=model),
                    d_ / tag)
    d = js["daily"]
    df = pd.DataFrame({"precip": d["precipitation_sum"], "tmax": d["temperature_2m_max"],
                       "tmean": d["temperature_2m_mean"], "et0": d["et0_fao_evapotranspiration"]},
                      index=pd.to_datetime(d["time"]))
    return df


def fetch_discharge(lat, lon, start, end, raw_dir):
    tag = f"{lat:.3f}_{lon:.3f}_{start}_{end}.json"
    js = get_cached(FLOOD_URL, dict(latitude=lat, longitude=lon, start_date=start, end_date=end,
                                    daily="river_discharge"), Path(raw_dir) / "glofas" / tag)
    d = js["daily"]
    q = pd.Series(d["river_discharge"], index=pd.to_datetime(d["time"]), name="q", dtype=float)
    return q.where(q < 99000)  # 99999 = gia tri thieu, GloFAS co du lieu tu 1997


def fetch_oni_text(raw_dir):
    last = None
    for u in ONI_URLS:
        try:
            return u, get_cached(u, {}, Path(raw_dir) / "oni" / Path(u).name, as_text=True)
        except Exception as e:  # noqa
            last = e
            log(f"  ONI: {u} loi: {e}")
    raise RuntimeError(f"Khong tai duoc ONI: {last}")


# ----------------------------------------------------------------------------
# 1) DIEM LAY MAU
# ----------------------------------------------------------------------------
def write_points(out):
    rows = []
    for prov, v in PROVINCES.items():
        rows.append(dict(province=prov, version="centroid", point_id=f"{prov}-C", lat=v["c"][0], lon=v["c"][1], note="centroid"))
        for i, (la, lo, nm) in enumerate(v["p"], 1):
            rows.append(dict(province=prov, version="paddy", point_id=f"{prov}-P{i}", lat=la, lon=lo, note=nm))
    path = Path(out) / "processed" / "points_rice.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():  # khong de len file da chinh tay
        pd.DataFrame(rows).to_csv(path, index=False)
    return pd.read_csv(path)


# ----------------------------------------------------------------------------
# 2) NGAY -> THANG
# ----------------------------------------------------------------------------
def monthly_from_daily(df):
    g = df.groupby([df.index.year, df.index.month])
    m = pd.DataFrame({
        "precip_mm": g["precip"].sum(min_count=1),
        "tmax_mean": g["tmax"].mean(),
        "tmean_mean": g["tmean"].mean(),
        "et0_mm": g["et0"].sum(min_count=1),
        "hot_days_35": g["tmax"].apply(lambda s: (s >= HOT_T).sum()),
        "n_days": g["precip"].count(),
    })
    m.index.names = ["year", "month"]
    m = m.reset_index()
    dim = [calendar.monthrange(y, mo)[1] for y, mo in zip(m.year, m.month)]
    m["days_in_month"] = dim
    bad = m.n_days < 0.9 * np.array(dim)  # thang thieu du lieu (vd thang cuoi chua tron) -> NaN
    cols = ["precip_mm", "tmax_mean", "tmean_mean", "et0_mm", "hot_days_35"]
    m.loc[bad, cols] = np.nan
    return m


def build_monthly(points, start, end, model, raw_dir):
    parts = []
    n = len(points)
    for i, r in enumerate(points.itertuples(), 1):
        log(f"[{i}/{n}] {r.point_id} ({r.lat},{r.lon})")
        m = monthly_from_daily(fetch_daily(r.lat, r.lon, start, end, model, raw_dir))
        m["province"], m["version"], m["point_id"] = r.province, r.version, r.point_id
        parts.append(m)
        time.sleep(0.3)
    allm = pd.concat(parts, ignore_index=True)
    # paddy = trung binh cac diem (ngay nong dem tung diem roi lay trung binh); centroid giu nguyen
    num = ["precip_mm", "tmax_mean", "tmean_mean", "et0_mm", "hot_days_35", "n_days"]
    agg = allm.groupby(["province", "version", "year", "month", "days_in_month"], as_index=False)[num].mean()
    agg["n_points"] = allm.groupby(["province", "version", "year", "month", "days_in_month"]).size().values
    return agg.sort_values(["province", "version", "year", "month"]).reset_index(drop=True)


# ----------------------------------------------------------------------------
# 3) SPEI-3 (log-logistic 3 tham so, PWM khong chech; Vicente-Serrano et al. 2010)
# ----------------------------------------------------------------------------
def _pwm_ub(x):
    x = np.sort(np.asarray(x, float))
    n = len(x)
    i = np.arange(1, n + 1)
    b0 = x.mean()
    b1 = np.sum((i - 1) / (n - 1) * x) / n
    b2 = np.sum((i - 1) * (i - 2) / ((n - 1) * (n - 2)) * x) / n
    return b0, b0 - b1, b0 - 2 * b1 + b2


def loglogistic_fit(x):
    w0, w1, w2 = _pwm_ub(x)
    den = 6 * w1 - w0 - 6 * w2
    if den == 0:
        return None
    beta = (2 * w1 - w0) / den
    if not np.isfinite(beta) or beta <= 1.0:
        return None
    g1, g2 = special.gamma(1 + 1 / beta), special.gamma(1 - 1 / beta)
    alpha = (w0 - 2 * w1) * beta / (g1 * g2)
    gamma = w0 - alpha * g1 * g2
    return alpha, beta, gamma


def loglogistic_cdf(x, alpha, beta, gamma):
    x = np.asarray(x, float)
    F = np.full(x.shape, np.nan)
    ok = np.isfinite(x)
    above = ok & (x > gamma)
    F[above] = 1.0 / (1.0 + (alpha / (x[above] - gamma)) ** beta)
    F[ok & ~above] = 0.0
    return F


def compute_spei(monthly_group, scale=3, ref=BASE):
    """monthly_group: 1 tinh x 1 phien ban, du thang lien tuc. Tra Series SPEI cung index."""
    g = monthly_group.sort_values(["year", "month"]).reset_index(drop=True)
    d = (g.precip_mm - g.et0_mm)
    roll = d.rolling(scale, min_periods=scale).sum()
    out = pd.Series(np.nan, index=g.index)
    for mo in range(1, 13):
        sel = (g.month == mo)
        refmask = sel & (g.year >= ref[0]) & (g.year <= ref[1]) & roll.notna()
        if refmask.sum() < 20:
            continue
        p = loglogistic_fit(roll[refmask].values)
        if p is None:
            continue
        F = loglogistic_cdf(roll[sel].values, *p)
        out[sel] = stats.norm.ppf(np.clip(F, 1e-6, 1 - 1e-6))
    out[roll.isna()] = np.nan
    return pd.Series(out.values, index=monthly_group.sort_values(["year", "month"]).index)


def add_spei(monthly):
    monthly = monthly.sort_values(["province", "version", "year", "month"]).reset_index(drop=True)
    monthly["spei3"] = np.nan
    for _, g in monthly.groupby(["province", "version"]):
        # thang phai lien tuc de rolling dung
        ym = g.year * 12 + g.month
        assert (ym.diff().dropna() == 1).all(), "Chuoi thang khong lien tuc"
        monthly.loc[g.index, "spei3"] = compute_spei(g).values
    return monthly


# ----------------------------------------------------------------------------
# 4) ONI
# ----------------------------------------------------------------------------
_CENTER = {"DJF": 1, "JFM": 2, "FMA": 3, "MAM": 4, "AMJ": 5, "MJJ": 6,
           "JJA": 7, "JAS": 8, "ASO": 9, "SON": 10, "OND": 11, "NDJ": 12}
_SEAS = list(_CENTER)


def parse_oni(text):
    rows = []
    for line in text.splitlines():
        t = line.split()
        if len(t) >= 4 and t[0] in _CENTER:          # CPC: SEAS YR TOTAL ANOM
            rows.append((int(t[1]), _CENTER[t[0]], t[0], float(t[3])))
        elif len(t) == 13 and t[0].isdigit():        # PSL: YEAR + 12 gia tri DJF..NDJ
            for s, v in zip(_SEAS, t[1:]):
                if float(v) > -90:
                    rows.append((int(t[0]), _CENTER[s], s, float(v)))
    if not rows:
        raise ValueError("Khong parse duoc ONI")
    df = pd.DataFrame(rows, columns=["year", "month_center", "season3", "oni"])
    df["phase"] = np.where(df.oni >= 0.5, "El Nino", np.where(df.oni <= -0.5, "La Nina", "Neutral"))
    return df.sort_values(["year", "month_center"]).reset_index(drop=True)


# ----------------------------------------------------------------------------
# 5) VU + ANOMALY
# ----------------------------------------------------------------------------
def season_months(Y, a, b):
    (oa, ma), (ob, mb) = a, b
    y, m = Y + oa, ma
    end = (Y + ob, mb)
    out = []
    while (y, m) <= end:
        out.append((y, m))
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def build_season(monthly, oni, seasons=SEASONS):
    oni_map = {(r.year, r.month_center): r.oni for r in oni.itertuples()}
    rows = []
    for (prov, ver), g in monthly.groupby(["province", "version"]):
        g = g.set_index(["year", "month"])
        y0, y1 = int(g.index.get_level_values(0).min()), int(g.index.get_level_values(0).max())
        for s, (a, b) in seasons.items():
            for Y in range(y0 + 1, y1 + 1):
                ms = season_months(Y, a, b)
                sub = g.reindex(ms)
                if sub.precip_mm.isna().any() or sub.et0_mm.isna().any():
                    continue
                on = [oni_map.get(k) for k in ms]
                on_mean = float(np.mean([v for v in on if v is not None])) if any(v is not None for v in on) else np.nan
                rows.append(dict(province=prov, version=ver, season=s, year=Y, n_months=len(ms),
                                 precip_mm=sub.precip_mm.sum(), tmean_c=sub.tmean_mean.mean(),
                                 tmax_c=sub.tmax_mean.mean(), et0_mm=sub.et0_mm.sum(),
                                 hot_days_35=sub.hot_days_35.sum(),
                                 spei3_end=sub.spei3.iloc[-1], spei3_min=sub.spei3.min(),
                                 oni_mean=on_mean))
    st = pd.DataFrame(rows)
    st["enso_phase"] = np.where(st.oni_mean >= 0.5, "El Nino", np.where(st.oni_mean <= -0.5, "La Nina", "Neutral"))
    keys = ["province", "version", "season"]
    for tag, (b0, b1) in (("", BASE), ("_b8110", ALT)):
        ref = st[(st.year >= b0) & (st.year <= b1)].groupby(keys).agg(
            bP=("precip_mm", "mean"), bT=("tmean_c", "mean"), bX=("tmax_c", "mean"), bH=("hot_days_35", "mean")).reset_index()
        st = st.merge(ref, on=keys, how="left")
        st[f"precip_anom_pct{tag}"] = (st.precip_mm - st.bP) / st.bP * 100
        st[f"tmean_anom_c{tag}"] = st.tmean_c - st.bT
        st[f"tmax_anom_c{tag}"] = st.tmax_c - st.bX
        st[f"hot_days_anom{tag}"] = st.hot_days_35 - st.bH
        st = st.drop(columns=["bP", "bT", "bX", "bH"])
    return st.sort_values(keys + ["year"]).reset_index(drop=True)


# ----------------------------------------------------------------------------
# 6) LUU LUONG MUA KHO
# ----------------------------------------------------------------------------
def build_discharge(start, end, raw_dir):
    rows = []
    for name, (la, lo) in STATIONS.items():
        q = fetch_discharge(la, lo, start, end, raw_dir)
        dry = q[q.index.month.isin(DRY_MONTHS)]
        by = dry.groupby(dry.index.year).agg(dry_mean_m3s="mean", dry_min_m3s="min", n_days="count")
        base = by.loc[BASE[0]:BASE[1], "dry_mean_m3s"].mean()
        sd = by.loc[BASE[0]:BASE[1], "dry_mean_m3s"].std()
        by = by[by.n_days >= 0.9 * 120]
        by["baseline_mean_m3s"] = base
        by["anom_pct"] = (by.dry_mean_m3s - base) / base * 100
        by["anom_z"] = (by.dry_mean_m3s - base) / sd
        by["station"], by["grid_snap_lat_lon_input"] = name, f"{la},{lo}"
        rows.append(by.reset_index(names="year"))
    return pd.concat(rows, ignore_index=True)


# ----------------------------------------------------------------------------
# 7) DEM / THAP TRUNG (tuy chon)
# ----------------------------------------------------------------------------
def build_elevation(dem_path, boundaries_path, name_col, out_csv, thresholds=(0.5, 1.0, 2.0)):
    import geopandas as gpd  # noqa
    import rasterio
    from rasterio.mask import mask
    gdf = gpd.read_file(boundaries_path)
    rows = []
    with rasterio.open(dem_path) as src:
        gdf = gdf.to_crs(src.crs)
        for _, r in gdf.iterrows():
            try:
                arr, _t = mask(src, [r.geometry], crop=True, nodata=src.nodata)
            except ValueError:
                continue
            a = arr[0].astype(float)
            if src.nodata is not None:
                a[a == src.nodata] = np.nan
            valid = np.isfinite(a)
            if valid.sum() == 0:
                continue
            row = {"province_src": r[name_col], "n_pixels": int(valid.sum()),
                   "elev_mean_m": float(np.nanmean(a)), "elev_median_m": float(np.nanmedian(a))}
            for t in thresholds:
                row[f"share_le_{str(t).replace('.', 'p')}m"] = float((a[valid] <= t).mean())
            rows.append(row)
    df = pd.DataFrame(rows)
    df.to_csv(out_csv, index=False)
    return df


# ----------------------------------------------------------------------------
# 8) CCKP (hinh boi canh) - CSV tai tay tu CCKP
# ----------------------------------------------------------------------------
def plot_cckp(csv_path, out_png, title="Viet Nam: du phong nhiet do (World Bank CCKP)", ylabel="Nhiet do TB nam (C)"):
    """CSV dang tidy: year, scenario, median [, p10, p90]. Tai tu CCKP roi chuan hoa ve dang nay."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    df = pd.read_csv(csv_path)
    fig, ax = plt.subplots(figsize=(7, 4))
    for sc, g in df.groupby("scenario"):
        ax.plot(g.year, g["median"], label=sc, lw=2)
        if {"p10", "p90"} <= set(g.columns):
            ax.fill_between(g.year, g.p10, g.p90, alpha=0.18)
    ax.set_title(title)
    ax.set_xlabel("Nam")
    ax.set_ylabel(ylabel)
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out_png, dpi=200)
    plt.close(fig)


# ----------------------------------------------------------------------------
# 9) QC + DATA CARD
# ----------------------------------------------------------------------------
def qc(monthly, season, discharge):
    msgs = []
    r = monthly
    msgs.append(f"Thang: {len(r)} dong, {r.province.nunique()} tinh, nam {r.year.min()}-{r.year.max()}")
    msgs.append(f"Mua thang < 0: {(r.precip_mm < 0).sum()}; Tmax_mean ngoai [20,40]: {((r.tmax_mean < 20) | (r.tmax_mean > 40)).sum()}")
    msgs.append(f"NaN precip: {r.precip_mm.isna().sum()} / et0: {r.et0_mm.isna().sum()}")
    ref = r[(r.year >= BASE[0]) & (r.year <= BASE[1])].spei3.dropna()
    msgs.append(f"SPEI-3 trong ky chuan: mean={ref.mean():.2f} (ky vong ~0), sd={ref.std():.2f} (ky vong ~1)")
    msgs.append(f"Mua-vu: {len(season)} dong; vu = {sorted(season.season.unique())}")
    if discharge is not None and len(discharge):
        for st, g in discharge.groupby("station"):
            lvl = g.baseline_mean_m3s.iloc[0]
            flag = "" if 800 <= lvl <= 12000 else "  <-- NGOAI KHOANG HOP LY, kiem tra o luoi GloFAS co tren dong chinh khong"
            msgs.append(f"{st}: luu luong mua kho TB 1991-2020 = {lvl:,.0f} m3/s{flag}")
            for y in (2016, 2020):
                x = g[g.year == y]
                if len(x):
                    v = x.anom_pct.iloc[0]
                    msgs.append(f"  {st} {y}: anomaly {v:+.0f}%  {'OK (am, dung huong ha/han)' if v < 0 else 'CANH BAO: duong, nguoc ky vong ve su kien 2016/2020'}")
    return msgs


CARDS = {
    "era5_openmeteo": """# Data card: ERA5 qua Open-Meteo Historical API
- Nguon: Open-Meteo Historical Weather API (https://open-meteo.com/en/docs/historical-weather-api); du lieu goc ERA5 (ECMWF/Copernicus C3S). Model dung: `{model}`.
- Bien: precipitation_sum (mm/ngay), temperature_2m_max, temperature_2m_mean (C), et0_fao_evapotranspiration (mm/ngay). Mui gio Asia/Bangkok.
- Do phan giai: ERA5 ~25 km (ERA5-Land ~9 km); khong phai tram do truc tiep.
- Thoi gian: {start} den {end}. Truy cap/ chay: {now}.
- Diem lay mau: centroid tinh + {npts} diem dai dien vung lua (points_rice.csv); phien ban `paddy` = trung binh cac diem. [CAN KIEM TRA toa do diem lua]
- Xu ly: ngay -> thang (tong mua, tong ET0, TB nhiet, so ngay Tmax>=35C tinh tung diem roi lay TB); thang thieu >10% ngay -> NaN; vu theo cua so thang (SEASONS trong script); chuan 1991-2020, kiem do nhay 1981-2010.
- Gioi han: luoi tho lam min cuc tri (mua lon, nong cuc bo); ET0 la tinh toan tu tai phan tich, khong do truc tiep; vung ven bien co the lan o bien.
- Giay phep/ghi nguon: theo dieu khoan Open-Meteo (CC BY 4.0, dung phi thuong mai co gioi han goi/ngay) va Copernicus. [KIEM LAI dieu khoan truoc khi nop]
""",
    "glofas_openmeteo": """# Data card: Luu luong song (GloFAS v4 qua Open-Meteo Flood API)
- Nguon: Open-Meteo Flood API (https://open-meteo.com/en/docs/flood-api), du lieu GloFAS v4 (Copernicus Emergency Management Service / ECMWF).
- Bien: river_discharge (m3/s), ngay. Tram: Kratie ({kratie}) va Tan Chau ({tanchau}); API tu snap vao o luoi ~5 km gan nhat.
- Thoi gian: {start} den {end}; truy cap/chay: {now}.
- LUU Y QUAN TRONG: day la luu luong MO PHONG (reanalysis), khong phai so do tram. Kiem huong tin hieu voi 2016 va 2020 (script in ra); neu o luoi snap lech song chinh, doi toa do trong STATIONS.
- Xu ly: TB T1-T4 moi nam; anomaly % va z so voi 1991-2020.
""",
    "oni_noaa": """# Data card: ONI (Oceanic Nino Index)
- Nguon: NOAA CPC {url}. Chi so TB truot 3 thang cua anomaly SST vung Nino 3.4 (chuan truot 30 nam).
- Phan loai: >= +0.5 El Nino; <= -0.5 La Nina; con lai Neutral. (Dinh nghia chinh thuc NOAA yeu cau >=5 mua lien tiep; o day chi dung nguong de gan nhan theo vu.)
- Gan vao vu: TB ONI cac thang trung tam trong cua so vu.
- Truy cap/chay: {now}.
""",
    "dem_lowland": """# Data card: DEM va ti le dien tich thap trung (tuy chon)
- DEM: Topo DEM (Minderhoud et al. 2019) hoac Copernicus DEM GLO-30. [GHI RO file nao + nguon tai + ngay tai]
- Luu y: Copernicus DEM la mo hinh be mat (gom cay/nha), lech duong o ĐBSCL; Topo DEM da hieu chinh lech nay.
- Ranh gioi tinh: [GHI RO nguon: GADM/geoBoundaries... lop 63 tinh cu hay 34 tinh moi]
- Ti le: pixel <= 0.5 / 1 / 2 m tren pixel hop le trong tinh. Tham chieu do cao: [KIEM TRA datum cua DEM]
""",
    "cckp_context": """# Data card: World Bank CCKP (hinh boi canh)
- Nguon: World Bank Climate Change Knowledge Portal (https://climateknowledgeportal.worldbank.org). CSV tai tay roi chuan hoa ve year/scenario/median[/p10/p90].
- [GHI RO: bien, kich ban SSP, mo hinh/ensemble, vung (VN hay ĐBSCL), ky tham chieu, ngay tai]
- Chi dung lam boi canh mo dau cau chuyen, khong dua vao phan tich dinh luong.
""",
}


def write_cards(out, args, npts):
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    d = Path(out) / "data_cards"
    d.mkdir(parents=True, exist_ok=True)
    fmt = dict(model=args.model, start=args.start, end=args.end, now=now, npts=npts,
               kratie=STATIONS["Kratie"], tanchau=STATIONS["Tan Chau"], url=ONI_URLS[0])
    for k, v in CARDS.items():
        (d / f"{k}.md").write_text(v.format(**fmt), encoding="utf8")


# ----------------------------------------------------------------------------
# MAIN
# ----------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", default="all", help="all | points,climate,season,oni,discharge,elevation,cckp,cards")
    ap.add_argument("--out", default="data")
    ap.add_argument("--start", default="1981-01-01")
    ap.add_argument("--end", default="2025-12-31")
    ap.add_argument("--model", default="era5", help="era5 | era5_land | era5_seamless")
    ap.add_argument("--shard", default="1/1", help="vd 2/3: chi tai phan thu 2 trong 3 phan (chia viec giua cac may/nguoi, dung voi --steps fetch)")
    ap.add_argument("--dem")
    ap.add_argument("--boundaries")
    ap.add_argument("--name-col", default="shapeName")
    ap.add_argument("--cckp-csv")
    args = ap.parse_args(argv)
    steps = set(["points", "climate", "season", "oni", "discharge", "elevation", "cckp", "cards"]
                if args.steps == "all" else args.steps.split(","))
    out = Path(args.out)
    raw, proc = out / "raw", out / "processed"
    proc.mkdir(parents=True, exist_ok=True)

    points = write_points(out)
    log(f"Diem lay mau: {len(points)} (xem {proc/'points_rice.csv'})")
    monthly = season = oni = discharge = None

    if "fetch" in steps:
        cells = sorted({(snap_era5(r.lat), snap_era5(r.lon)) if args.model == "era5" else (r.lat, r.lon)
                        for r in points.itertuples()})
        si, sn = (int(x) for x in args.shard.split("/"))
        mine = [c for k, c in enumerate(cells) if k % sn == si - 1]
        log(f"Tong {len(cells)} o luoi; phan {si}/{sn} gom {len(mine)} o")
        for k, (la, lo) in enumerate(mine, 1):
            log(f"[fetch {k}/{len(mine)}] {la},{lo}")
            try:
                fetch_daily(la, lo, args.start, args.end, args.model, raw)
            except DailyLimit as e:
                log(f"\nHET HAN MUC GOI/NGAY. Cache da luu ({k-1}/{len(mine)} o). Chay lai hom sau.\n{e}")
                return 2
            time.sleep(0.3)
        log("Xong phan fetch. Gop cac thu muc data/raw cua cac phan roi chay: --steps points,climate,season,oni,discharge,cards")
        return 0

    if steps & {"climate", "season"}:
        try:
            monthly = add_spei(build_monthly(points, args.start, args.end, args.model, raw))
        except DailyLimit as e:
            log(f"\nHET HAN MUC GOI/NGAY cua Open-Meteo. Cache da luu, chay lai lenh nay vao ngay mai.\n{e}")
            return 2
        monthly.to_csv(proc / "climate_monthly.csv", index=False)
        log(f"-> climate_monthly.csv ({len(monthly)} dong)")

    if steps & {"oni", "season"}:
        _, txt = fetch_oni_text(raw)
        oni = parse_oni(txt)
        oni.to_csv(proc / "oni.csv", index=False)
        log(f"-> oni.csv ({len(oni)} dong, {oni.year.min()}-{oni.year.max()})")

    if "season" in steps:
        season = build_season(monthly, oni)
        season.to_csv(proc / "climate_season_anom.csv", index=False)
        log(f"-> climate_season_anom.csv ({len(season)} dong)")

    if "discharge" in steps:
        ds = "1984-01-01" if args.start < "1984-01-01" else args.start
        try:
            discharge = build_discharge(ds, args.end, raw)
        except DailyLimit as e:
            log(f"Het han muc goi/ngay (GloFAS): {e}")
            return 2
        discharge.to_csv(proc / "discharge_dry.csv", index=False)
        log(f"-> discharge_dry.csv ({len(discharge)} dong)")

    if "elevation" in steps:
        if args.dem and args.boundaries:
            build_elevation(args.dem, args.boundaries, args.name_col, proc / "elevation_by_province.csv")
            log("-> elevation_by_province.csv")
        else:
            log("Bo qua elevation: can --dem va --boundaries (xem README)")

    if "cckp" in steps:
        if args.cckp_csv:
            plot_cckp(args.cckp_csv, proc / "cckp_context.png")
            log("-> cckp_context.png")
        else:
            log("Bo qua cckp: can --cckp-csv (CSV tai tay tu CCKP, xem README)")

    if "cards" in steps:
        write_cards(out, args, int(points[points.version == "paddy"].groupby("province").size().max()))
        log("-> data_cards/")

    if monthly is not None and season is not None:
        log("\n=== QC ===")
        for m in qc(monthly, season, discharge):
            log(" ", m)
    return 0


if __name__ == "__main__":
    sys.exit(main())
