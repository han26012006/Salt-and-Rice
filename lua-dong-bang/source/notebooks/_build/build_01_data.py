"""Builds notebooks/01_data.ipynb (T06). Run: python build_01_data.py <Final Project folder>"""
import sys
from pathlib import Path

import nbformat as nbf

CELLS = []


def md(s):
    CELLS.append(nbf.v4.new_markdown_cell(s.strip("\n")))


def code(s):
    CELLS.append(nbf.v4.new_code_cell(s.strip("\n")))


md(r"""
# P12 Salt and Rice · 01_data

| Item | Content |
|---|---|
| Module / Task | M2 · T06 (master table, abstraction, dictionary, QA); rebuilds T03 tables and ingests T04, T05 |
| Lead (owner) | Đ.Minh |
| Reviewer | Tín |
| Created / updated | 17/11/2026 |
| Purpose | Turn every public and manually extracted source into tidy tables in `data/clean/`, with each change logged |

**Run order.** Runtime > Restart and run all. The notebook only reads `data/raw/` and `evidence/price_audit/`, and it is the only writer of `data/clean/`, `data/qa/`, `data/cleaning_log.csv`, `data/data_dictionary.md` and `data/data_cards.md`.

**Inputs.** `data/raw/gso*`, `data/raw/faostat` (T03); `data/raw/climate` (T04, outputs of `fetch_climate.py`); `data/raw/events/events.xlsx` (T05); `evidence/price_audit/` and `evidence/field_interviews/` (T08: form exports, manual entries typed from evidence, photo check).

**Grain of the master table.** One row = one old province × one GSO crop season × one year (13 × 3 × 31 = 1,209 rows). Annual totals (Cả năm), the ĐBSCL row and the national row stay in `gso_rice_long.csv`, so sums over `master_long` never double count.
""")

code(r"""
# Setup: find the Final Project folder (Colab: mount Drive; elsewhere: P12_BASE or the current folder and its parents)
import os, sys, glob
from pathlib import Path

try:
    from google.colab import drive  # type: ignore
    drive.mount('/content/drive')
    hits = (glob.glob('/content/drive/MyDrive/Final Project/P12_salt_and_rice.pdf')
            + glob.glob('/content/drive/MyDrive/*/Final Project/P12_salt_and_rice.pdf')
            + glob.glob('/content/drive/Shareddrives/*/*/Final Project/P12_salt_and_rice.pdf'))
except ImportError:
    starts = [Path(os.environ.get('P12_BASE', Path.cwd())), *Path.cwd().parents]
    hits = [str(p / 'P12_salt_and_rice.pdf') for p in starts if (p / 'P12_salt_and_rice.pdf').exists()]
if not hits:
    raise FileNotFoundError('Final Project folder not found. Add a shortcut to the shared folder in My Drive (README) or set P12_BASE.')

BASE = Path(hits[0]).parent
DATA, RAW, CLEAN = BASE / 'data', BASE / 'data' / 'raw', BASE / 'data' / 'clean'
PARTS, QA, EVID, NB = DATA / 'task_parts', DATA / 'qa', BASE / 'evidence', BASE / 'notebooks'
for p in (CLEAN, QA):
    p.mkdir(parents=True, exist_ok=True)
print('BASE =', BASE)
""")

code(r"""
import hashlib, re, unicodedata
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

sys.path.insert(0, str(NB))
import t03_pipeline as t03      # T03: GSO, FAOSTAT, socio-economic context, crosswalk
import fetch_climate as fc      # T04: reused for the combined Hè thu + Thu đông climate window
try:
    import house_style as hs    # T10
    hs.use_house_style()
except Exception as e:
    hs = None
    print('house_style not applied:', e)

# Parameters (every choice here is logged and listed in limitations_register.md)
CLIMATE_VERSION = 'centroid'     # brief: province centroids. Switch to 'paddy' once T04 rice-area points are verified
SMALL_AREA_HA = 5_000            # below this planted area a provincial yield ratio is noisy (Bến Tre ĐX, Mùa upstream)
TREND_YEARS = (1995, 2024)       # official years used for the descriptive yield trend; 2025 is preliminary
HT_TD_WINDOW = ((0, 4), (0, 11)) # Apr–Nov: GSO publishes Hè thu and Thu đông as one crop (T03 data card, issue 1)
YEARS = range(1995, 2026)
SEASONS3 = ['DONG_XUAN', 'HE_THU_THU_DONG', 'MUA']
SEASON_SHORT = {'DONG_XUAN': 'ĐX', 'HE_THU_THU_DONG': 'HT+TĐ', 'MUA': 'Mùa'}
pd.set_option('display.max_columns', 60)
np.random.seed(42)
""")

md(r"""
## 1 · Cleaning log

Same columns as the T03 log. Every function below that changes, drops or derives rows calls `log()`; the T03 rows are added in front when the file is written (section 9).
""")

code(r"""
LOG = []

def log(table, action, rule, rows, reason, task='T06', by='Đ.Minh (T06)'):
    LOG.append(dict(task=task, table=table, action=action, rule=rule,
                    rows_affected=int(rows), reason=reason, by=by))
""")

md(r"""
## 2 · Public statistics (T03): rebuild from `data/raw`

`t03_pipeline.main()` rebuilds the eight T03 tables (GSO rice, checks, 2025 view, crosswalk, FAOSTAT, GSO vs FAOSTAT, socio-economic context). Details and known issues: data card section 1–5.
""")

code(r"""
assert t03.ROOT.resolve() == BASE.resolve(), (t03.ROOT, BASE)
t03_out = t03.main(log_path=PARTS / 'cleaning_log_T03.csv')
gso, cw, socio = t03_out['gso_rice_long.csv'], t03_out['crosswalk_2025.csv'], t03_out['socio_context.csv']
PROVINCES = list(cw.province_old)
assert len(PROVINCES) == 13
""")

md(r"""
## 3 · Province names: one spelling for every source

T04 writes names without diacritics in some files (`Bac Lieu`), GSO uses U+00D0 in some tables, T05 uses the full Vietnamese spelling. Every join key goes through `canon_province`; an unknown name raises an error instead of silently dropping rows.
""")

code(r"""
def strip_accents(s):
    s = unicodedata.normalize('NFD', str(s)).replace('đ', 'd').replace('Đ', 'D')
    return ''.join(ch for ch in s if unicodedata.category(ch) != 'Mn')

_ASCII = {strip_accents(p).lower(): p for p in PROVINCES}

def canon_province(name):
    n = t03.norm_label(name)
    if n in PROVINCES:
        return n
    return _ASCII.get(strip_accents(n).lower())

def clean_province_col(df, col, table):
    new = df[col].map(canon_province)
    bad = sorted(df.loc[new.isna(), col].astype(str).unique())
    if bad:
        raise ValueError(f'{table}: unknown province names {bad}')
    changed = int((new != df[col]).sum())
    log(table, 'normalise province names', f'{col} -> canonical Vietnamese spelling of the 13 old provinces', changed,
        'one spelling per province so that GSO, T04 and T05 tables join without losses')
    out = df.copy()
    out[col] = new
    return out
""")

md(r"""
## 4 · Climate and hydrology (T04)

`fetch_climate.py` (Tín) produced monthly ERA5 values per province (two versions: centroid and the mean of rice-area points), seasonal windows with anomalies against 1991–2020 (sensitivity 1981–2010), SPEI-3, ONI and GloFAS dry-season discharge.

Two additions here, both with T04's own code:

1. **Reproduction check.** The seasonal table is recomputed from the monthly table with `fc.build_season`; it must match the delivered file.
2. **Combined Hè thu + Thu đông window (Apr–Nov).** GSO yield for HT and TĐ is one series, so it needs one climate window. The separate HT and TĐ windows stay in `climate_season.csv` for anyone who wants them.
""")

code(r"""
CLIM_SEASON = {'DX': 'DONG_XUAN', 'HT': 'HE_THU', 'TD': 'THU_DONG', 'HT_TD': 'HE_THU_THU_DONG', 'MUA': 'MUA'}
CLIM_WINDOW = {'DONG_XUAN': 'Nov(Y-1)–Mar(Y)', 'HE_THU': 'Apr–Aug', 'THU_DONG': 'Aug–Nov',
               'HE_THU_THU_DONG': 'Apr–Nov', 'MUA': 'Jun–Dec (assumed, to confirm)'}

def load_climate():
    d = RAW / 'climate'
    return {k: pd.read_csv(d / f'{k}.csv') for k in
            ('climate_monthly', 'climate_season_anom', 'oni', 'discharge_dry', 'elevation_by_province', 'points_rice')}

def validate_t04_seasons(monthly_raw, season_raw, oni):
    redo = fc.build_season(monthly_raw, oni)
    key = ['province', 'version', 'season', 'year']
    a = season_raw.sort_values(key).reset_index(drop=True)
    b = redo.sort_values(key).reset_index(drop=True)
    assert a[key].equals(b[key]), 'T04 season keys differ from a recomputation'
    num = [c for c in a.columns if c not in key and pd.api.types.is_numeric_dtype(a[c])]
    diff = float(np.nanmax(np.abs(a[num].to_numpy(float) - b[num].to_numpy(float))))
    assert diff < 1e-6, f'T04 seasonal table does not match its monthly table (max diff {diff})'
    return diff

def clean_climate(c):
    monthly = clean_province_col(c['climate_monthly'], 'province', 'climate_monthly')
    diff = validate_t04_seasons(c['climate_monthly'], c['climate_season_anom'], c['oni'])
    log('climate_season_anom', 'validate', 'recompute T04 seasons from climate_monthly with fetch_climate.build_season',
        0, f'delivered seasonal table matches its monthly source (max abs diff {diff:.1e})')

    combined = fc.build_season(c['climate_monthly'], c['oni'], seasons={'HT_TD': HT_TD_WINDOW})
    log('climate_season', 'derive', 'HT_TD window Apr–Nov with fetch_climate.build_season (same aggregation and baselines as T04)',
        len(combined), 'GSO yield for Hè thu and Thu đông is one series; it needs one climate window')

    cs = pd.concat([c['climate_season_anom'], combined], ignore_index=True)
    cs = clean_province_col(cs, 'province', 'climate_season')
    cs = cs.rename(columns={'province': 'province_old', 'version': 'clim_version', 'n_months': 'clim_n_months'})
    cs.insert(2, 'season_code', cs.pop('season').map(CLIM_SEASON))
    cs.insert(3, 'clim_window', cs.season_code.map(CLIM_WINDOW))
    log('climate_season', 'flag', 'MUA window Jun–Dec kept as delivered by T04', int((cs.season_code == 'MUA').sum()),
        'the Mùa crop calendar is an assumption of T04, not yet confirmed by the stakeholder interview (T02) or field data (T08)')
    cs = cs.sort_values(['province_old', 'clim_version', 'season_code', 'year']).reset_index(drop=True)
    monthly = monthly.rename(columns={'province': 'province_old', 'version': 'clim_version'})
    return monthly, cs

def clean_hydro(cs, q):
    oni = (cs[cs.clim_version == CLIMATE_VERSION]
           .groupby(['season_code', 'year'])[['oni_mean']].agg(['min', 'max']))
    assert np.allclose(oni[('oni_mean', 'min')], oni[('oni_mean', 'max')], equal_nan=True), 'ONI differs between provinces'
    enso = (cs[cs.clim_version == CLIMATE_VERSION].drop_duplicates(['season_code', 'year'])
            [['year', 'season_code', 'oni_mean', 'enso_phase']])
    station = {'Kratie': 'kratie', 'Tan Chau': 'tanchau'}
    qq = q.assign(station=q.station.map(station))
    assert qq.station.notna().all()
    wide = qq.pivot(index='year', columns='station', values=['dry_mean_m3s', 'anom_pct', 'anom_z'])
    wide.columns = [f'q_{st}_dry_{v.replace("dry_", "").replace("_m3s", "")}' + ('_m3s' if v == 'dry_mean_m3s' else '')
                    for v, st in wide.columns]
    wide = wide.reset_index()
    log('discharge_dry', 'drop column', 'dry_min_m3s not carried into clean tables', len(q),
        'GloFAS daily minima (e.g. 20–34 m3/s at Kratie in 2020/2024) are physically implausible for the Mekong mainstream; '
        'seasonal means and their anomalies are kept')
    out = enso.merge(wide, on='year', how='left').sort_values(['year', 'season_code']).reset_index(drop=True)
    log('enso_discharge', 'merge', 'ONI per season window + Jan–Apr discharge of the same calendar year', len(out),
        'one year × season table for joins; discharge exists from 1997 only (GloFAS series start)')
    return out

clim_raw = load_climate()
climate_monthly, climate_season = clean_climate(clim_raw)
enso_discharge = clean_hydro(climate_season, clim_raw['discharge_dry'])
climate_season.groupby(['clim_version', 'season_code']).size().unstack()
""")

md(r"""
## 5 · Drought and salinity events (T05)

`events.xlsx` (Hân) has four sheets. The `Events`, `Observations` and `Sources` sheets are exported unchanged to CSV (header row detected by its first column name). The province × year panel below keeps the dossier's distinction between *documented*, *scoped negative statement* and *no record*: no record is **not** evidence that nothing happened.

Event years are dry-season ending years (2015–16 → 2016), which match the GSO harvest year of the Đông xuân crop.
""")

code(r"""
NEG = {'no_severe_event_reported', 'no_widespread_event_reported', 'no_direct_salinity_impact_reported'}

def _numeric_where_possible(df):
    out = df.copy()
    for c in out.columns:
        conv = pd.to_numeric(out[c], errors='coerce')
        if conv.notna().sum() == out[c].notna().sum() and out[c].notna().any():
            out[c] = conv
    return out

def load_events(path=RAW / 'events' / 'events.xlsx'):
    def sheet(name, key):
        raw = pd.read_excel(path, sheet_name=name, header=None)
        hdr = raw.index[raw.iloc[:, 0].astype(str).str.strip().eq(key)][0]
        cols = [str(c).strip() for c in raw.iloc[hdr]]
        df = raw.iloc[hdr + 1:].copy()
        df.columns = cols
        df = df.loc[:, [c for c in cols if c not in ('nan', '')]].dropna(how='all')
        return _numeric_where_possible(df.reset_index(drop=True))
    return sheet('Events', 'event_id'), sheet('Observations', 'observation_id'), sheet('Sources', 'source_id')

def clean_events(ev, obs, src):
    ev = clean_province_col(ev, 'province_old', 'events')
    ev['year'] = ev['year'].astype(int)
    for d in (ev, obs, src):
        for c in [c for c in d.columns if c.endswith('_date')]:
            d[c] = d[c].astype(str).str.slice(0, 10).replace({'nan': np.nan, 'NaT': np.nan})
    assert ev.event_id.is_unique and obs.observation_id.is_unique and src.source_id.is_unique
    assert not (set(ev.source_1.dropna()) - set(src.source_id)), 'event cites an unknown source'
    log('events', 'export', 'Events, Observations, Sources sheets -> CSV, values unchanged', len(ev) + len(obs) + len(src),
        'CSV is readable by every notebook; the workbook stays the editable source (T05)')
    return ev, obs, src

def build_event_panel(ev):
    grid = pd.MultiIndex.from_product([PROVINCES, YEARS], names=['province_old', 'year']).to_frame(index=False)
    ds = ev[ev.event_type.isin(['drought', 'salinity'])]
    for hz in ('drought', 'salinity', 'flood'):
        st = ev[ev.event_type == hz].set_index(['province_old', 'year']).event_status.rename(f'ev_{hz}_status')
        grid = grid.merge(st.reset_index(), on=['province_old', 'year'], how='left')
        grid[f'ev_{hz}_status'] = grid[f'ev_{hz}_status'].fillna('no_record')
    doc = ds[ds.event_status == 'documented']
    keys = ['province_old', 'year']
    grid = grid.merge(doc.groupby(keys).size().rename('n').reset_index(), on=keys, how='left')
    grid['ev_documented'] = grid.n.notna().astype(int)
    ver = doc[doc.verification == 'verified'].groupby(keys).size().rename('v').reset_index()
    grid = grid.merge(ver, on=keys, how='left')
    grid['ev_verified'] = grid.v.notna().astype(int)
    stat = ds.groupby(keys).event_status.agg(set).rename('s').reset_index()
    grid = grid.merge(stat, on=keys, how='left')
    def evidence(s):
        if not isinstance(s, set): return 'no_record'
        if 'documented' in s: return 'documented'
        if s & NEG: return 'scoped_negative'
        if 'risk_context_only' in s: return 'context_only'
        return 'not_documented'
    grid['ev_evidence'] = grid.s.map(evidence)
    grid = grid.drop(columns=['n', 'v', 's'])
    log('event_panel', 'derive', 'province × year grid 1995–2025; ev_documented = 1 if a documented drought or salinity row exists',
        len(grid), '0 means no documented occurrence in the T05 dossier, not confirmed absence; ev_evidence keeps the distinction')
    return grid

events, event_obs, event_src = clean_events(*load_events())
event_panel = build_event_panel(events)
event_panel.pivot_table(index='province_old', columns='year', values='ev_documented').loc[:, [1998, 2005, 2010, 2016, 2020, 2024]]
""")

md(r"""
## 6 · Field data (T08, primary data): price audit and interviews

**Inputs (all in `evidence/`).** `price_audit/exports/*.csv` = Google Form export (one row = shop × week, six rice types side by side); `price_audit/manual/*.csv` = values typed from an evidence photo when the collector did not enter the form (each row says who typed it and from which file); `price_audit/photo_check_*.csv` = item-level check of the visit-day shelf photos against the form; `field_interviews/exports/*.csv` = interview form export; `field_interviews/manual/*.csv` = interviews typed from the collector's notes (long format, one row per answer).

**Rules.** Nothing is estimated or filled in: a price that is not in the form, the manual file or a photo stays missing. Evidence is graded per row: *ảnh sổ* (photo of the shop's dated price book), *ảnh xác nhận khớp* (the visit-day confirmation photo shows the same price), *ảnh xác nhận lệch* (the photo shows a different price), *người bán cung cấp* (no book: price given by the seller, as the T08 instruction allows). Charts keep the grades visible; they are not mixed into one level of certainty. Shop names and addresses stay in `evidence/`; clean tables keep only the shop code and province.
""")

code(r"""
RICE_KEYS = ['st25', 'jasmine', 'fragrant', 'white', 'sticky', 'brown']
RICE_VI = {'st25': 'ST25', 'jasmine': 'Jasmine', 'fragrant': 'Gạo thơm thường', 'white': 'Gạo trắng thường',
           'sticky': 'Nếp', 'brown': 'Gạo lứt'}
WEEK_START = {1: '2026-10-26', 2: '2026-11-02', 3: '2026-11-09', 4: '2026-11-16'}
SURVEY_YEAR = 2026
PROVINCE_KEYWORDS = [('Cà Mau', 'Cà Mau'), ('Đồng Nai', 'Đồng Nai'), ('Hồ Chí Minh', 'TP.HCM'), ('Tân Bình', 'TP.HCM'),
                     ('Thủ Dầu Một', 'TP.HCM')]   # Thủ Dầu Một belongs to TP.HCM since 1/7/2025 (Nghị quyết 202/2025/QH15)

def nfc_frame(d):
    # Google Form exports can mix NFC and NFD Vietnamese; compare text only after NFC
    return d.apply(lambda c: c.map(lambda v: unicodedata.normalize('NFC', v) if isinstance(v, str) else v))

def bracket_key(col):
    m = re.search(r'\[(\w+)\]', col)
    return m.group(1) if m else col

def parse_vnd(x):
    if pd.isna(x) or not str(x).strip():
        return np.nan
    v = float(re.sub(r'[^\d]', '', str(x)) or 'nan')
    return v * 1000 if v < 1000 else v      # '20' typed for 20.000 (logged below)

def fix_year(d, table, field):
    d = pd.to_datetime(d, dayfirst=True, errors='coerce')
    bad = d.notna() & (d.dt.year != SURVEY_YEAR)
    if bad.any():
        log(table, 'fix', f'{field}: year typed as {sorted(d[bad].dt.year.unique())} → {SURVEY_YEAR}', bad.sum(),
            'survey and interviews took place 19–22/11/2026; the year was mistyped in the form', task='T08')
        d[bad] = d[bad].apply(lambda t: t.replace(year=SURVEY_YEAR))
    return d

def shop_province(addr):
    for key, prov in PROVINCE_KEYWORDS:
        if key.lower() in str(addr).lower():
            return prov
    return np.nan

# Evidence grades (T08 instruction: shops without a book may give prices from the seller's memory)
EV_BOOK, EV_PHOTO, EV_MISMATCH, EV_SELLER = ('ảnh sổ', 'ảnh xác nhận khớp', 'ảnh xác nhận lệch', 'người bán cung cấp')
BOOK_PHOTO_SHOPS = {'S5': 'evidence/T08/S5/sổ gạo.jpg (sổ tuần 1–4)'}

def load_price_form():
    parts = []
    exports = sorted((EVID / 'price_audit' / 'exports').glob('*.csv'))
    log('price_audit', 'source', f'latest form export used: {exports[-1].name}', len(exports),
        'every export is a full snapshot of the form; older exports stay in evidence/ for the record', task='T08')
    for f in exports[-1:]:
        raw = nfc_frame(pd.read_csv(f, dtype=str))
        raw.columns = [unicodedata.normalize('NFC', c) for c in raw.columns]
        shop_cols = [c for c in raw.columns if '[shop]' in c]
        raw['shop'] = raw[shop_cols].bfill(axis=1).iloc[:, 0] if len(shop_cols) > 1 else raw[shop_cols[0]]
        raw = raw.drop(columns=shop_cols).rename(columns=bracket_key)
        raw = raw.rename(columns={'Ảnh minh chứng giá gạo': 'photo_links', 'Dấu thời gian': 'submitted_at'})
        raw['source_file'] = f.relative_to(EVID).as_posix()
        parts.append(raw)
    form = pd.concat(parts, ignore_index=True)
    form['week'] = form.week.str.extract(r'Tuần\s*(\d)').astype(int)
    form['survey_date'] = fix_year(form.survey_date, 'price_audit', 'survey_date')
    form['shop_province'] = form.shop_address.map(shop_province)
    long = []
    for k in RICE_KEYS:
        d = form[['shop', 'week', 'survey_date', 'collector', 'collector_2', 'shop_province', 'photo_links', 'source_file']].copy()
        d['rice_key'] = k
        for f_ in ['status', 'brand', 'sale_type', 'pack_kg', 'price']:
            d[f_] = form[f'{k}_{f_}']
        long.append(d)
    p = pd.concat(long, ignore_index=True).rename(columns={'brand': 'product_label', 'price': 'price_raw'})
    p['entry_source'] = 'form'
    return p, form

def load_price_manual(form, long):
    files = sorted((EVID / 'price_audit' / 'manual').glob('*.csv'))
    if not files:
        return pd.DataFrame()
    m = pd.concat([nfc_frame(pd.read_csv(f, dtype=str)).assign(source_file=f.relative_to(EVID).as_posix()) for f in files], ignore_index=True)
    m['week'] = m.week.astype(int)
    m['survey_date'] = pd.to_datetime(m.survey_date)
    m['shop_province'] = m.shop.map(form.groupby('shop').shop_province.first())
    m = m.rename(columns={'price_vnd': 'price_raw', 'evidence_file': 'photo_links'})
    m['collector_2'] = np.nan
    fk = long.set_index(['shop', 'week', 'rice_key']).price_raw
    both = [k in fk.index for k in zip(m.shop, m.week, m.rice_key)]
    if any(both):
        a = m[both].set_index(['shop', 'week', 'rice_key']).price_raw.map(parse_vnd)
        b = fk.loc[a.index].map(parse_vnd)
        agree = int(((a == b) | (a.isna() & b.isna())).sum())
        log('price_audit', 'check', 'manual transcription vs later form entry by the collector (same shop × week × type)', int(sum(both)),
            f'{agree} of {int(sum(both))} values identical; the form entry is kept and the manual row dropped', task='T08')
    m = m[[not x for x in both]]
    if len(m):
        log('price_audit', 'add', 'rows typed from an evidence photo (price_audit/manual), not in the form', len(m),
            'collector did not enter these weeks in the form; typed by Đ.Minh from the photo', task='T08')
    return m

def build_price_audit():
    p, form = load_price_form()
    m = load_price_manual(form, p)
    p = pd.concat([p, m], ignore_index=True)
    dup = p.duplicated(['shop', 'week', 'rice_key'], keep=False)
    assert not dup.any(), p[dup]
    p['price_vnd'] = p.price_raw.map(parse_vnd)
    small = p.price_raw.notna() & (p.price_raw.str.replace(r'[^\d]', '', regex=True).str.len().between(1, 3))
    if small.any():
        log('price_audit', 'fix', 'price typed below 1,000 (e.g. "20") read as thousands of VND', small.sum(),
            'the book photo of the same shop shows 20.000 đ/kg', task='T08')
    p['pack_kg'] = pd.to_numeric(p.pack_kg, errors='coerce')
    loose = p.sale_type.eq('Bán rời theo kg')
    ignored = loose & p.pack_kg.gt(1)
    if ignored.any():
        log('price_audit', 'rule', 'loose rice (Bán rời theo kg): price is per kg, pack size ignored', ignored.sum(),
            'collector typed 5 or 10 kg for loose rice; the shop book is in đ/kg', task='T08')
    bag = p.sale_type.eq('Đóng túi / bao') & p.pack_kg.gt(0)
    p['price_vnd_per_kg'] = np.where(bag, p.price_vnd / p.pack_kg, p.price_vnd)
    p.loc[~p.status.eq('Có bán và có giá'), 'price_vnd_per_kg'] = np.nan
    p['rice_type_vi'] = p.rice_key.map(RICE_VI)
    p['week_start'] = pd.to_datetime(p.week.map(WEEK_START))
    iso = p.week_start.dt.isocalendar()
    p['iso_year'], p['iso_week'] = iso.year.astype(int), iso.week.astype(int)
    p['in_hcmc'] = p.shop_province.eq('TP.HCM')
    # evidence grade
    chk = pd.concat([pd.read_csv(f) for f in sorted((EVID / 'price_audit').glob('photo_check_*.csv'))], ignore_index=True)
    chk = chk.set_index(['shop', 'week', 'rice_key']).result
    key = list(zip(p.shop, p.week, p.rice_key))
    p['photo_check'] = [chk.get(k, np.nan) for k in key]
    p['evidence'] = np.select([p.shop.isin(BOOK_PHOTO_SHOPS), p.photo_check.eq('khớp'), p.photo_check.eq('lệch')],
                              [EV_BOOK, EV_PHOTO, EV_MISMATCH], EV_SELLER)
    p['form_photo_attached'] = p.photo_links.fillna('').str.contains('drive.google.com/open')
    # product label consistency within shop × rice type
    norm = (p.product_label.fillna('').str.lower().str.replace('gạo', '', regex=False).str.replace(r'\s+', ' ', regex=True).str.strip())
    p['_norm'] = norm.map(lambda v: unicodedata.normalize('NFC', v))
    n_lab = p[p.status.eq('Có bán và có giá') & p._norm.ne('')].groupby(['shop', 'rice_key'])._norm.nunique()
    changed = n_lab[n_lab > 1].index
    p['label_changed'] = [k in set(changed) for k in zip(p.shop, p.rice_key)]
    log('price_audit', 'flag', 'label_changed: product label differs between weeks for the same shop × rice type',
        int(p.label_changed.sum()), 'a price change may be a product change (e.g. S1 Nếp → Nếp Bắc)', task='T08')
    p['record_id'] = p.shop + '-W' + p.week.astype(str) + '-' + p.rice_key
    cols = ['record_id', 'shop', 'shop_province', 'in_hcmc', 'week', 'week_start', 'iso_year', 'iso_week', 'survey_date',
            'rice_key', 'rice_type_vi', 'product_label', 'status', 'sale_type', 'pack_kg', 'price_vnd', 'price_vnd_per_kg',
            'collector', 'collector_2', 'entry_source', 'evidence', 'photo_check', 'form_photo_attached', 'label_changed', 'source_file']
    p = p[cols].sort_values(['shop', 'rice_key', 'week']).reset_index(drop=True)
    log('price_audit', 'build', 'wide form → long (shop × week × rice type); VND/kg; evidence grade per row', len(p),
        'one unit and one row per observation; weekly key for joins (brief §2.2)', task='T08')
    return p

price_audit = build_price_audit()
price_audit.pivot_table(index='shop', columns='week', values='price_vnd_per_kg', aggfunc='count')
""")

code(r"""
# Evidence grade by shop: 'ảnh sổ' and 'ảnh xác nhận khớp' are backed by a photo the team can show
price_audit[price_audit.status.eq('Có bán và có giá')].pivot_table(index=['shop', 'shop_province'], columns='evidence',
                                                                  values='record_id', aggfunc='count', fill_value=0)
""")

code(r"""
SEG_FIELDS = ['role', 'province', 'experience', 'climate_changes', 'climate_risks', 'severe_event', 'event_year', 'event_season',
              'impacts', 'impact_example', 'responses', 'response_experience', 'information_sources', 'warning_timeliness',
              'warning_needs', 'salt_tolerant_awareness', 'variety_barriers', 'recommendations', 'additional_comments',
              'interviewer_notes']
COLLECTOR_SHOP = {'Đ.Minh': 'S1', 'Hân': 'S2', 'Thư': 'S3', 'V.Minh': 'S4', 'Tín': 'S5', 'Thắng': 'S6'}

def build_interviews():
    meta, segs = [], []
    for f in sorted((EVID / 'field_interviews' / 'exports').glob('*.csv')):
        raw = nfc_frame(pd.read_csv(f, dtype=str))
        raw.columns = [unicodedata.normalize('NFC', c) for c in raw.columns]
        raw = raw.rename(columns=bracket_key)
        raw = raw.rename(columns={'Cô/chú/anh/chị có đồng ý ghi âm không?': 'consent_recording', 'Dấu thời gian': 'submitted_at'})
        raw['interview_date'] = fix_year(raw.interview_date, 'interviews', 'interview_date')
        for _, r in raw.iterrows():
            ref = f"{COLLECTOR_SHOP.get(r.collector, r.collector)}-seller" if str(r.role).startswith('Bán') else f'form-{_}'
            meta.append(dict(interview_ref=ref, role=r.role, collector=r.collector, interview_date=r.interview_date,
                             interview_mode=r.interview_mode, consent=r.consent, consent_verify=r.consent_verify,
                             consent_recording=r.get('consent_recording'), instrument='form_T07',
                             entry_source='form', source_file=f.relative_to(EVID).as_posix()))
            for q in SEG_FIELDS:
                if pd.notna(r.get(q)) and str(r.get(q)).strip():
                    segs.append(dict(interview_ref=ref, instrument='form_T07', question_key=q, answer_text=str(r[q]).strip()))
    for f in sorted((EVID / 'field_interviews' / 'manual').glob('*.csv')):
        m = nfc_frame(pd.read_csv(f, dtype=str))
        for ref, g in m.groupby('interview_ref', sort=False):
            r = g.iloc[0]
            meta.append(dict(interview_ref=ref, role=r.role, collector=r.collector,
                             interview_date=pd.to_datetime(r.interview_date, errors='coerce'), interview_mode=r.interview_mode,
                             consent=r.consent, consent_verify=r.consent_verify, consent_recording='chưa ghi',
                             instrument=r.instrument, entry_source='nhập hộ từ ghi chép', source_file=f.relative_to(EVID).as_posix()))
            segs += g[['interview_ref', 'instrument', 'question_key', 'answer_text']].to_dict('records')
        log('interviews', 'add', 'interviews typed from the collectors\' notes (field_interviews/manual)', m.interview_ref.nunique(),
            'interviews took place but the form was not filled; consent and date still to be confirmed by the collector', task='T08')
    meta = pd.DataFrame(meta)
    meta['interview_time'], meta['respondents_note'], meta['recall_note'] = pd.Series([''] * len(meta), dtype=object), '', ''
    meta['n_respondents'], meta['respondent_group'], meta['group_respondents'] = 1.0, '', np.nan
    # Metadata confirmed later by the team lead (date, time, number of people behind a consolidated record, recall caveats)
    for f in sorted((EVID / 'field_interviews').glob('interview_meta_updates_*.csv')):
        up = nfc_frame(pd.read_csv(f, dtype=str))
        for _, u in up.iterrows():
            hit = meta.interview_ref.eq(u.interview_ref)
            assert hit.any(), u.interview_ref
            val = (pd.to_datetime(u.value) if u.field == 'interview_date' else
                   pd.to_numeric(u.value, errors='coerce') if u.field in ('n_respondents', 'group_respondents') else u.value)
            meta.loc[hit, u.field] = val
        log('interviews', 'update', f'metadata confirmed after the interview ({f.name}; fields: {", ".join(sorted(up.field.unique()))})', len(up),
            'source of every value is in the file (who confirmed it and when); later files override earlier ones, '
            'e.g. 24/11 corrects the farmer group from 4 to 5 people and records verbal consent retrospectively', task='T08')
    meta['role_group'] = np.where(meta.role.str.startswith('Bán'), 'Người bán gạo', 'Người trồng lúa')
    meta = meta.sort_values(['role_group', 'interview_date', 'interview_ref'], na_position='last').reset_index(drop=True)
    meta.insert(0, 'interview_id', [f'INT{i:02d}' for i in range(1, len(meta) + 1)])
    ids = meta.set_index('interview_ref').interview_id
    segs = pd.DataFrame(segs)
    segs.insert(0, 'interview_id', segs.interview_ref.map(ids))
    segs.insert(0, 'segment_id', segs.interview_id + '-' + segs.groupby('interview_id').cumcount().add(1).astype(str).str.zfill(2))
    meta['n_segments'] = meta.interview_id.map(segs.interview_id.value_counts())
    meta['consent_ok'] = meta.consent.eq('Có')
    log('interviews', 'build', 'one row per interview + one row per answer (segment) for coding (T09)', len(meta),
        'anonymous ids INT01…; no names or phone numbers in clean tables', task='T08')
    return meta.drop(columns='interview_ref'), segs.drop(columns='interview_ref'), ids

interviews, interview_segments, INT_IDS = build_interviews()

def collector_share():
    pr = price_audit[price_audit.status.eq('Có bán và có giá')].groupby('collector').size().rename('price_rows')
    iv = interviews.groupby('collector').size().rename('interviews')
    c = pd.concat([pr, iv], axis=1).fillna(0).astype(int)
    c = c.reindex(['Đ.Minh', 'Hân', 'Thư', 'V.Minh', 'Tín', 'Thắng', 'chưa ghi']).fillna(0).astype(int)
    c['price_share_pct'] = (100 * c.price_rows / c.price_rows.sum()).round(1)
    c['interview_share_pct'] = (100 * c.interviews / c.interviews.sum()).round(1)
    return c.reset_index(names='collector')

collector_share_tab = collector_share()
interviews[['interview_id', 'role_group', 'collector', 'interview_date', 'interview_time', 'n_respondents', 'consent', 'entry_source', 'n_segments', 'recall_note']]
""")

md(r"""
## 7 · Master table: province × season × year

Joins (all left joins on the GSO rows, so no GSO row can disappear):

| Table joined | Key | Note |
|---|---|---|
| `climate_season` (version = `CLIMATE_VERSION`) | province_old, season_code, year | Apr–Nov window for HT+TĐ |
| `enso_discharge` | season_code, year | discharge = Jan–Apr of the same calendar year, from 1997 |
| `event_panel` | province_old, year | dry season ending in `year`; most relevant to Đông xuân |

**Descriptive yield anomaly (changed 24/11).** For each province × season the technology trend is a *robust LOESS* (span 0.5 ≈ 15 years, 3 bisquare robustness iterations) fitted to official yields 1995–2024 (Cần Thơ and Hậu Giang from 2004, after the boundary change; at least 10 years); `yield_anom_pct` = 100·(yield/trend − 1), the multiplicative form recommended by Lu et al. (2017, *Agricultural and Forest Meteorology* 237–238: 196–208). Why not a straight line: yields rose fast until about 2015 and then levelled off, so a line over-predicts the late years and under-predicts the middle ones (residual lag-1 correlation ≈ 0.37 in ĐX; median anomaly by period −1.8, +1.2, +5.0, −1.5, −2.1%). Least squares is also pulled by total losses: Bến Tre ĐX 2016 and 2020 (≈ 0 t/ha) turned its line downward, so every normal year read +10 to +26%. With robust LOESS the lag-1 correlation drops to ≈ 0.1 and the period medians stay within ±1.6%. The linear version is kept as `yield_anom_pct_linear` for the T16 robustness check.
""")

code(r"""
CLIM_COLS = ['clim_n_months', 'clim_window', 'precip_mm', 'precip_anom_pct', 'tmean_c', 'tmean_anom_c', 'tmax_c',
             'tmax_anom_c', 'hot_days_35', 'hot_days_anom', 'et0_mm', 'spei3_end', 'spei3_min',
             'precip_anom_pct_b8110', 'tmean_anom_c_b8110', 'tmax_anom_c_b8110', 'hot_days_anom_b8110']

def detect_season_reclass(gso, min_ha=5_000):
    # Brief §2.4 trap: seasons reported differently across years. A reclassification is a year in which Mùa area
    # falls by >= min_ha, Hè thu + Thu đông rises by >= 70% of that fall, and the annual total moves by <= 30% of it:
    # area changed label, not fields. Returns {province: first year of the new classification}.
    a = (gso[gso.unit_type == 'province'].pivot_table(index=['unit_name', 'year'], columns='season_code', values='area_ha')
         .fillna(0).reset_index().sort_values(['unit_name', 'year']))
    d = a.groupby('unit_name')[['MUA', 'HE_THU_THU_DONG', 'CA_NAM']].diff()
    hit = a[(d.MUA <= -min_ha) & (d.HE_THU_THU_DONG >= -0.7 * d.MUA) & (d.CA_NAM.abs() <= -0.3 * d.MUA)]
    breaks = dict(zip(hit.unit_name, hit.year.astype(int)))
    moved = (-d.MUA[hit.index]).sum()
    log('gso_rice_long', 'detect', 'Mùa area −≥5,000 ha moved to Hè thu+Thu đông with annual total unchanged (±30%)',
        len(hit), f'season reclassification in {breaks} ({moved:,.0f} ha relabelled); trends for Mùa and HT+TĐ in these '
        'provinces get a level shift from the break year', by='Đ.Minh (T06 audit)')
    return breaks

TREND_FRAC = 0.5   # LOESS span: ~15 of 30 years; chosen on 24/11 (see markdown above)

from statsmodels.nonparametric.smoothers_lowess import lowess

def _robust_loess(x, y, x_out, frac=TREND_FRAC):
    # Robust LOESS (tricube weights, 3 bisquare robustness iterations; Cleveland 1979) evaluated at x_out.
    # Outside the fitted years (2025 preliminary) the trend is extended with the slope of its last 4 fitted years.
    f = lowess(y, x, frac=frac, it=3, return_sorted=True)
    xs, ix = np.unique(f[:, 0], return_index=True)
    ys = f[ix, 1]
    out = np.interp(x_out, xs, ys)
    hi, lo = x_out > xs[-1], x_out < xs[0]
    out[hi] = ys[-1] + (ys[-1] - ys[-4]) / (xs[-1] - xs[-4]) * (x_out[hi] - xs[-1])
    out[lo] = ys[0] + (ys[3] - ys[0]) / (xs[3] - xs[0]) * (x_out[lo] - xs[0])
    return out

def add_yield_anomaly(m, breaks=None):
    breaks = breaks or {}
    m = m.copy()
    m['yield_trend_t_ha'] = np.nan
    m['yield_trend_linear_t_ha'] = np.nan
    m['trend_n_years'] = 0
    m['trend_break_year'] = np.nan
    m['flag_season_reclass'] = False
    for (p, s), g in m.groupby(['province_old', 'season_code']):
        fit = g[g.yield_t_ha.notna() & ~g.is_preliminary & g.year.between(*TREND_YEARS)]
        valid = g.yield_t_ha.notna()
        if p in ('Cần Thơ', 'Hậu Giang'):
            fit, valid = fit[fit.year >= 2004], valid & (g.year >= 2004)
        if len(fit) < 10:
            continue
        idx = g.index[valid]
        yr_fit, y_fit = fit.year.to_numpy(float), fit.yield_t_ha.to_numpy(float)
        yr = m.loc[idx, 'year'].to_numpy(float)
        by = breaks.get(p) if s in ('MUA', 'HE_THU_THU_DONG') else None
        if by is not None:
            # level shift at the reclassification year: yield = b0 + b1·year + c·[year ≥ by]; the robust trend is
            # fitted to yields with the shift c removed, then c is added back from the break year
            X = np.column_stack([np.ones(len(fit)), yr_fit, (yr_fit >= by).astype(float)])
            b0, b1, c = np.linalg.lstsq(X, y_fit, rcond=None)[0]
            lin = b0 + b1 * yr + c * (yr >= by)
            rob = _robust_loess(yr_fit, y_fit - c * (yr_fit >= by), yr) + c * (yr >= by)
            m.loc[g.index, 'trend_break_year'] = by
            m.loc[g.index[g.year >= by], 'flag_season_reclass'] = True
        else:
            b1, b0 = np.polyfit(yr_fit, y_fit, 1)
            lin = b0 + b1 * yr
            rob = _robust_loess(yr_fit, y_fit, yr)
        m.loc[idx, 'yield_trend_t_ha'] = rob
        m.loc[idx, 'yield_trend_linear_t_ha'] = lin
        m.loc[g.index, 'trend_n_years'] = len(fit)
    m['yield_anom_t_ha'] = m.yield_t_ha - m.yield_trend_t_ha
    m['yield_anom_pct'] = 100 * (m.yield_t_ha / m.yield_trend_t_ha - 1)
    m['yield_anom_pct_linear'] = 100 * (m.yield_t_ha / m.yield_trend_linear_t_ha - 1)
    # round derived values so the file is identical across numpy/pandas versions (differences were ~1e-13)
    m[['yield_trend_t_ha', 'yield_trend_linear_t_ha', 'yield_anom_t_ha']] = m[['yield_trend_t_ha', 'yield_trend_linear_t_ha', 'yield_anom_t_ha']].round(4)
    m[['yield_anom_pct', 'yield_anom_pct_linear']] = m[['yield_anom_pct', 'yield_anom_pct_linear']].round(3)
    n = int(m.yield_anom_pct.notna().sum())
    log('master_long', 'derive', f'robust LOESS trend (span {TREND_FRAC}, 3 robustness iterations) per province × season on official years '
        f'{TREND_YEARS[0]}–{TREND_YEARS[1]} (Cần Thơ, Hậu Giang from 2004; ≥10 years; level shift kept at the 2015 season '
        'reclassification); yield_anom_pct = 100·(yield/trend − 1); the linear trend is kept as yield_anom_pct_linear', n,
        'changed 24/11: the linear trend left autocorrelated residuals (median lag-1 r ≈ 0.37 in ĐX) and an inverted-U '
        'pattern by period because yields levelled off after about 2015; in Bến Tre ĐX the two near-zero years turned '
        'its slope negative, so every normal year read +10 to +26%. Robust LOESS follows Lu et al. (2017, Agric. For. Meteorol.)')
    return m

def build_master(gso, cw, climate_season, enso_discharge, event_panel):
    g = gso[(gso.unit_type == 'province') & gso.season_code.isin(SEASONS3)].copy()
    log('master_long', 'filter', 'keep the 13 provinces and the three crop seasons (drop Cả năm, ĐBSCL, CẢ NƯỚC rows)',
        len(gso) - len(g), 'one grain per table; annual and aggregate rows stay in gso_rice_long.csv')
    g = g.rename(columns={'unit_name': 'province_old'})
    g['season_short'] = g.season_code.map(SEASON_SHORT)
    g['has_data'] = g.yield_t_ha.notna()
    g['flag_small_area'] = g.area_ha < SMALL_AREA_HA
    log('master_long', 'flag', f'flag_small_area = area_ha < {SMALL_AREA_HA:,}', int(g.flag_small_area.sum()),
        'yield on a small planted area is noisy; weight by area or exclude in delta-level analysis')
    keep = ['province_old', 'province_new_2025', 'region_new_2025', 'coastal', 'season_code', 'season_vi', 'season_short',
            'year', 'is_preliminary', 'area_ha', 'production_t', 'yield_t_ha', 'yield_t_ha_calc', 'has_data',
            'value_status', 'flag_yield_mismatch', 'flag_small_area', 'boundary_note']
    m = add_yield_anomaly(g[keep].reset_index(drop=True), detect_season_reclass(gso))
    cs = climate_season[climate_season.clim_version == CLIMATE_VERSION]
    m = m.merge(cs[['province_old', 'season_code', 'year', 'clim_version'] + CLIM_COLS],
                on=['province_old', 'season_code', 'year'], how='left', validate='one_to_one')
    log('master_long', 'merge', f'climate_season (version {CLIMATE_VERSION}) on province_old, season_code, year', len(m),
        'brief §2.2: province × season × year table with climate anomalies')
    m = m.merge(enso_discharge, on=['season_code', 'year'], how='left', validate='many_to_one')
    m = m.merge(event_panel, on=['province_old', 'year'], how='left', validate='many_to_one')
    log('master_long', 'merge', 'enso_discharge on season_code, year; event_panel on province_old, year', len(m),
        'brief §2.2: join the event table by year and province')
    return m.sort_values(['province_old', 'season_code', 'year']).reset_index(drop=True)

def build_province_dim(cw, elev, pts):
    e = clean_province_col(elev.rename(columns={'province_src': 'province_old'}), 'province_old', 'elevation_by_province')
    p = clean_province_col(pts, 'province', 'points_rice')
    c = p[p.version == 'centroid'].set_index('province')[['lat', 'lon']].add_prefix('centroid_')
    n = p[p.version == 'paddy'].groupby('province').size().rename('n_paddy_points')
    d = (cw.drop(columns=['note', 'legal_basis']).merge(e, on='province_old', how='left', validate='one_to_one')
         .merge(c, left_on='province_old', right_index=True, how='left')
         .merge(n, left_on='province_old', right_index=True, how='left'))
    d['province_group'] = np.where(d.coastal, 'coastal', 'inland')
    return d

master = build_master(gso, cw, climate_season, enso_discharge, event_panel)
province_dim = build_province_dim(cw, clim_raw['elevation_by_province'], clim_raw['points_rice'])
master.shape
""")

md(r"""
## 8 · Validation

Each check raises an error if it fails, so a notebook that runs to the end has passed all of them. Results are also written to `data/qa/qa_checks.csv`.
""")

code(r"""
QA_ROWS = []

def check(name, ok, detail=''):
    QA_ROWS.append(dict(check=name, severity='error', passed=bool(ok), detail=str(detail)))
    assert ok, f'QA failed: {name} {detail}'

def warn(name, ok, detail=''):
    # data issues owned by another task: recorded and shown, but they do not stop the pipeline
    QA_ROWS.append(dict(check=name, severity='warning', passed=bool(ok), detail=str(detail)))

def validate_all():
    key = ['province_old', 'season_code', 'year']
    check('master grain 13 × 3 × 31', len(master) == 13 * 3 * len(YEARS), len(master))
    check('master key unique', not master.duplicated(key).any())
    check('climate_season key unique', not climate_season.duplicated(['province_old', 'clim_version', 'season_code', 'year']).any())
    check('enso_discharge key unique', not enso_discharge.duplicated(['season_code', 'year']).any())
    check('event_panel key unique', not event_panel.duplicated(['province_old', 'year']).any())
    d = master[master.has_data]
    check('yield within 0–10 t/ha', d.yield_t_ha.between(0, 10).all(), d.yield_t_ha.agg(['min', 'max']).round(2).to_dict())
    check('no province row with reported yield outside production/area rounding range', (~d.flag_yield_mismatch).all())
    check('area and production positive when present', (d.area_ha > 0).all() and (d.production_t >= 0).all())
    check('seasons sum to Cả năm within 1% (T03 check)', (~t03_out['gso_season_sum_check.csv'].flag).all())
    check('13 provinces sum to ĐBSCL row within 0.5% (T03 check)', (~t03_out['gso_region_sum_check.csv'].flag).all())
    check('every master row has climate', master.precip_mm.notna().all(), int(master.precip_mm.isna().sum()))
    check('every master row has ONI', master.oni_mean.notna().all())
    q = master[master.year >= 1997]
    check('discharge present from 1997', q.q_kratie_dry_mean_m3s.notna().all() and q.q_tanchau_dry_mean_m3s.notna().all())
    ref = climate_monthly[(climate_monthly.year.between(1991, 2020))].spei3.dropna()
    check('SPEI-3 standardised in 1991–2020', abs(ref.mean()) < 0.1 and abs(ref.std() - 1) < 0.1,
          f'mean {ref.mean():.2f}, sd {ref.std():.2f}')
    kr = enso_discharge.drop_duplicates('year').set_index('year')
    check('dry-season discharge anomaly negative in 2016 and 2020 (signal direction)',
          (kr.loc[[2016, 2020], ['q_kratie_dry_anom_pct', 'q_tanchau_dry_anom_pct']] < 0).all().all())
    check('event provinces are the 13 old provinces', set(events.province_old) <= set(PROVINCES))
    check('events cite registered sources', set(events.source_1.dropna()) <= set(event_src.source_id))
    check('price rows unique per shop × week × rice type', not price_audit.duplicated(['shop', 'week', 'rice_key']).any())
    pv = price_audit.price_vnd_per_kg.dropna()
    check('retail prices within 8,000–60,000 VND/kg', pv.between(8_000, 60_000).all(), f'{pv.min():,.0f}–{pv.max():,.0f}')
    hcmc4 = price_audit[price_audit.in_hcmc & price_audit.price_vnd_per_kg.notna()].groupby('shop').week.nunique()
    warn('≥ 4 shops in TP.HCM with all 4 weeks priced (brief §2.3)', (hcmc4 == 4).sum() >= 4, f'{(hcmc4 == 4).sum()} shops')
    ev = price_audit[price_audit.price_vnd_per_kg.notna()]
    warn('price rows backed by a book or confirmation photo', ev.evidence.isin([EV_BOOK, EV_PHOTO]).mean() > 0.5,
         f'{int(ev.evidence.isin([EV_BOOK, EV_PHOTO]).sum())} of {len(ev)} rows; the rest are seller-reported (allowed by the T08 instruction)')
    n_resp = int(interviews.n_respondents.sum() + interviews.drop_duplicates('respondent_group').group_respondents.sum())
    warn('≥ 10 interviewees (brief §2.3; team decision 24/11: count people, disclose the group session)', n_resp >= 10,
         f'{n_resp} respondents in {len(interviews)} records; the farmer records are consolidated notes of one group conversation')
    warn('consent recorded for every interview', interviews.consent_ok.all(),
         f'{(~interviews.consent_ok).sum()} without recorded consent')
    warn('at least one interviewee agreed to a verification call (brief §2.3 spot-check)', interviews.consent_verify.eq('Có').any(),
         f"{interviews.consent_verify.eq('Có').sum()} of {len(interviews)} records")
    check('no interview without answers', interviews.n_segments.gt(0).all())
    s = master[master.has_data & master.yield_anom_pct.notna()]
    check('yield anomaly available for most rows with data', len(s) / master.has_data.sum() > 0.9,
          f'{len(s)} of {int(master.has_data.sum())}')
    bad_id = event_obs.loc[~event_obs.observation_id.astype(str).str.fullmatch(r'O\d{3}'), 'observation_id'].tolist()
    warn('T05: observation ids follow O###', not bad_id, bad_id)
    snap = events[(events.impact_value_role == 'primary') & events.rice_damage_scope.astype(str).str.startswith('as_of')]
    warn('T05: primary rice_damage_ha is not an early-season snapshot', snap.empty,
         f'{len(snap)} rows: ' + ', '.join(snap.event_id.head(8)))
    n_base = int(enso_discharge.drop_duplicates('year').query('1991 <= year <= 2020').q_kratie_dry_mean_m3s.notna().sum())
    warn('T04: discharge anomaly baseline covers 1991–2020', n_base >= 30, f'{n_base} years (GloFAS starts 1997)')
    warn('GSO: no season reclassification between Mùa and HT+TĐ', not master.flag_season_reclass.any(),
         master.loc[master.flag_season_reclass].groupby('province_old').year.min().to_dict())

validate_all()
pd.DataFrame(QA_ROWS)
""")

code(r"""
# Missingness map: share of missing values per variable, season and year (empty GSO cells are real gaps, not zeros)
VARS = ['area_ha', 'yield_t_ha', 'yield_anom_pct', 'precip_anom_pct', 'spei3_min', 'tmax_anom_c',
        'oni_mean', 'q_kratie_dry_anom_pct', 'ev_documented']
fig, axes = plt.subplots(1, 3, figsize=(15, 4.2), sharey=True)
cmap = 'Purples'  # QA figure: needs a wider lightness range than the pastel house ramp
for ax, s in zip(axes, SEASONS3):
    sub = master[master.season_code == s]
    grid = sub.groupby('year')[VARS].agg(lambda c: c.isna().mean()).T
    im = ax.imshow(grid.to_numpy(float), aspect='auto', cmap=cmap, vmin=0, vmax=1)
    ax.set_title(SEASON_SHORT[s], loc='left')
    ax.set_xticks(range(0, len(grid.columns), 5), grid.columns[::5])
    ax.set_yticks(range(len(VARS)), VARS)
fig.colorbar(im, ax=axes, shrink=0.8, label='share of the 13 provinces missing')
fig.suptitle('Missing values in master_long by season and year (Mùa gaps = provinces without a Mùa crop)', x=0.02, ha='left')
fig.savefig(QA / 'missingness_master.png', dpi=150, bbox_inches='tight')
plt.show()
""")

md(r"""
## 9 · Write outputs

Tables to `data/clean/`, QA files to `data/qa/`, and the documentation files to `data/`. A manifest with row counts and SHA-256 lets anyone check that their copy matches the latest run.
""")

code(r"""
OUT = {
    'master_long.csv': master,
    'climate_season.csv': climate_season,
    'climate_monthly.csv': climate_monthly,
    'enso_discharge.csv': enso_discharge,
    'events.csv': events,
    'event_observations.csv': event_obs,
    'event_sources.csv': event_src,
    'event_panel.csv': event_panel,
    'province_dim.csv': province_dim,
    'price_audit.csv': price_audit,
    'interviews.csv': interviews,
    'interview_segments.csv': interview_segments,
    'collector_share.csv': collector_share_tab,
}
for name, d in OUT.items():
    d.to_csv(CLEAN / name, index=False, encoding='utf-8')

pd.DataFrame(QA_ROWS).to_csv(QA / 'qa_checks.csv', index=False, encoding='utf-8')

t03_log = pd.read_csv(PARTS / 'cleaning_log_T03.csv').drop(columns='step')
cleaning_log = pd.concat([t03_log, pd.DataFrame(LOG)], ignore_index=True)
cleaning_log.insert(0, 'step', range(1, len(cleaning_log) + 1))
cleaning_log.to_csv(DATA / 'cleaning_log.csv', index=False, encoding='utf-8')

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
manifest = pd.DataFrame([dict(file=p.name, rows=len(pd.read_csv(p)), sha256=sha(p)) for p in sorted(CLEAN.glob('*.csv'))])
manifest.to_csv(QA / 'clean_manifest.csv', index=False)
manifest
""")

md(r"""
## 10 · Data dictionary and data abstraction table

One spec drives both documents. The cell fails if any column of any clean table is undocumented, so the dictionary cannot drift from the data. Abstraction terms follow Lecture 2 (Munzner): attribute type (categorical / ordinal / quantitative), direction (sequential / diverging / cyclic), role (key / value).
""")

code(r"""
T = {}   # table -> dict(type, grain, keys, cols=[(pattern, meaning, unit, attr, direction, role)])

def table(name, dtype, grain, keys, cols):
    T[name] = dict(type=dtype, grain=grain, keys=keys, cols=cols)

CAT, ORD, Q, B, TXT, TIME = 'categorical', 'ordinal', 'quantitative', 'categorical (boolean)', 'text', 'quantitative (time)'
SEQ, DIV, NA_ = 'sequential', 'diverging', '—'

CLIM_SPEC = [
    ('clim_version', 'ERA5 sampling: centroid of the province or mean of rice-area points (T04)', '', CAT, NA_, 'key/attribute'),
    ('clim_n_months', 'number of months in the climate window', 'months', Q, SEQ, 'value'),
    ('clim_window', 'months of the climate window for this season', '', TXT, NA_, 'attribute'),
    ('precip_mm', 'total rainfall in the window', 'mm', Q, SEQ, 'value'),
    ('precip_anom_pct', 'rainfall anomaly vs 1991–2020 mean of the same window', '%', Q, DIV, 'value'),
    ('tmean_c', 'mean daily mean temperature in the window', '°C', Q, SEQ, 'value'),
    ('tmean_anom_c', 'mean temperature anomaly vs 1991–2020', '°C', Q, DIV, 'value'),
    ('tmax_c', 'mean daily maximum temperature in the window', '°C', Q, SEQ, 'value'),
    ('tmax_anom_c', 'maximum temperature anomaly vs 1991–2020', '°C', Q, DIV, 'value'),
    ('hot_days_35', 'days with Tmax ≥ 35 °C in the window (point mean)', 'days', Q, SEQ, 'value'),
    ('hot_days_anom', 'hot-day anomaly vs 1991–2020', 'days', Q, DIV, 'value'),
    ('et0_mm', 'FAO reference evapotranspiration, window total', 'mm', Q, SEQ, 'value'),
    ('spei3_end', 'SPEI-3 at the last month of the window (negative = drier)', 'z', Q, DIV, 'value'),
    ('spei3_min', 'lowest monthly SPEI-3 inside the window', 'z', Q, DIV, 'value'),
    (r'.*_b8110$', 'same anomaly against the 1981–2010 baseline (sensitivity)', 'as above', Q, DIV, 'value'),
    ('oni_mean', 'mean ONI over the months of the window (NOAA CPC)', '°C', Q, DIV, 'value'),
    ('enso_phase', 'El Nino if oni_mean ≥ 0.5, La Nina if ≤ −0.5, else Neutral', '', ORD, DIV, 'attribute'),
]
Q_SPEC = [
    (r'q_(kratie|tanchau)_dry_mean_m3s', 'GloFAS simulated mean discharge Jan–Apr of `year` at Kratie / Tân Châu', 'm³/s', Q, SEQ, 'value'),
    (r'q_(kratie|tanchau)_dry_anom_pct', 'dry-season discharge anomaly vs 1991–2020', '%', Q, DIV, 'value'),
    (r'q_(kratie|tanchau)_dry_anom_z', 'dry-season discharge anomaly in standard deviations', 'z', Q, DIV, 'value'),
]
EV_SPEC = [
    (r'ev_(drought|salinity|flood)_status', 'T05 event_status for this hazard, or no_record', '', CAT, NA_, 'attribute'),
    ('ev_documented', '1 if T05 documents a drought or salinity occurrence in the dry season ending in `year`; 0 = no documented occurrence (not confirmed absence)', '', B, NA_, 'attribute'),
    ('ev_verified', '1 if a documented row is verified by ≥2 independent sources', '', B, NA_, 'attribute'),
    ('ev_evidence', 'documented / scoped_negative / context_only / not_documented / no_record', '', CAT, NA_, 'attribute'),
]
GSO_SPEC = [
    ('province_old', 'province before the 2025 merger (13 old ĐBSCL provinces)', '', CAT, NA_, 'key'),
    ('province_new_2025', 'province after Nghị quyết 202/2025/QH15', '', CAT, NA_, 'key (alternative)'),
    ('region_new_2025', 'region after Nghị quyết 306/NQ-CP (Long An → Đông Nam Bộ)', '', CAT, NA_, 'attribute'),
    ('coastal', 'province borders the sea (8 of 13)', '', B, NA_, 'attribute'),
    ('season_code', 'GSO crop: DONG_XUAN, HE_THU_THU_DONG (one series), MUA; climate tables also HE_THU, THU_DONG', '', ORD, 'cyclic', 'key'),
    ('season_vi', 'Vietnamese season label as published', '', CAT, NA_, 'attribute'),
    ('season_short', 'short label for charts: ĐX, HT+TĐ, Mùa', '', CAT, NA_, 'attribute'),
    ('year', 'GSO statistical year; for ĐX = harvest year', 'year', TIME, SEQ, 'key'),
    ('is_preliminary', 'True for "Sơ bộ 2025"', '', B, NA_, 'attribute'),
    ('area_ha', 'planted area', 'ha', Q, SEQ, 'value'),
    ('production_t', 'paddy production', 't', Q, SEQ, 'value'),
    ('yield_t_ha', 'reported yield (tạ/ha ÷ 10)', 't/ha', Q, SEQ, 'value'),
    ('yield_t_ha_calc', 'production ÷ area (check)', 't/ha', Q, SEQ, 'value'),
    ('has_data', 'GSO published a yield for this row', '', B, NA_, 'attribute'),
    ('value_status', '"empty in GSO" when the cell is blank in the source (not zero)', '', CAT, NA_, 'quality flag'),
    ('flag_yield_mismatch', 'reported yield outside the rounding range of production ÷ area', '', B, NA_, 'quality flag'),
    ('flag_small_area', f'area_ha < {SMALL_AREA_HA:,} ha: ratio is noisy', '', B, NA_, 'quality flag'),
    ('boundary_note', 'Cần Thơ 1995–2003 includes Hậu Giang', '', TXT, NA_, 'quality flag'),
]
table('master_long', 'table (flat), long format', 'old province × GSO crop season × year, 1995–2025',
      ['province_old', 'season_code', 'year'],
      GSO_SPEC + [
        ('yield_trend_t_ha', 'robust LOESS trend of yield per province × season (official years 1995–2024, span 0.5)', 't/ha', Q, SEQ, 'value (derived)'),
        ('yield_trend_linear_t_ha', 'linear trend of yield (robustness only)', 't/ha', Q, SEQ, 'value (derived)'),
        ('trend_n_years', 'number of years used to fit the trend', 'years', Q, SEQ, 'attribute'),
        ('trend_break_year', 'year GSO moved area from Mùa to HT+TĐ in this province; trend has a level shift from it', 'year', TIME, SEQ, 'attribute'),
        ('flag_season_reclass', 'row is after a Mùa → HT+TĐ reclassification (compare levels across the break with care)', '', B, NA_, 'quality flag'),
        ('yield_anom_t_ha', 'yield minus trend', 't/ha', Q, DIV, 'value (derived)'),
        ('yield_anom_pct', 'yield deviation from trend', '%', Q, DIV, 'value (derived)'),
        ('yield_anom_pct_linear', 'yield deviation from the linear trend (robustness only)', '%', Q, DIV, 'value (derived)'),
      ] + CLIM_SPEC + Q_SPEC + EV_SPEC)
table('climate_season', 'table (flat), long format', 'old province × climate version × season window × year, 1982–2025',
      ['province_old', 'clim_version', 'season_code', 'year'],
      [GSO_SPEC[0], GSO_SPEC[4], GSO_SPEC[7]] + CLIM_SPEC)
table('climate_monthly', 'table (flat), long format', 'old province × climate version × month, 1981–2025',
      ['province_old', 'clim_version', 'year', 'month'],
      [GSO_SPEC[0], CLIM_SPEC[0], ('year', 'calendar year', 'year', TIME, SEQ, 'key'),
       ('month', 'calendar month', 'month', ORD, 'cyclic', 'key'),
       ('days_in_month', 'days in the calendar month', 'days', Q, SEQ, 'attribute'),
       ('precip_mm', 'monthly rainfall total', 'mm', Q, SEQ, 'value'),
       ('tmax_mean', 'mean daily maximum temperature', '°C', Q, SEQ, 'value'),
       ('tmean_mean', 'mean daily mean temperature', '°C', Q, SEQ, 'value'),
       ('et0_mm', 'monthly FAO reference evapotranspiration', 'mm', Q, SEQ, 'value'),
       ('hot_days_35', 'days with Tmax ≥ 35 °C (point mean)', 'days', Q, SEQ, 'value'),
       ('n_days', 'days with data (month set to NaN if < 90%)', 'days', Q, SEQ, 'quality'),
       ('n_points', 'ERA5 points averaged', 'count', Q, SEQ, 'quality'),
       ('spei3', 'SPEI-3 (Vicente-Serrano et al. 2010, log-logistic, fitted 1991–2020)', 'z', Q, DIV, 'value')])
table('enso_discharge', 'table (flat)', 'season window × year', ['season_code', 'year'],
      [GSO_SPEC[4], GSO_SPEC[7]] + CLIM_SPEC[-2:] + Q_SPEC)
table('event_panel', 'table (flat), complete grid', 'old province × year, 1995–2025', ['province_old', 'year'],
      [GSO_SPEC[0], GSO_SPEC[7]] + EV_SPEC)
table('province_dim', 'table (flat), dimension', 'old province', ['province_old'],
      [GSO_SPEC[0], GSO_SPEC[1], GSO_SPEC[2], GSO_SPEC[3],
       ('province_group', 'coastal or inland (from `coastal`)', '', CAT, NA_, 'attribute'),
       ('n_pixels', 'Copernicus DEM pixels inside the province polygon', 'count', Q, SEQ, 'quality'),
       ('elev_mean_m', 'mean DEM elevation (DSM, EGM2008); skewed by hills in An Giang, Kiên Giang', 'm', Q, SEQ, 'value'),
       ('elev_median_m', 'median DEM elevation', 'm', Q, SEQ, 'value'),
       (r'share_le_(0p5|1p0|2p0)m', 'share of pixels at or below 0.5 / 1 / 2 m', 'share 0–1', Q, SEQ, 'value'),
       (r'centroid_(lat|lon)', 'ERA5 sampling centroid (T04)', 'degrees', Q, SEQ, 'attribute'),
       ('n_paddy_points', 'rice-area points used for the paddy climate version', 'count', Q, SEQ, 'attribute')])
table('price_audit', 'table (flat), primary data', 'shop × week × rice type', ['record_id'],
      [('record_id', 'shop-Wweek-rice_key', '', CAT, NA_, 'key'),
       ('shop', 'anonymised shop code S1–S6 (one per team member)', '', CAT, NA_, 'key'),
       ('shop_province', 'province of the shop, from the address field', '', CAT, NA_, 'attribute'),
       ('in_hcmc', 'shop in TP.HCM (brief scope); S3 Cà Mau and S4 Đồng Nai are outside', '', B, NA_, 'attribute'),
       ('week', 'week 1–4 of 26/10–22/11/2026', '', ORD, SEQ, 'key'),
       ('week_start', 'Monday of the week', 'date', TIME, SEQ, 'attribute'),
       (r'iso_(year|week)', 'ISO year and week: join key to weekly series', '', ORD, SEQ, 'key (join)'),
       ('survey_date', 'date of the shop visit (all in week 4)', 'date', TIME, SEQ, 'attribute'),
       ('rice_key', 'one of six fixed rice types', '', CAT, NA_, 'key'),
       ('rice_type_vi', 'Vietnamese label of rice_key', '', CAT, NA_, 'attribute'),
       ('product_label', 'product or brand as written by the collector', '', TXT, NA_, 'attribute'),
       ('status', 'Có bán và có giá / Cửa hàng không bán / Hết hàng / Không xác định được giá', '', CAT, NA_, 'attribute'),
       ('sale_type', 'Bán rời theo kg or Đóng túi / bao', '', CAT, NA_, 'attribute'),
       ('pack_kg', 'pack size typed in the form (ignored for loose rice)', 'kg', Q, SEQ, 'attribute'),
       ('price_vnd', 'price as entered', 'VND', Q, SEQ, 'value'),
       ('price_vnd_per_kg', 'price per kg (bag price ÷ pack_kg; loose price as is)', 'VND/kg', Q, SEQ, 'value (derived)'),
       (r'collector(_2)?', 'team member who collected the row', '', CAT, NA_, 'attribute'),
       ('entry_source', 'form or typed from a book photo', '', CAT, NA_, 'provenance'),
       ('evidence', 'ảnh sổ / ảnh xác nhận khớp / ảnh xác nhận lệch / người bán cung cấp', '', ORD, SEQ, 'quality'),
       ('photo_check', 'result of the item-level shelf-photo check', '', CAT, NA_, 'quality'),
       ('form_photo_attached', 'a photo link was attached in the form', '', B, NA_, 'quality'),
       ('label_changed', 'product label differs between weeks for this shop × rice type', '', B, NA_, 'quality flag'),
       ('source_file', 'export or manual file the row came from', '', TXT, NA_, 'provenance')])
table('interviews', 'table (flat), primary data', 'interview', ['interview_id'],
      [('interview_id', 'anonymous id INT01…', '', CAT, NA_, 'key'),
       ('role', 'role as stated', '', TXT, NA_, 'attribute'),
       ('role_group', 'Người bán gạo or Người trồng lúa', '', CAT, NA_, 'attribute'),
       ('collector', 'team member who interviewed', '', CAT, NA_, 'attribute'),
       ('interview_date', 'date of the interview', 'date', TIME, SEQ, 'attribute'),
       ('interview_mode', 'in person / phone', '', CAT, NA_, 'attribute'),
       ('interview_time', 'local time of the interview when recorded', 'hh:mm', TXT, NA_, 'attribute'),
       ('n_respondents', 'people behind this record; empty when a group was consolidated (see group_respondents)', 'count', Q, SEQ, 'value'),
       ('respondents_note', 'how a consolidated record was made', '', TXT, NA_, 'provenance'),
       ('respondent_group', 'id of a group whose answers were consolidated into several records', '', CAT, NA_, 'provenance'),
       ('group_respondents', 'number of people in that group (counted once per group)', 'count', Q, SEQ, 'value'),
       ('recall_note', 'caveat on recalled years or events stated by the respondent', '', TXT, NA_, 'quality'),
       (r'consent(_verify|_recording)?', 'consent to take part / to a verification call / to recording', '', CAT, NA_, 'ethics'),
       ('consent_ok', 'consent to take part recorded as Có', '', B, NA_, 'ethics'),
       ('consent_note', 'how and when consent was recorded (e.g. verbal at the interview, recorded retrospectively)', '', CAT, NA_, 'ethics'),
       ('instrument', 'form_T07 (seller/farmer form), seller_6q (6 questions), stakeholder_kit_12q (T02 kit)', '', CAT, NA_, 'attribute'),
       ('entry_source', 'form or typed from the collector\'s notes', '', CAT, NA_, 'provenance'),
       ('source_file', 'export or manual file', '', TXT, NA_, 'provenance'),
       ('n_segments', 'number of answers kept for coding', 'count', Q, SEQ, 'value')])
table('interview_segments', 'table (flat), primary data', 'answer to one question', ['segment_id'],
      [('segment_id', 'INTxx-nn', '', CAT, NA_, 'key'),
       ('interview_id', 'interview the answer belongs to', '', CAT, NA_, 'key (join)'),
       ('instrument', 'questionnaire used', '', CAT, NA_, 'attribute'),
       ('question_key', 'question code in the instrument', '', CAT, NA_, 'attribute'),
       ('answer_text', 'answer as recorded by the collector (notes, not a transcript)', '', TXT, NA_, 'value')])
table('collector_share', 'table (flat), derived', 'team member', ['collector'],
      [('collector', 'team member', '', CAT, NA_, 'key'),
       ('price_rows', 'priced rows collected', 'count', Q, SEQ, 'value'),
       ('interviews', 'interviews conducted', 'count', Q, SEQ, 'value'),
       (r'(price|interview)_share_pct', 'share of all priced rows / interviews', '%', Q, SEQ, 'value')])
EVENT_GENERIC = [
    ('event_id', 'year_province_hazard identifier', '', CAT, NA_, 'key'),
    ('year', 'dry-season ending year', 'year', TIME, SEQ, 'key'),
    ('province_old', 'old province (13)', '', CAT, NA_, 'key'),
    (r'event_type(_label)?', 'hazard: drought, salinity, flood (label = English display)', '', CAT, NA_, 'key'),
    (r'event_status|absence_scope', 'documented, or the scope of a negative/context statement (T05 card §6)', '', CAT, NA_, 'attribute'),
    (r'(widespread_|severe_)?event_present', '1 = occurrence documented; 0 = scoped negative', '', B, NA_, 'attribute'),
    (r'verification|severity_verification|verification_note', 'corroboration level (verified = ≥2 independent sources)', '', CAT, NA_, 'quality'),
    ('independent_source_count', 'independent source streams', 'count', Q, SEQ, 'quality'),
    ('rice_damage_ha', 'rice area damaged/affected as reported; metrics differ between rows, never add across rows', 'ha', Q, SEQ, 'value'),
    (r'rice_damage_(metric|scope|qualifier|observation_id)', 'definition, scope, exactness and observation id of rice_damage_ha (T05 card §4)', '', CAT, NA_, 'attribute'),
    ('rice_area_damage_share_pct', 'share of rice area damaged or lost, source denominator, 0–100 (not yield loss)', '%', Q, SEQ, 'value'),
    ('rice_area_total_loss_ha', 'rice area completely lost', 'ha', Q, SEQ, 'value'),
    (r'rice_area_(damage_share_pct|total_loss_ha)_(observation_id|scope)', 'observation id and scope of the value above', '', CAT, NA_, 'attribute'),
    ('salinity_intrusion_km', 'salinity-front distance inland on the named river', 'km', Q, SEQ, 'value'),
    ('salinity_threshold_g_l', 'salinity threshold that defines the front (1 and 4 g/L are not interchangeable)', 'g/L', Q, SEQ, 'attribute'),
    (r'river|intrusion_(observation_id|qualifier|scope|measure_type)', 'river and definition of the intrusion distance', '', CAT, NA_, 'attribute'),
    ('emergency_declared', '1 = matching emergency-declaration evidence; blank = none found (not absence)', '', B, NA_, 'attribute'),
    ('emergency_source_id', 'source of the declaration evidence', '', CAT, NA_, 'provenance'),
    (r'impact_group_id|impact_value_role', 'shared impact group; primary row holds the value once', '', CAT, NA_, 'attribute'),
    (r'source_[12](_url|_locator)?|accessed_date|notes', 'source ids, URLs, page locators, access date, notes', '', TXT, NA_, 'provenance'),
]
table('events', 'table (flat)', 'year × old province × hazard', ['event_id'], EVENT_GENERIC)
table('event_observations', 'table (flat)', 'one quantitative statement in one source', ['observation_id'],
      [('observation_id', 'observation identifier', '', CAT, NA_, 'key'),
       ('year', 'year the statement refers to', 'year', TIME, SEQ, 'attribute'),
       ('province_old', 'old province, or REGION for river-system values (not a province)', '', CAT, NA_, 'attribute'),
       (r'metric|qualifier|scope|river', 'what was measured, how exact, over what scope, on which river', '', CAT, NA_, 'attribute'),
       ('salinity_threshold_g_l', 'salinity threshold of a distance value', 'g/L', Q, SEQ, 'attribute'),
       ('value', 'reported value', 'see unit', Q, SEQ, 'value'),
       ('unit', 'ha, km, percent (0–100) or g/L', '', CAT, NA_, 'attribute'),
       (r'source_(id|url|date)|locator|accessed_date|notes', 'provenance', '', TXT, NA_, 'provenance')])
table('event_sources', 'table (flat)', 'one source document', ['source_id'],
      [('source_id', 'source identifier S01…', '', CAT, NA_, 'key'),
       (r'title|organisation|published_date|url|locator|evidence_origin|accessed_date|access_status|licence|notes',
        'bibliographic and access details, licence status', '', TXT, NA_, 'provenance')])

# T03 tables (rebuilt in section 2)
UNIT = ('unit_name', 'province, region total (Đồng bằng sông Cửu Long) or CẢ NƯỚC, normalised label', '', CAT, NA_, 'key')
table('gso_rice_long', 'table (flat), long format', 'GSO unit × season (incl. Cả năm) × year, 1995–2025',
      ['unit_name', 'season_code', 'year'],
      [UNIT, ('unit_type', 'country / region / province', '', ORD, SEQ, 'key (level)')] + GSO_SPEC[1:4] +
      [('season_code', 'CA_NAM (annual), DONG_XUAN, HE_THU_THU_DONG, MUA', '', ORD, 'cyclic', 'key')] + GSO_SPEC[5:6] +
      [GSO_SPEC[7], ('year_label', 'year label as published ("Sơ bộ 2025")', '', CAT, NA_, 'attribute')] +
      [x for x in GSO_SPEC if x[0] in ('is_preliminary', 'area_ha', 'production_t', 'yield_t_ha', 'yield_t_ha_calc',
                                        'flag_yield_mismatch', 'boundary_note', 'value_status')] +
      [('area_kha', 'planted area as published', 'nghìn ha', Q, SEQ, 'value (audit)'),
       ('production_kt', 'production as published', 'nghìn tấn', Q, SEQ, 'value (audit)'),
       ('yield_qha', 'yield as published', 'tạ/ha', Q, SEQ, 'value (audit)'),
       ('source_tables', 'GSO PX-Web tables used (area / yield / production)', '', TXT, NA_, 'provenance')])
table('socio_context', 'table (flat), long format', 'GSO unit × year (years differ by indicator)', ['unit_name', 'year'],
      [UNIT, GSO_SPEC[7], GSO_SPEC[8],
       ('income_pc_month_kvnd', 'average income per person per month, current prices (V14.28)', 'nghìn VND', Q, SEQ, 'value'),
       ('income_agri_pc_month_kvnd', 'of which from agriculture, forestry, fishery', 'nghìn VND', Q, SEQ, 'value'),
       ('agri_income_share', 'income_agri_pc_month_kvnd ÷ income_pc_month_kvnd', 'share 0–1', Q, SEQ, 'value (derived)'),
       ('poor_household_rate_pct', 'poor-household rate (V14.47), standard in poverty_standard', '%', Q, SEQ, 'value'),
       ('poverty_standard', 'national poverty standard that applies to the year', '', CAT, NA_, 'attribute'),
       ('population_k', 'average population (V02.03-07)', 'nghìn người', Q, SEQ, 'value'),
       ('rural_population_k', 'rural population', 'nghìn người', Q, SEQ, 'value'),
       ('rural_share', 'rural_population_k ÷ population_k', 'share 0–1', Q, SEQ, 'value (derived)'),
       ('land_area_km2', 'land area (V02.01)', 'km²', Q, SEQ, 'value'),
       ('density_per_km2', 'population density (V02.01)', 'người/km²', Q, SEQ, 'value')])
table('crosswalk_2025', 'table (flat), lookup', 'old province', ['province_old'],
      GSO_SPEC[:4] + [('note', '"partial" for Long An → Tây Ninh (old Tây Ninh not in the data)', '', TXT, NA_, 'attribute'),
                      ('legal_basis', 'resolutions defining provinces and regions', '', TXT, NA_, 'provenance')])
table('gso_rice_new2025', 'table (flat), long format', 'province after 2025 × season × year (sum of old provinces)',
      ['province_new_2025', 'season_code', 'year'],
      [GSO_SPEC[1], GSO_SPEC[2], ('season_code', 'CA_NAM, DONG_XUAN, HE_THU_THU_DONG, MUA', '', ORD, 'cyclic', 'key'),
       GSO_SPEC[5], GSO_SPEC[7], GSO_SPEC[8], GSO_SPEC[9], GSO_SPEC[10],
       ('yield_t_ha', 'Σ production ÷ Σ area of the old provinces', 't/ha', Q, SEQ, 'value (derived)'),
       ('n_old_provinces', 'old provinces with data in the sum', 'count', Q, SEQ, 'quality'),
       ('old_provinces', 'names of the old provinces summed', '', TXT, NA_, 'provenance'),
       ('coverage_note', '"partial" when part of the new province is outside the data (Tây Ninh)', '', TXT, NA_, 'quality flag')])
table('faostat_rice_long', 'table (flat), long format', 'country × element × year, 1961–2024', ['area_code', 'element', 'year'],
      [('country', 'FAOSTAT country name', '', CAT, NA_, 'attribute'), ('area_code', 'FAOSTAT area code', '', CAT, NA_, 'key'),
       ('item', 'Rice (item 27, paddy)', '', CAT, NA_, 'attribute'),
       ('element', 'Area harvested, Yield, Production', '', CAT, NA_, 'key'),
       ('unit', 'ha, kg/ha or t, by element', '', CAT, NA_, 'attribute'), GSO_SPEC[7],
       ('value', 'value in `unit`', 'see unit', Q, SEQ, 'value'),
       ('flag', 'FAOSTAT flag (A = official figure)', '', CAT, NA_, 'quality'),
       ('note', 'FAOSTAT note', '', TXT, NA_, 'provenance')])
table('gso_vs_faostat_check', 'table (flat)', 'year (national totals)', ['year'],
      [GSO_SPEC[7], (r'gso_(area_ha|production_t|yield_t_ha)', 'GSO national total', 'ha / t / t/ha', Q, SEQ, 'value'),
       (r'fao_(area_harvested_ha|production_t|yield_t_ha)', 'FAOSTAT Viet Nam value (harvested area)', 'ha / t / t/ha', Q, SEQ, 'value'),
       ('fao_flag_production', 'FAOSTAT flag of production', '', CAT, NA_, 'quality'),
       (r'diff_(area|production|yield)_pct', '(FAO − GSO) ÷ GSO', '%', Q, DIV, 'value (check)')])
table('gso_season_sum_check', 'table (flat)', 'GSO unit × year', ['unit_name', 'year'],
      [UNIT, GSO_SPEC[7], ('area_ha', 'Cả năm area', 'ha', Q, SEQ, 'value'), ('production_t', 'Cả năm production', 't', Q, SEQ, 'value'),
       (r'(area_ha|production_t)_seasons', 'sum of ĐX + HT+TĐ + Mùa', 'ha / t', Q, SEQ, 'value'),
       (r'(area_ha|production_t)_diff_pct', '(seasons − Cả năm) ÷ Cả năm', '%', Q, DIV, 'value (check)'),
       ('flag', 'True if any difference > 1%', '', B, NA_, 'quality flag')])
table('gso_region_sum_check', 'table (flat)', 'season × year', ['season_code', 'year'],
      [('season_code', 'CA_NAM, DONG_XUAN, HE_THU_THU_DONG, MUA', '', ORD, 'cyclic', 'key'), GSO_SPEC[7],
       ('area_ha', 'ĐBSCL row area', 'ha', Q, SEQ, 'value'), ('production_t', 'ĐBSCL row production', 't', Q, SEQ, 'value'),
       (r'(area_ha|production_t)_13prov', 'sum of the 13 provinces', 'ha / t', Q, SEQ, 'value'),
       (r'(area_ha|production_t)_diff_pct', '(13 provinces − ĐBSCL row) ÷ ĐBSCL row', '%', Q, DIV, 'value (check)'),
       ('flag', 'True if any difference > 0.5%', '', B, NA_, 'quality flag')])
ALL_TABLES = {**{k[:-4]: v for k, v in t03_out.items()}, **{k[:-4]: v for k, v in OUT.items()}}
assert set(ALL_TABLES) == set(T), set(ALL_TABLES) ^ set(T)

def spec_for(tname, col):
    for pat, *rest in T[tname]['cols']:
        if re.fullmatch(pat, col):
            return rest
    return None

undoc = {t: [c for c in ALL_TABLES[t].columns if spec_for(t, c) is None] for t in T}
undoc = {t: c for t, c in undoc.items() if c}
assert not undoc, f'undocumented columns: {undoc}'

lines = ['# Data dictionary and data abstraction · P12 Salt and Rice', '',
         'Generated by `notebooks/01_data.ipynb` (section 10); do not edit by hand. Covers every table in `data/clean/`. '
         'Source-level notes (origin, licence, known issues) are in `data_cards.md`.', '',
         'Attribute types follow Munzner: categorical, ordinal, quantitative; direction for ordered attributes: sequential, '
         'diverging (meaningful zero), cyclic. Role: key (identifies the item) or value (measured).', '']
for t, s in T.items():
    df = ALL_TABLES[t]
    lines += [f'## `{t}.csv`', '', f'- Dataset type: {s["type"]}', f'- Item (grain): {s["grain"]}',
              f'- Keys: {", ".join(s["keys"])}', f'- Size at last run: {len(df):,} rows × {df.shape[1]} columns', '',
              '| Column | Meaning | Unit | Attribute type | Direction | Role | Missing % |', '|---|---|---|---|---|---|---|']
    for c in df.columns:
        meaning, unit, attr, direc, role = spec_for(t, c)
        lines.append(f'| `{c}` | {meaning} | {unit} | {attr} | {direc} | {role} | {100 * df[c].isna().mean():.0f} |')
    lines.append('')
(DATA / 'data_dictionary.md').write_text('\n'.join(lines), encoding='utf-8')
print('data_dictionary.md:', len(T), 'tables,', sum(len(ALL_TABLES[t].columns) for t in T), 'columns documented')
""")

md(r"""
## 11 · Data cards (merged)

`data_cards.md` = the per-source cards written by each task lead (in `data/task_parts/`) plus the T06 review addendum. Edit the part files, not the merged file.
""")

code(r"""
CARD_PARTS = ['data_cards_T03.md', 'T04_era5_openmeteo.md', 'T04_glofas_openmeteo.md', 'T04_oni_noaa.md',
              'T04_dem_lowland.md', 'T04_cckp_context.md', 'data_card_events.md', 'T06_card_addendum.md']
missing = [p for p in CARD_PARTS if not (PARTS / p).exists()]
assert not missing, f'missing card parts: {missing}'
head = ['# Data cards · P12 Salt and Rice', '',
        'Merged by `notebooks/01_data.ipynb`; edit the files in `data/task_parts/`. Order: GSO/NSO and FAOSTAT (T03), '
        'ERA5, GloFAS, ONI, DEM, CCKP (T04), drought–salinity events (T05), T06 review addendum (licences, cross-source issues, '
        'sources tried and not used).', '']
body = []
for p in CARD_PARTS:
    body += ['', '---', '', f'<!-- part: {p} -->', '', (PARTS / p).read_text(encoding='utf-8').strip(), '']
(DATA / 'data_cards.md').write_text('\n'.join(head + body), encoding='utf-8')
print('data_cards.md parts:', len(CARD_PARTS))
""")

code(r"""
# Summary for the team log
print(f"master_long: {len(master):,} rows; with GSO data: {int(master.has_data.sum()):,}; "
      f"small-area rows: {int(master.flag_small_area.sum())}; event-documented province-years: {int(event_panel.ev_documented.sum())}")
print(f"cleaning_log.csv: {len(cleaning_log)} steps ({(cleaning_log.task == 'T03').sum()} T03, {(cleaning_log.task == 'T06').sum()} T06)")
err = [r for r in QA_ROWS if r['severity'] == 'error']; wrn = [r for r in QA_ROWS if r['severity'] == 'warning']
print(f"QA checks passed: {sum(r['passed'] for r in err)}/{len(err)}; warnings open: {sum(not r['passed'] for r in wrn)}/{len(wrn)}")
""")


def main():
    base = Path(sys.argv[1])
    nb = nbf.v4.new_notebook()
    nb.cells = CELLS
    nb.metadata = {"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
                   "language_info": {"name": "python"}, "colab": {"provenance": []}}
    out = base / "notebooks" / "01_data.ipynb"
    nbf.write(nb, out)
    print("wrote", out, len(CELLS), "cells")


if __name__ == "__main__":
    main()
