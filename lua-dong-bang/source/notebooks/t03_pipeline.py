"""
P12 Salt and Rice · T03 · GSO rice table (province x season x year) + FAOSTAT + 2025 crosswalk + socio context.

Run from the project root (the folder that contains data/):
    python t03_pipeline.py
Reads only data/raw/, writes only data/clean/ and cleaning_log_T03.csv. Every change to the data is a
function below and is written to the cleaning log (step, rule, rows affected, reason).
T06 imports these functions into 01_data.ipynb.
"""
from __future__ import annotations

import csv
import io
import json
import re
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd

def _find_root() -> Path:
    """Project root = first folder (from this file upward, then cwd) that contains data/raw."""
    here = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
    for p in (here, *here.parents, Path.cwd()):
        if (p / "data" / "raw").is_dir():
            return p
    raise FileNotFoundError("data/raw not found; run from the Final Project folder")


ROOT = _find_root()
RAW, CLEAN = ROOT / "data" / "raw", ROOT / "data" / "clean"
LOG: list[dict] = []

SEASONS = {  # season_code: (area table, yield table, production table, Vietnamese label)
    "CA_NAM": ("V06.13", "V06.14", "V06.15", "Cả năm"),
    "DONG_XUAN": ("V06.16", "V06.17", "V06.18", "Đông xuân"),
    "HE_THU_THU_DONG": ("V06.19", "V06.20", "V06.21", "Hè thu và Thu đông (gộp)"),
    "MUA": ("V06.22", "V06.23", "V06.24", "Mùa"),
}
DELTA_OLD = ["Long An", "Tiền Giang", "Bến Tre", "Trà Vinh", "Vĩnh Long", "Đồng Tháp", "An Giang",
             "Kiên Giang", "Cần Thơ", "Hậu Giang", "Sóc Trăng", "Bạc Liêu", "Cà Mau"]
# Nghị quyết 202/2025/QH15 (12/6/2025); vùng theo Nghị quyết 306/NQ-CP (05/10/2025)
CROSSWALK = {
    "Long An": ("Tây Ninh", "Đông Nam Bộ", "partial: tỉnh Tây Ninh cũ không thuộc ĐBSCL, không có trong dữ liệu T03"),
    "Tiền Giang": ("Đồng Tháp", "Đồng bằng sông Cửu Long", ""),
    "Đồng Tháp": ("Đồng Tháp", "Đồng bằng sông Cửu Long", ""),
    "Bến Tre": ("Vĩnh Long", "Đồng bằng sông Cửu Long", ""),
    "Trà Vinh": ("Vĩnh Long", "Đồng bằng sông Cửu Long", ""),
    "Vĩnh Long": ("Vĩnh Long", "Đồng bằng sông Cửu Long", ""),
    "An Giang": ("An Giang", "Đồng bằng sông Cửu Long", ""),
    "Kiên Giang": ("An Giang", "Đồng bằng sông Cửu Long", ""),
    "Cần Thơ": ("Cần Thơ", "Đồng bằng sông Cửu Long", ""),
    "Hậu Giang": ("Cần Thơ", "Đồng bằng sông Cửu Long", ""),
    "Sóc Trăng": ("Cần Thơ", "Đồng bằng sông Cửu Long", ""),
    "Bạc Liêu": ("Cà Mau", "Đồng bằng sông Cửu Long", ""),
    "Cà Mau": ("Cà Mau", "Đồng bằng sông Cửu Long", ""),
}
COASTAL = {"Long An", "Tiền Giang", "Bến Tre", "Trà Vinh", "Sóc Trăng", "Bạc Liêu", "Cà Mau", "Kiên Giang"}


def log(step: str, rule: str, rows: int, reason: str, table: str = "", who: str = "Đ.Minh (T03)") -> None:
    LOG.append(dict(step=len(LOG) + 1, task="T03", table=table, action=step, rule=rule,
                    rows_affected=int(rows), reason=reason, by=who))


def norm_label(s: str) -> str:
    """NFC, Icelandic Eth U+00D0 -> Vietnamese Đ U+0110, collapse spaces."""
    s = unicodedata.normalize("NFC", str(s)).replace("Ð", "Đ")
    return re.sub(r"\s+", " ", s).strip()


# ---------------------------------------------------------------- load
def load_jsonstat(path: Path) -> pd.DataFrame:
    """PX-Web JSON-stat 1.x -> long DataFrame with one column per dimension + 'value'."""
    txt = path.read_text(encoding="utf-8").rstrip("\x00")
    ds = json.loads(txt)["dataset"]
    dims = ds["dimension"]["id"]
    cats = []
    for d in dims:
        c = ds["dimension"][d]["category"]
        order = sorted(c["index"], key=lambda k: c["index"][k])
        cats.append([c["label"][k] for k in order])
    idx = pd.MultiIndex.from_product(cats, names=dims)
    vals = [np.nan if v is None else float(v) for v in ds["value"]]
    if len(vals) != len(idx):
        raise ValueError(f"{path.name}: {len(vals)} values for {len(idx)} cells")
    df = idx.to_frame(index=False)
    df["value"] = vals
    df.attrs.update(label=ds.get("label"), updated=ds.get("updated"))
    return df


def parse_year(label: str) -> tuple[int, bool]:
    m = re.search(r"(\d{4})", label)
    return int(m.group(1)), "sơ bộ" in label.lower()


# ---------------------------------------------------------------- GSO rice
def build_gso_rice() -> pd.DataFrame:
    frames = []
    for code, (t_area, t_yield, t_prod, vi) in SEASONS.items():
        parts = {}
        for var, tid in (("area_kha", t_area), ("yield_qha", t_yield), ("production_kt", t_prod)):
            df = load_jsonstat(RAW / "gso" / f"{tid}.json")
            df = df.rename(columns={"Tỉnh, thành phố": "unit_raw", "Năm": "year_label", "value": var})
            parts[var] = df
        m = parts["area_kha"].merge(parts["yield_qha"], on=["unit_raw", "year_label"], how="outer") \
                             .merge(parts["production_kt"], on=["unit_raw", "year_label"], how="outer")
        m["season_code"], m["season_vi"] = code, vi
        m["source_tables"] = f"{t_area}/{t_yield}/{t_prod}"
        frames.append(m)
    df = pd.concat(frames, ignore_index=True)

    df["unit_name"] = df["unit_raw"].map(norm_label)
    changed = int((df["unit_name"] != df["unit_raw"]).sum())
    log("normalise labels", "Unicode NFC, U+00D0 'Ð' -> U+0110 'Đ', collapse double spaces", changed,
        "same province written differently across GSO tables would break joins")

    keep = {"CẢ NƯỚC", "Đồng bằng sông Cửu Long", *DELTA_OLD}
    n0 = len(df)
    df = df[df["unit_name"].isin(keep)].copy()
    log("filter units", "keep CẢ NƯỚC, ĐBSCL total and the 13 old ĐBSCL provinces", n0 - len(df),
        "V06.19–V06.21 were downloaded with all 37 listed units; other regions are out of scope",
        "V06.19-21")

    yrs = df["year_label"].map(parse_year)
    df["year"] = [y for y, _ in yrs]
    df["is_preliminary"] = [p for _, p in yrs]
    log("parse year", "'Sơ bộ 2025' -> year=2025, is_preliminary=True", int(df["is_preliminary"].sum()),
        "keep the preliminary flag so charts can mark 2025 as provisional")

    df["unit_type"] = np.select([df["unit_name"].eq("CẢ NƯỚC"), df["unit_name"].eq("Đồng bằng sông Cửu Long")],
                                ["country", "region"], "province")

    # units: Nghìn ha, Tạ/ha, Nghìn tấn (footnoteView "Đơn vị tính" of each table)
    df["area_ha"] = df["area_kha"] * 1000
    df["production_t"] = df["production_kt"] * 1000
    df["yield_t_ha"] = df["yield_qha"] / 10
    log("convert units", "area: nghìn ha x1000 -> ha; production: nghìn tấn x1000 -> t; yield: tạ/ha ÷10 -> t/ha",
        len(df), "brief trap: tạ/ha vs t/ha; one unit system for every chart")

    # yield implied by production / area, compared with the reported yield
    df["yield_t_ha_calc"] = np.where(df["area_ha"] > 0, df["production_t"] / df["area_ha"], np.nan)
    # GSO publishes area and production to 0.1 (nghìn); allow ±0.05 rounding on both before flagging
    lo = (df["production_kt"] - 0.05) / (df["area_kha"] + 0.05) * 10
    hi = (df["production_kt"] + 0.05) / (df["area_kha"] - 0.05) * 10
    tol = 0.05  # reported yield itself rounded to 0.1 tạ/ha
    df["flag_yield_mismatch"] = (df["yield_qha"] < lo - tol) | (df["yield_qha"] > hi + tol)
    log("validate yield", "flag rows where reported yield lies outside the range implied by production/area "
        "after ±0.05 rounding of area, production and yield", int(df["flag_yield_mismatch"].sum()),
        "reported yield must equal production/area up to rounding; small areas give large relative rounding error")

    # boundary 1995–2003: Cần Thơ includes Hậu Giang (table footnote)
    b = (df["unit_name"].eq("Cần Thơ") & (df["year"] <= 2003))
    df["boundary_note"] = np.where(b, "1995–2003: Cần Thơ gồm cả Hậu Giang (chú thích GSO)", "")
    log("flag boundary", "Cần Thơ 1995–2003 includes Hậu Giang; Hậu Giang is empty for those years", int(b.sum()),
        "province split on 01/01/2004; use 2004+ for province series or the merged Cần Thơ+Hậu Giang unit")

    # crop not grown vs missing: GSO leaves the cell empty for both
    no_crop = df["area_kha"].isna() & ~(df["unit_name"].eq("Hậu Giang") & (df["year"] <= 2003))
    df["value_status"] = ""
    df.loc[df["area_kha"].isna(), "value_status"] = "empty in GSO"
    df.loc[(df["area_kha"] == 0), "value_status"] = "zero in GSO"
    log("mark empty cells", "empty GSO cells kept as NaN (not 0); value_status='empty in GSO'", int(no_crop.sum()),
        "an empty cell can mean 'crop not grown' or 'not reported'; filling 0 would invent data")

    # crosswalk to 2025 provinces
    cw = {k: v for k, v in CROSSWALK.items()}
    df["province_new_2025"] = df["unit_name"].map(lambda u: cw.get(u, (u,))[0])
    df["region_new_2025"] = df["unit_name"].map(lambda u: cw[u][1] if u in cw else "")
    df["coastal"] = df["unit_name"].isin(COASTAL)

    dup = df.duplicated(["unit_name", "season_code", "year"]).sum()
    assert dup == 0, f"{dup} duplicate keys"
    log("check keys", "unique key (unit_name, season_code, year)", 0, "one row per province × season × year")

    cols = ["unit_name", "unit_type", "province_new_2025", "region_new_2025", "coastal", "season_code", "season_vi",
            "year", "year_label", "is_preliminary", "area_ha", "production_t", "yield_t_ha", "yield_t_ha_calc",
            "area_kha", "production_kt", "yield_qha", "flag_yield_mismatch", "boundary_note", "value_status",
            "source_tables"]
    return df[cols].sort_values(["unit_type", "unit_name", "season_code", "year"]).reset_index(drop=True)


def season_sum_check(df: pd.DataFrame) -> pd.DataFrame:
    """Đông xuân + Hè thu&Thu đông + Mùa vs Cả năm, for area and production."""
    sub = df[df.season_code != "CA_NAM"].groupby(["unit_name", "year"])[["area_ha", "production_t"]].sum(min_count=1)
    tot = df[df.season_code == "CA_NAM"].set_index(["unit_name", "year"])[["area_ha", "production_t"]]
    out = tot.join(sub, rsuffix="_seasons")
    for v in ("area_ha", "production_t"):
        out[f"{v}_diff_pct"] = 100 * (out[f"{v}_seasons"] - out[v]) / out[v]
    out = out.reset_index()
    bad = (out[["area_ha_diff_pct", "production_t_diff_pct"]].abs() > 1).any(axis=1)
    out["flag"] = bad
    log("validate seasons", "sum of the three season tables vs 'Cả năm', flag |diff| > 1%", int(bad.sum()),
        "brief trap: seasons reported differently across years")
    return out


def region_sum_check(df: pd.DataFrame) -> pd.DataFrame:
    prov = df[df.unit_type == "province"].groupby(["season_code", "year"])[["area_ha", "production_t"]].sum(min_count=1)
    reg = df[df.unit_name == "Đồng bằng sông Cửu Long"].set_index(["season_code", "year"])[["area_ha", "production_t"]]
    out = reg.join(prov, rsuffix="_13prov").reset_index()
    for v in ("area_ha", "production_t"):
        out[f"{v}_diff_pct"] = 100 * (out[f"{v}_13prov"] - out[v]) / out[v]
    bad = (out[["area_ha_diff_pct", "production_t_diff_pct"]].abs() > 0.5).any(axis=1)
    out["flag"] = bad
    log("validate region", "sum of 13 provinces vs GSO 'Đồng bằng sông Cửu Long' row, flag |diff| > 0.5%",
        int(bad.sum()), "the region row must be the sum of its provinces")
    return out


def aggregate_new_2025(df: pd.DataFrame) -> pd.DataFrame:
    p = df[df.unit_type == "province"].copy()
    g = p.groupby(["province_new_2025", "region_new_2025", "season_code", "season_vi", "year", "is_preliminary"],
                  as_index=False).agg(area_ha=("area_ha", lambda s: s.sum(min_count=1)),
                                      production_t=("production_t", lambda s: s.sum(min_count=1)),
                                      n_old_provinces=("unit_name", "nunique"),
                                      old_provinces=("unit_name", lambda s: ", ".join(sorted(s))))
    g["yield_t_ha"] = g["production_t"] / g["area_ha"]
    g["coverage_note"] = np.where(g["province_new_2025"].eq("Tây Ninh"),
                                  "partial: chỉ có phần Long An cũ", "complete")
    log("aggregate 2025 provinces", "sum area and production of old provinces; yield = Σproduction / Σarea "
        "(area-weighted), never the mean of yields", len(g),
        "client view by the 34-province map; analysis stays on 13 old provinces to keep the time series")
    return g


# ---------------------------------------------------------------- FAOSTAT
def build_faostat() -> pd.DataFrame:
    raw = (RAW / "faostat" / "faostat_QCL_Asia_rice_subset.csv").read_text(encoding="utf-8")
    rows = list(csv.reader(io.StringIO(raw)))
    head, body = rows[0], rows[1:]
    rec = []
    for r in body:
        d = dict(zip(head, r))
        for y in range(1961, 2025):
            v = d.get(f"Y{y}", "")
            if v == "":
                continue
            rec.append(dict(country=d["Area"], area_code=int(d["Area Code"]), item=d["Item"],
                            element=d["Element"], unit=d["Unit"], year=y, value=float(v),
                            flag=d.get(f"Y{y}F", ""), note=d.get(f"Y{y}N", "")))
    f = pd.DataFrame(rec)
    log("reshape FAOSTAT", "wide Y1961…Y2024 (+F flag, +N note) -> long; empty cells dropped", len(f),
        "tidy format; flags kept so estimated (E) and imputed (I) values can be shown differently", "FAOSTAT")
    return f


def gso_vs_fao(gso: pd.DataFrame, fao: pd.DataFrame) -> pd.DataFrame:
    vn = fao[fao.country == "Viet Nam"].pivot_table(index="year", columns="element", values="value", aggfunc="first")
    vnf = fao[fao.country == "Viet Nam"].pivot_table(index="year", columns="element", values="flag", aggfunc="first")
    g = gso[(gso.unit_name == "CẢ NƯỚC") & (gso.season_code == "CA_NAM")].set_index("year")
    out = pd.DataFrame({
        "gso_area_ha": g["area_ha"], "fao_area_harvested_ha": vn.get("Area harvested"),
        "gso_production_t": g["production_t"], "fao_production_t": vn.get("Production"),
        "gso_yield_t_ha": g["yield_t_ha"], "fao_yield_t_ha": vn.get("Yield") / 1000,
        "fao_flag_production": vnf.get("Production"),
    }).dropna(subset=["gso_area_ha", "fao_area_harvested_ha"])
    for a, b, n in (("gso_area_ha", "fao_area_harvested_ha", "area"), ("gso_production_t", "fao_production_t", "production"),
                    ("gso_yield_t_ha", "fao_yield_t_ha", "yield")):
        out[f"diff_{n}_pct"] = 100 * (out[b] - out[a]) / out[a]
    out = out.reset_index().rename(columns={"index": "year"})
    log("cross-check GSO vs FAOSTAT", "Việt Nam total, cả năm: GSO planted area vs FAO area harvested; "
        "production; yield (FAO kg/ha ÷1000)", len(out), "independent check of the national series", "FAOSTAT")
    return out


# ---------------------------------------------------------------- socio context
def build_socio() -> pd.DataFrame:
    d = RAW / "gso_socio"
    inc = load_jsonstat(d / "V14.28.json").rename(columns={"Địa phương": "unit_raw", "Năm": "year_label"})
    inc = inc.pivot_table(index=["unit_raw", "year_label"], columns="Nguồn thu", values="value").reset_index()
    inc = inc.rename(columns={"Tổng số": "income_pc_month_kvnd",
                              "Thu từ nông, lâm nghiệp, thủy sản": "income_agri_pc_month_kvnd"})
    inc = inc[["unit_raw", "year_label", "income_pc_month_kvnd", "income_agri_pc_month_kvnd"]]

    pov = load_jsonstat(d / "V14.47.json").rename(columns={"Địa phương": "unit_raw", "Năm": "year_label",
                                                            "value": "poor_household_rate_pct"})
    pop = load_jsonstat(d / "V02.03-07.json").rename(columns={"Tỉnh, thành phố": "unit_raw", "Năm": "year_label"})
    pop = pop.pivot_table(index=["unit_raw", "year_label"], columns="Dân số trung bình", values="value").reset_index()
    pop = pop.rename(columns={"Tổng số": "population_k", "Nông thôn": "rural_population_k"})
    pop = pop[["unit_raw", "year_label", "population_k", "rural_population_k"]]
    area = load_jsonstat(d / "V02.01.json").rename(columns={"Địa phương": "unit_raw", "Năm": "year_label"})
    area = area.pivot_table(index=["unit_raw", "year_label"], columns="Chỉ tiêu", values="value").reset_index()
    area = area.rename(columns={"Diện tích(Km2)(*)": "land_area_km2", "Mật độ dân số (Người/km2)": "density_per_km2"})
    area = area[["unit_raw", "year_label", "land_area_km2", "density_per_km2"]]

    parts = []
    for name, t in (("income", inc), ("poverty", pov), ("population", pop), ("area", area)):
        t = t.copy()
        t["unit_name"] = t["unit_raw"].map(norm_label)
        n_fix = int((t["unit_name"] != t["unit_raw"]).sum())
        if n_fix:
            log("normalise labels", "U+00D0 'Ð' -> U+0110 'Đ', collapse double spaces (e.g. 'Kiên  Giang')", n_fix,
                f"{name} table spells province names differently from the rice tables", name)
        t["year"] = t["year_label"].map(lambda s: parse_year(s)[0])
        t[f"prelim_{name}"] = t["year_label"].map(lambda s: parse_year(s)[1])
        parts.append(t.drop(columns=["unit_raw", "year_label"]))
    s = parts[0]
    for t in parts[1:]:
        s = s.merge(t, on=["unit_name", "year"], how="outer")
    pcols = [c for c in s.columns if c.startswith("prelim_")]
    s["is_preliminary"] = s[pcols].fillna(False).astype(bool).any(axis=1)
    s = s.drop(columns=pcols)
    log("merge socio tables", "join on (unit_name, year); the year label 'Sơ bộ 2025' (population) and '2025' "
        "(income, poverty) are the same year; is_preliminary = any source preliminary", len(s),
        "joining on the raw year label duplicated 2025", "V14.28/V14.47/V02.03-07/V02.01")
    s = s[s["unit_name"].isin({"CẢ NƯỚC", "Đồng bằng sông Cửu Long", *DELTA_OLD})]
    s["agri_income_share"] = s["income_agri_pc_month_kvnd"] / s["income_pc_month_kvnd"]
    s["rural_share"] = s["rural_population_k"] / s["population_k"]
    s["poverty_standard"] = np.select([s["year"] <= 2010, s["year"] <= 2015, s["year"] <= 2020],
                                      ["chuẩn nghèo 2006–2010 (thu nhập)", "chuẩn nghèo 2011–2015 (thu nhập)",
                                       "chuẩn nghèo đa chiều 2016–2020"], "chuẩn nghèo đa chiều 2021–2025")
    log("build socio context", "income by source (V14.28), poor-household rate (V14.47), population and rural "
        "population (V02.03-07), land area and density (V02.01); shares computed in code", len(s),
        "adaptive-capacity layer for the risk index (T18)", "V14.28/V14.47/V02.03-07/V02.01")
    log("flag series break", "poverty rate measured under different national poverty lines; label each year with "
        "its standard", int(s["poor_household_rate_pct"].notna().sum()),
        "rates before and after 2016 are not comparable; compare provinces within one year only", "V14.47")
    return s.sort_values(["unit_name", "year"]).reset_index(drop=True)


# ---------------------------------------------------------------- run
def main(log_path: Path | None = None) -> dict:
    """Rebuild the T03 clean tables from data/raw. Returns {file name: DataFrame}; LOG holds the T03 log rows."""
    LOG.clear()  # re-running the cell must not duplicate log rows
    CLEAN.mkdir(parents=True, exist_ok=True)
    gso = build_gso_rice()
    seasons = season_sum_check(gso)
    regions = region_sum_check(gso)
    new25 = aggregate_new_2025(gso)
    fao = build_faostat()
    cmp = gso_vs_fao(gso, fao)
    socio = build_socio()

    cw = pd.DataFrame([dict(province_old=k, province_new_2025=v[0], region_new_2025=v[1], note=v[2],
                            coastal=k in COASTAL) for k, v in CROSSWALK.items()])
    cw["legal_basis"] = "Nghị quyết 202/2025/QH15 (12/6/2025); vùng: Nghị quyết 306/NQ-CP (05/10/2025)"

    out = {"gso_rice_long.csv": gso, "gso_season_sum_check.csv": seasons, "gso_region_sum_check.csv": regions,
           "gso_rice_new2025.csv": new25, "crosswalk_2025.csv": cw, "faostat_rice_long.csv": fao,
           "gso_vs_faostat_check.csv": cmp, "socio_context.csv": socio}
    for name, d in out.items():
        d.to_csv(CLEAN / name, index=False, encoding="utf-8")
    log_path = Path(log_path) if log_path else ROOT / "data" / "cleaning_log_T03.csv"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(LOG).to_csv(log_path, index=False, encoding="utf-8")
    for name, d in out.items():
        print(f"{name:28s} {d.shape}")
    return out


if __name__ == "__main__":
    main()
