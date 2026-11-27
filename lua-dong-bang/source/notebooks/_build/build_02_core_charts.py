"""Builds notebooks/02_core_charts.ipynb (M4: T12 part A; T13 part B placeholder).
Run: python build_02_core_charts.py <Final Project folder>"""
import sys
from pathlib import Path

import nbformat as nbf

CELLS = []


def md(s):
    CELLS.append(nbf.v4.new_markdown_cell(s.strip("\n")))


def code(s):
    CELLS.append(nbf.v4.new_code_cell(s.strip("\n")))


md(r"""
# P12 Salt and Rice · 02_core_charts

| Item | Content |
|---|---|
| Module | M4 Answer with core charts. Part A = T12 (V.Minh): C01, C02, C03, C05, C06. Part B = T13 (Thắng): C16, C17, C18. Part C = T09 (Thắng, Thư): coding, kappa, C22 joint display |
| Inputs | `data/clean/master_long.csv`, `data/clean/gso_rice_long.csv`, `data/clean/province_dim.csv` (written by `01_data.ipynb`); `notebooks/house_style.py` |
| Outputs | `report/figures/C01…C06, C16, C17, (C18), C22, T09_theme_matrix` (PNG + PDF); `evidence/field_interviews/coding/` kappa_report, code_matrix_used, joint_display_table |
| Replaces | the 18/11 Colab draft (`_working/02_core_charts_VMinh_18-11.ipynb`): it merged a second climate file on season codes so only Mùa matched (C06), plotted SPEI instead of yield anomalies (C05) and rainfall (C06), drew every event year of any province on every panel (C01), and used start/end windows that include the preliminary 2025 values and the Cần Thơ/Hậu Giang boundary break (C02, C03) |
| AI use | Code drafted with an AI assistant (Claude) on 19/11/2026 at Đ.Minh's request; record it in the AI log. For each chart the **task** is copied from the T02 matrix. The team writes *why this idiom fits* and the **action title** (brief M4), using the numbers each cell prints. |

**Run:** Runtime > Restart and run all. Sketches for these charts: `evidence/sketches_storyboard/T12/`.
""")

code(r"""
# Setup: find the Final Project folder (Colab: mount Drive; elsewhere: P12_BASE or the current folder and its parents)
import os, sys, glob, warnings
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
DATA, CLEAN, NB, FIG = BASE / 'data', BASE / 'data' / 'clean', BASE / 'notebooks', BASE / 'report' / 'figures'
FIG.mkdir(parents=True, exist_ok=True)

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

sys.path.insert(0, str(NB))
import house_style as hs
hs.use_house_style()
warnings.filterwarnings('ignore', category=FutureWarning)
SEED = 2026
print('BASE =', BASE)
""")

md(r"""
## M3 evidence · house style v3 under colour-vision deficiency and greyscale

`house_style.py` (v3, 25/11/2026) replaces the pastel v1 palette, whose season colours sat above the lightness band (OKLCH L ≈ 0.8, below 3:1 on white) and whose pink "event" colour was also the "gain" end of the old anomaly scale. The figure below is the required evidence: each colour set simulated for deuteranopia, protanopia and tritanopia (Machado, Oliveira & Fernandes 2009, severity 1.0) and in greyscale.
""")

code(r"""
fig = hs.palette_evidence(FIG / 'C00_house_style_cvd'); plt.show()
""")

code(r"""
m = pd.read_csv(CLEAN / 'master_long.csv')
g = pd.read_csv(CLEAN / 'gso_rice_long.csv')
pdim = pd.read_csv(CLEAN / 'province_dim.csv').set_index('province_old')
for df in (m, g):
    df['is_preliminary'] = df['is_preliminary'].astype(bool)
m['flag_small_area'] = m['flag_small_area'].astype(bool)
COAST = pdim['coastal'].astype(bool)
# Panel order: coastal provinces north to south, then inland north to south (centroid latitude)
ORDER = (pdim.assign(c=~COAST).sort_values(['c', 'centroid_lat'], ascending=[True, False]).index.tolist())
BOUNDARY = ['Cần Thơ', 'Hậu Giang']   # one unit until 2003 (boundary_note): plotted from 2004
SRC = 'Source: GSO (NSO) via 01_data (T06); event flags from the T05 dossier. 2025 = preliminary.'


def usable(d, small=True):
    d = d[~(d.province_old.isin(BOUNDARY) & (d.year < 2004))]
    return d[~d.flag_small_area] if small else d


print('Panel order:', ORDER)
""")

# ---------------- C01
md(r"""
## C01 · Yield lines by province with documented event years

**Task (T02):** Discover yield trends by province and season, with documented event years marked.
**Idiom:** line chart, small multiples (13 panels, shared y axis). Đông xuân is the main line because the documented drought/salinity events hit the dry season; HT+TĐ is a grey context line. A brick-red dot marks a year with `ev_documented = 1` *for that province* (no dot ≠ no event, L11). Hollow points = preliminary 2025. Cần Thơ and Hậu Giang start in 2004.

*Why this idiom fits · Action title:* **team to write (T12).**
""")

code(r"""
dx = usable(m[m.season_code == 'DONG_XUAN'], small=False)
ht = usable(m[m.season_code == 'HE_THU_THU_DONG'], small=False)
fig, axs = plt.subplots(5, 3, figsize=(12, 14), sharex=True, sharey=True)
for ax, p in zip(axs.flat, ORDER):
    for d, colour, ls, lw in [(ht, '#B9B9B9', '--', 1.4), (dx, hs.HOUSE['text'], '-', 1.9)]:
        s = d[d.province_old == p].sort_values('year')
        fin = s[~s.is_preliminary]
        ax.plot(fin.year, fin.yield_t_ha, color=colour, ls=ls, lw=lw)
        pre = s[s.is_preliminary]
        ax.scatter(pre.year, pre.yield_t_ha, facecolor='white', edgecolor=colour, s=22, zorder=3)
    ev = dx[(dx.province_old == p) & (dx.ev_documented == 1)]
    ax.scatter(ev.year, ev.yield_t_ha, color=hs.HOUSE['event'], edgecolor=hs.HOUSE['text'], lw=.6, s=36, zorder=4)
    small = dx[(dx.province_old == p) & dx.flag_small_area]
    ax.scatter(small.year, small.yield_t_ha, marker='x', color='#7A7A7A', s=18, zorder=4)
    ax.set_title(f"{p}{' · coastal' if COAST[p] else ''}", fontsize=10.5, loc='left', pad=4)
    hs.finish_axes(ax, 'y')
for ax in axs.flat[len(ORDER):]:
    ax.axis('off')
leg = [Line2D([], [], color=hs.HOUSE['text'], lw=1.9, label='Đông xuân'),
       Line2D([], [], color='#B9B9B9', lw=1.4, ls='--', label='Hè thu + Thu đông'),
       Line2D([], [], marker='o', ls='', color=hs.HOUSE['event'], markeredgecolor=hs.HOUSE['text'], label='documented drought/salinity year (ĐX)'),
       Line2D([], [], marker='x', ls='', color='#7A7A7A', label='ĐX area < 5,000 ha'),
       Line2D([], [], marker='o', ls='', markerfacecolor='white', markeredgecolor=hs.HOUSE['text'], label='2025 preliminary')]
axs.flat[-1].legend(handles=leg, loc='center', fontsize=9)
fig.supylabel('Yield (t/ha)'); fig.suptitle('C01 · Rice yield by province, 1995–2025 (Đông xuân and Hè thu + Thu đông)', x=.01, ha='left', fontsize=14, fontweight='bold')
fig.text(.01, -.005, SRC, fontsize=8)
fig.tight_layout(); hs.export_figure(fig, FIG / 'C01_yield_lines'); plt.show()

# Numbers for the action title
fx = dx[~dx.is_preliminary & dx.year.isin([2015, 2016, 2019, 2020])].pivot_table(index='province_old', columns='year', values='yield_t_ha')
fx['chg_2016_%'] = 100 * (fx[2016] / fx[2015] - 1); fx['chg_2020_%'] = 100 * (fx[2020] / fx[2019] - 1)
print(fx[['chg_2016_%', 'chg_2020_%']].round(1).sort_values('chg_2016_%').to_string())
""")

# ---------------- C02
md(r"""
## C02 · Yield at the start and end of the period

**Task (T02):** Compare yield at the start and end of the period across provinces.
**Idiom:** dumbbell plot. Annual (Cả năm) yield = production / area, mean of 2004–2006 vs mean of 2022–2024: the common period after the 2004 Cần Thơ/Hậu Giang split, ending before the preliminary 2025 values. Sorted by the change.

*Why this idiom fits · Action title:* **team to write (T12).**
""")

code(r"""
ca = g[(g.unit_type == 'province') & (g.season_code == 'CA_NAM') & ~g.is_preliminary]
w0, w1 = [2004, 2005, 2006], [2022, 2023, 2024]
win = lambda ys: ca[ca.year.isin(ys)].groupby('unit_name')[['production_t', 'area_ha']].sum().pipe(lambda t: t.production_t / t.area_ha)
db = pd.DataFrame({'start': win(w0), 'end': win(w1)}).dropna()
db['change'] = db.end - db.start
db = db.sort_values('change')
fig, ax = plt.subplots(figsize=(9, 6))
for i, (p, r) in enumerate(db.iterrows()):
    ax.plot([r.start, r.end], [i, i], color=hs.HOUSE['context'], lw=3, zorder=1)
    ax.scatter(r.start, i, color='white', edgecolor=hs.HOUSE['text'], s=55, zorder=2)
    ax.scatter(r.end, i, color=hs.HOUSE['text'], s=55, zorder=3)
    ax.annotate(f'{r.change:+.2f}', (max(r.start, r.end), i), xytext=(8, 0), textcoords='offset points', va='center', fontsize=9)
ax.set_yticks(range(len(db)), [f"{p}{' ▲' if COAST[p] else ''}" for p in db.index])
ax.set_xlabel('Annual yield (t/ha)')
ax.legend(handles=[Line2D([], [], marker='o', ls='', markerfacecolor='white', markeredgecolor=hs.HOUSE['text'], label='2004–2006'),
                   Line2D([], [], marker='o', ls='', color=hs.HOUSE['text'], label='2022–2024')],
          loc='lower left', bbox_to_anchor=(0, 1.0), ncol=2, frameon=False, borderaxespad=0.2)
hs.finish_axes(ax, 'x')
ax.set_title('C02 · Annual rice yield, 2004–2006 vs 2022–2024, by province (▲ = coastal)', fontsize=13, loc='left', pad=30, fontweight='bold')
fig.text(.01, -.02, SRC + ' Yield = Σ production / Σ area over the three years.', fontsize=8)
hs.export_figure(fig, FIG / 'C02_dumbbell'); plt.show()
print(db.round(2).to_string())
""")

# ---------------- C03
md(r"""
## C03 · Production change split into area and yield

**Task (T02):** Decompose production change into area and yield contributions by province and season.
**Idiom:** diverging stacked bar (Δln P = Δln A + Δln Y, exact in logs), 2004–2006 vs 2022–2024. Two panels: annual total and Đông xuân. HT+TĐ and Mùa are **not** decomposed by season because GSO moved area from Mùa to HT+TĐ in 2015 in Trà Vinh and Bạc Liêu (L21, README rule 7).

*Why this idiom fits · Action title:* **team to write (T12).**
""")

code(r"""
def decomp(df, unit_col):
    a = df[df.year.isin(w0)].groupby(unit_col)[['production_t', 'area_ha']].mean()
    b = df[df.year.isin(w1)].groupby(unit_col)[['production_t', 'area_ha']].mean()
    out = pd.DataFrame({'dlnP': np.log(b.production_t / a.production_t), 'dlnA': np.log(b.area_ha / a.area_ha)})
    out['dlnY'] = out.dlnP - out.dlnA
    return out

dec_ca = decomp(ca, 'unit_name')
dec_dx = decomp(m[(m.season_code == 'DONG_XUAN') & ~m.is_preliminary], 'province_old')
order = dec_ca.sort_values('dlnP').index
fig, axs = plt.subplots(1, 2, figsize=(12, 6), sharey=True)
CLIP = 1.6   # ĐX panel only: two provinces start or end from a near-zero ĐX area, so their bars are clipped and labelled
for ax, (label, dd) in zip(axs, [('Annual total (Cả năm)', dec_ca), ('Đông xuân (bars clipped at ±1.6, true values printed)', dec_dx)]):
    dd = dd.reindex(order)
    true = dd.copy()
    if label.startswith('Đông'):
        dd = dd.clip(-CLIP, CLIP)
        for i, (p_, r_) in enumerate(true.iterrows()):
            if (r_.abs() > CLIP).any():
                ax.text(-0.05 if r_.dlnP > 0 else 0.05, i, f'true ΔlnP {r_.dlnP:+.2f} (area {r_.dlnA:+.2f}) ▸' if r_.dlnP > 0 else f'◂ true ΔlnP {r_.dlnP:+.2f} (area {r_.dlnA:+.2f})',
                        ha='right' if r_.dlnP > 0 else 'left', va='center', fontsize=8, fontweight='bold', zorder=5,
                        bbox=dict(boxstyle='round,pad=0.2', fc='white', ec='none', alpha=.9))
        ax.set_xlim(-CLIP - .1, CLIP + .1)
    y = np.arange(len(dd))
    for comp, colour, hatch in [('dlnA', hs.PALETTE['Butter'], ''), ('dlnY', hs.PALETTE['Sky'], '')]:
        v = dd[comp].to_numpy()
        pos, neg = np.where(v > 0, v, 0), np.where(v < 0, v, 0)
        if comp == 'dlnA':
            ax.barh(y, pos, color=colour, edgecolor=hs.HOUSE['text'], lw=.4); ax.barh(y, neg, color=colour, edgecolor=hs.HOUSE['text'], lw=.4, hatch='///')
            baseA_pos, baseA_neg = pos, neg
        else:
            ax.barh(y, pos, left=baseA_pos, color=colour, edgecolor=hs.HOUSE['text'], lw=.4)
            ax.barh(y, neg, left=baseA_neg, color=colour, edgecolor=hs.HOUSE['text'], lw=.4, hatch='///')
    ax.scatter(dd.dlnP, y, marker='D', color=hs.HOUSE['text'], s=28, zorder=3)
    ax.axvline(0, color=hs.HOUSE['text'], lw=1)
    ax.set_title(label, fontsize=12); ax.set_xlabel('Log change 2004–06 → 2022–24'); hs.finish_axes(ax, 'x')
axs[0].set_yticks(range(len(order)), [f"{p}{' ▲' if COAST[p] else ''}" for p in order])
axs[1].legend(handles=[plt.Rectangle((0, 0), 1, 1, color=hs.PALETTE['Butter'], ec=hs.HOUSE['text'], lw=.4, label='area (Δln A)'),
                       plt.Rectangle((0, 0), 1, 1, color=hs.PALETTE['Sky'], ec=hs.HOUSE['text'], lw=.4, label='yield (Δln Y)'),
                       Line2D([], [], marker='D', ls='', color=hs.HOUSE['text'], label='production (Δln P)')],
               loc='upper right', bbox_to_anchor=(1, -0.13), ncol=3, fontsize=9, frameon=False)
fig.suptitle('C03 · Change in rice production split into area and yield, 2004–2006 to 2022–2024 (hatched = negative)', x=.01, ha='left', fontsize=13, fontweight='bold')
fig.text(.01, -.02, SRC + ' ▲ = coastal. A log change of 0.10 ≈ +10.5%.', fontsize=8)
fig.tight_layout(); hs.export_figure(fig, FIG / 'C03_decomposition'); plt.show()
print(pd.concat({'annual': dec_ca, 'DX': dec_dx}, axis=1).round(3).to_string())
""")

# ---------------- C05
md(r"""
## C05 · Delta-wide yield anomaly by year

**Task (T02):** Locate years with delta-wide negative yield anomalies.
**Idiom:** diverging bar chart, zero-centred, negative bars hatched (not colour alone). Value = area-weighted mean of the province ĐX yield anomalies (% of each province's trend, from 01_data), 1995–2024, small-area rows excluded. A pink marker above a bar = at least 3 provinces have a documented event that year.

*Why this idiom fits · Action title:* **team to write (T12).**
""")

code(r"""
d5 = usable(m[(m.season_code == 'DONG_XUAN') & ~m.is_preliminary & m.yield_anom_pct.notna()])
yr = d5.groupby('year')[['yield_anom_pct', 'area_ha', 'ev_documented']].apply(
    lambda t: pd.Series({'anom': np.average(t.yield_anom_pct, weights=t.area_ha), 'n_event_prov': int(t.ev_documented.sum()), 'n_prov': len(t)}))
lim = np.ceil(yr.anom.abs().max() + 1)
norm = hs.anomaly_norm(lim)
fig, ax = plt.subplots(figsize=(12, 4.8))
ax.bar(yr.index, yr.anom, color=[hs.DIVERGING(norm(v)) for v in yr.anom], edgecolor=hs.HOUSE['text'], lw=.5,
       hatch=['///' if v < 0 else '' for v in yr.anom])
ev_years = yr[yr.n_event_prov >= 3].index
ax.scatter(ev_years, [lim * .92] * len(ev_years), marker='v', color=hs.HOUSE['event'], edgecolor=hs.HOUSE['text'], s=60, zorder=3)
for y_ in ev_years:
    ax.annotate(f'{int(yr.loc[y_, "n_event_prov"])}', (y_, lim * .92), xytext=(0, 7), textcoords='offset points', ha='center', fontsize=8)
for y_, v in yr.anom.items():
    if abs(v) >= 3:
        ax.annotate(f'{v:+.1f}', (y_, v), xytext=(0, 3 if v > 0 else -11), textcoords='offset points', ha='center', fontsize=8)
ax.axhline(0, color=hs.HOUSE['text'], lw=1); ax.set_ylim(-lim, lim)
ax.set_ylabel('ĐX yield anomaly (% of trend)'); ax.set_xticks(range(1995, 2025, 5)); hs.finish_axes(ax, 'y')
ax.set_title('C05 · Delta-wide Đông xuân yield anomaly by year, 1995–2024\n(area-weighted; ▼ = documented events in ≥ 3 provinces, number above)', fontsize=13, loc='left', pad=22, fontweight='bold')
fig.text(.01, -.03, SRC + ' Anomaly = 100 × (yield − trend) / trend, trend with the 2015 level shift (L21). Rows with ĐX area < 5,000 ha excluded.', fontsize=8)
hs.export_figure(fig, FIG / 'C05_anomaly_bars'); plt.show()
print(yr.sort_values('anom').head(8).round(2).to_string())
""")

# ---------------- C06
md(r"""
## C06 · Rainfall anomaly against yield change

**Task (T02):** Correlate seasonal rainfall and SPEI anomalies with yield change.
**Idiom:** scatter plot with a fitted line and a 95% confidence band. x = seasonal rainfall anomaly (% of the 1991–2020 mean for that season window); y = yield anomaly (% of trend) — the deviation from trend is used as "yield change" so that the trend itself does not create a correlation. One point = one province-year, 1995–2024. The band comes from a bootstrap that resamples whole years (common shocks, see 03_structure Part B). SPEI is in 03_structure (T16).

*Why this idiom fits · Action title:* **team to write (T12).**
""")

code(r"""
rng = np.random.default_rng(SEED)
fig, axs = plt.subplots(1, 2, figsize=(12, 5.2), sharey=False)
stats6 = {}
for ax, (code_, label) in zip(axs, [('DONG_XUAN', 'Đông xuân'), ('HE_THU_THU_DONG', 'Hè thu + Thu đông')]):
    d = usable(m[(m.season_code == code_) & ~m.is_preliminary & m.yield_anom_pct.notna() & m.precip_anom_pct.notna() & (m.year <= 2024)])
    x, y = d.precip_anom_pct.to_numpy(), d.yield_anom_pct.to_numpy()
    for c, mk in [(True, '^'), (False, 'o')]:
        sel = d.province_old.map(COAST).to_numpy() == c
        ax.scatter(x[sel], y[sel], marker=mk, s=18, alpha=.55, color=hs.SEASON_COLORS['HT' if code_ != 'DONG_XUAN' else 'ĐX'],
                   edgecolor=hs.HOUSE['text'], lw=.3, label='coastal' if c else 'inland')
    xs = np.linspace(np.percentile(x, 1), np.percentile(x, 99), 50)
    b = np.polyfit(x, y, 1)
    years = d.year.to_numpy(); uy = np.unique(years)
    boots = []
    for _ in range(2000):
        pick = rng.choice(uy, len(uy))
        idx = np.concatenate([np.flatnonzero(years == v) for v in pick])
        boots.append(np.polyval(np.polyfit(x[idx], y[idx], 1), xs))
    lo, hi = np.percentile(boots, [2.5, 97.5], axis=0)
    ax.fill_between(xs, lo, hi, color=hs.HOUSE['grid'], zorder=0)
    ax.plot(xs, np.polyval(b, xs), color=hs.HOUSE['text'], lw=2)
    r = np.corrcoef(x, y)[0, 1]
    slope_ci = np.percentile([np.polyfit(x[idx], y[idx], 1)[0] for idx in
                              [np.concatenate([np.flatnonzero(years == v) for v in rng.choice(uy, len(uy))]) for _ in range(1000)]], [2.5, 97.5])
    stats6[label] = dict(n=len(d), r=r, slope_per_10pct=10 * b[0], slope_ci_low=10 * slope_ci[0], slope_ci_high=10 * slope_ci[1])
    lab = d[d.yield_anom_pct < -40].sort_values(['yield_anom_pct', 'precip_anom_pct'])
    prev_y, flip = None, 1
    for _, row in lab.iterrows():
        close = prev_y is not None and abs(row.yield_anom_pct - prev_y) < 6
        flip = -flip if close else 1
        ax.annotate(f'{row.province_old} {row.year}', (row.precip_anom_pct, row.yield_anom_pct), xytext=(8, 9 * flip if close or flip < 0 else 0),
                    textcoords='offset points', fontsize=8, va='center', ha='left')
        prev_y = row.yield_anom_pct
    if y.min() < -40: ax.set_ylim(y.min() - 8, None)
    ax.axhline(0, color=hs.HOUSE['text'], lw=.8); ax.axvline(0, color=hs.HOUSE['text'], lw=.8, ls=':')
    ax.set_xlabel('Seasonal rainfall anomaly (% of 1991–2020 mean)'); ax.set_ylabel('Yield anomaly (% of trend)')
    ax.set_title(f'{label} · r = {r:.2f}, n = {len(d)}', fontsize=12); hs.finish_axes(ax, 'y')
axs[0].legend(loc='lower right', fontsize=9)
fig.suptitle('C06 · Seasonal rainfall anomaly vs yield anomaly, province-years 1995–2024 (line: OLS fit; band: 95% year-bootstrap)', x=.01, ha='left', fontsize=13, fontweight='bold')
fig.text(.01, -.02, 'Source: ERA5 via Open-Meteo (T04) and GSO via 01_data (T06). Rows with area < 5,000 ha and Cần Thơ/Hậu Giang before 2004 excluded.', fontsize=8)
fig.tight_layout(); hs.export_figure(fig, FIG / 'C06_rain_scatter'); plt.show()
print(pd.DataFrame(stats6).T.round(3).to_string())
""")

# ---------------- Part B
md(r"""
## Part B · T13 (Thắng): C16, C17, C18 · price audit

Input: `data/clean/price_audit.csv` (T08, cleaned by `01_data.ipynb`): 6 shops × 4 weeks (26/10–22/11/2026) × 6 rice types. Each row carries an **evidence grade**: *ảnh sổ* = the shop's dated price book is photographed (S5); *ảnh xác nhận khớp* = the visit-day confirmation photo shows the same price; *ảnh xác nhận lệch* = the photo shows a different price; *người bán cung cấp* = the shop keeps no book and the seller gave the price (allowed by the T08 instruction). Charts draw photo-backed values as filled marks and seller-reported values as hollow marks, so a reader can see how much of each comparison rests on the seller's word.

Scope: S1, S2, S5, S6 are in TP.HCM (brief); S3 (Cà Mau) and S4 (Đồng Nai) are outside and drawn in grey. All six are rice shops, so C17 compares shops and weeks, not shop types (L17).

| Chart | Task (T02) | Idiom |
|---|---|---|
| C16 | Compare HCMC retail prices by rice type | dot plot (one dot = shop-week, HCMC median marked) |
| C17 | Compare price dispersion across shops and weeks | small multiples of lines, one panel per rice type |
| C18 | Identify long-run price shocks against salinity years | annotated line chart + event-window distribution (World Bank Pink Sheet, WFP) |

The team writes the idiom rationale and action titles (brief M4, §10).
""")

code(r"""
pa = pd.read_csv(CLEAN / 'price_audit.csv', parse_dates=['week_start', 'survey_date'])
pr = pa[pa.price_vnd_per_kg.notna()].copy()
pr['photo'] = pr.evidence.isin(['ảnh sổ', 'ảnh xác nhận khớp'])
RICE_ORDER = ['ST25', 'Jasmine', 'Gạo thơm thường', 'Nếp', 'Gạo trắng thường', 'Gạo lứt']
SHOPS = sorted(pr.shop.unique())
HCMC = sorted(pr[pr.in_hcmc].shop.unique())
SHOP_COLOR = dict(zip(HCMC, hs.CATEGORICAL))
OUT_COLOR = '#9A9A9A'
col = lambda s: SHOP_COLOR.get(s, OUT_COLOR)
print(f"priced rows: {len(pr)} | photo-backed: {int(pr.photo.sum())} | shops in TP.HCM: {HCMC}")
summ = (pr[pr.in_hcmc].groupby('rice_type_vi').price_vnd_per_kg
        .agg(n='size', median='median', min='min', max='max').reindex(RICE_ORDER))
summ['max/min'] = (summ['max'] / summ['min']).round(2)
print(summ.round(0).to_string())
""")

md(r"""
### C16 · Retail price by rice type (TP.HCM shops in colour)

**Task (T02):** compare HCMC retail prices by rice type. **Why this idiom** *(team)*: … **Action title** *(team)*: …
""")

code(r"""
fig, ax = plt.subplots(figsize=(12, 5.6))
offs = {s: o for s, o in zip(SHOPS, np.linspace(-.27, .27, len(SHOPS)))}
for i, rt in enumerate(RICE_ORDER):
    d = pr[pr.rice_type_vi == rt]
    for _, r in d.iterrows():
        y = i + offs[r.shop] + (r.week - 2.5) * .02
        c = col(r.shop)
        ax.scatter(r.price_vnd_per_kg / 1000, y, s=34, marker='o', zorder=3, linewidths=1.2,
                   facecolors=c if r.photo else 'white', edgecolors=c)
    med = d[d.in_hcmc].price_vnd_per_kg.median()
    if np.isfinite(med):
        ax.plot([med / 1000] * 2, [i - .36, i + .36], color=hs.HOUSE['text'], lw=2, zorder=4)
ax.set_yticks(range(len(RICE_ORDER)), RICE_ORDER); ax.invert_yaxis()
ax.set_xlabel('Retail price (thousand VND/kg)')
hs.finish_axes(ax, 'x')
handles = [Line2D([], [], marker='o', ls='', color=col(s), label=f'{s} (TP.HCM)') for s in HCMC]
handles += [Line2D([], [], marker='o', ls='', color=OUT_COLOR, label='S3, S4 (outside TP.HCM)'),
            Line2D([], [], marker='o', ls='', mfc='white', mec=hs.HOUSE['text'], label='hollow = seller-reported (no book or photo)'),
            Line2D([], [], color=hs.HOUSE['text'], lw=2, label='median of TP.HCM shop-weeks')]
ax.legend(handles=handles, loc='upper left', bbox_to_anchor=(1.01, 1), fontsize=8.5, frameon=False)
ax.set_title('C16 · Retail rice prices by type, 6 shops × 4 weeks (26/10–22/11/2026)', fontsize=13)
fig.text(.01, -.03, 'Source: P12 field price audit (T08), data/clean/price_audit.csv. One dot = shop-week. Filled = backed by a book '
         'or visit-day confirmation photo; hollow = price given by the seller (no book).', fontsize=8)
fig.tight_layout(); hs.export_figure(fig, FIG / 'C16_price_dotplot'); plt.show()
""")

md(r"""
### C17 · Week-to-week prices by shop

**Task (T02):** compare price dispersion across shops (and weeks). **Why this idiom** *(team)*: … **Action title** *(team)*: …
""")

code(r"""
fig, axs = plt.subplots(2, 3, figsize=(12, 6.4), sharex=True)
for ax, rt in zip(axs.flat, RICE_ORDER):
    d = pr[pr.rice_type_vi == rt]
    for s, g in d.groupby('shop'):
        g = g.sort_values('week'); c = col(s)
        ax.plot(g.week, g.price_vnd_per_kg / 1000, color=c, lw=1.6, ls='-' if s in HCMC else '--', zorder=2)
        ax.scatter(g.week, g.price_vnd_per_kg / 1000, s=26, zorder=3, linewidths=1.1,
                   facecolors=[c if p else 'white' for p in g.photo], edgecolors=c)
        chg = g[g.product_label.ne(g.product_label.shift()) & g.week.gt(g.week.min()) & g.label_changed]
        if len(chg):
            ax.scatter(chg.week, chg.price_vnd_per_kg / 1000 + .9, marker='x', s=18, color=hs.HOUSE['text'], zorder=4)
    ends = d[d.week == d.week.max()].sort_values('price_vnd_per_kg')
    lo, hi = d.price_vnd_per_kg.min() / 1000, d.price_vnd_per_kg.max() / 1000
    gap, last = max(hi - lo, 1) * .07, -1e9
    for _, e in ends.iterrows():
        y = max(e.price_vnd_per_kg / 1000, last + gap); last = y
        ax.text(4.12, y, e.shop, fontsize=7.5, color=col(e.shop), va='center')
    ax.set_title(rt, fontsize=11); ax.set_xticks([1, 2, 3, 4]); ax.set_xlim(.8, 4.6)
    hs.finish_axes(ax, 'y')
for ax in axs[:, 0]:
    ax.set_ylabel('thousand VND/kg')
for ax in axs[1]:
    ax.set_xlabel('week (1 = 26/10–1/11, 4 = 16–22/11)')
fig.suptitle('C17 · Retail price by shop and week, per rice type (action title: team)', x=.01, ha='left', fontsize=13, fontweight='bold')
fig.text(.01, -.03, 'Solid = TP.HCM shop, dashed grey = outside TP.HCM. Filled = photo-backed. x = the label written for this shop and type differs '
         'from the previous week (S1 Nếp → Nếp Bắc is a product change, not a price change; S4 is naming only).', fontsize=8)
fig.tight_layout(); hs.export_figure(fig, FIG / 'C17_price_weeks'); plt.show()

w = pr.pivot_table(index=['shop', 'rice_type_vi'], columns='week', values='price_vnd_per_kg')
w['change_w1_w4_pct'] = (100 * (w[4] / w[1] - 1)).round(1)
w['label_changed'] = pr.groupby(['shop', 'rice_type_vi']).label_changed.any()
print('shop × type series with any change week 1 → 4:', int((w.change_w1_w4_pct.abs() > 0).sum()), 'of', len(w))
print(w[w.change_w1_w4_pct.abs() > 0][['change_w1_w4_pct', 'label_changed']].to_string())
""")

md(r"""
### C18 · Long-run price context and a test of H5 (public series)

**Data** (downloaded 23/11/2026 through the browser, kept unchanged in `data/raw/prices/`): World Bank Pink Sheet monthly prices, *Rice, Viet Namese 5%* and *Rice, Thai 5%* (US$/t FOB, `CMO-Historical-Data-Monthly_2026-11.xlsx`, updated 03/11/2026); WFP/HDX *Viet Nam – Food Prices* (rice, wholesale, An Giang, Đồng Tháp, Bạc Liêu markets, VND/kg and US$/kg, 2008–06/2022, `wfp_food_prices_vnm_2026-11-23.csv`). No official weekly retail series for TP.HCM in Oct–Nov 2026 could be found, so the weekly join of the brief (§2.2) is not done (L27).

**Question (H5, written before the test):** are rice prices more responsive to trade-policy shocks than to drought/salinity seasons? **Design:** event windows fixed in advance. Salinity seasons from T05 (Dec–Apr of 2015/16, 2019/20, 2023/24); trade shocks: Viet Nam's own suspension of new rice export contracts (24–25/03/2020, lifted with a quota on 10/04/2020; COVID-19), India's ban on non-basmati white rice exports (20/07/2023) and its lifting (28/09/2024). The 2019/20 salinity window overlaps Viet Nam's suspension and the COVID-19 food-security scare, so that event cannot be read as salinity alone. Two outcomes: (1) the 6-month log change of the Vietnamese 5% export price from the event month, compared with the distribution of all 6-month changes 2004–2026 (empirical percentile); (2) the change in the Viet Nam − Thailand log spread over the same window, which nets out shocks common to Asian exporters, so a Viet Nam-specific supply shock (salinity) should widen it. **Pass-through:** monthly log changes of the Mekong wholesale price (WFP, US$/kg) regressed on export-price changes (lags 0–2), 2008–2022. Associations only; 3 + 3 events cannot establish causality.
""")

code(r"""
RAW_P = DATA / 'raw' / 'prices'
wb = pd.read_excel(RAW_P / 'CMO-Historical-Data-Monthly_2026-11.xlsx', 'Monthly Prices', header=None)
hdr = wb.iloc[4].tolist()
col = {name: hdr.index(name) for name in hdr if isinstance(name, str) and name.strip() in ('Rice, Viet Namese 5%', 'Rice, Thai 5%')}
px_ = wb.iloc[6:, [0] + list(col.values())]; px_.columns = ['month'] + [k.strip() for k in col]
px_ = px_[px_.month.astype(str).str.match(r'^\d{4}M\d{2}$')]
px_['date'] = pd.to_datetime(px_.month.str.replace('M', '-') + '-01')
for c in ['Rice, Viet Namese 5%', 'Rice, Thai 5%']: px_[c] = pd.to_numeric(px_[c], errors='coerce')
px_ = px_.dropna(subset=['Rice, Viet Namese 5%', 'Rice, Thai 5%']).set_index('date')[['Rice, Viet Namese 5%', 'Rice, Thai 5%']]
px_ = px_[px_.index >= '2004-01-01']
wfp = pd.read_csv(RAW_P / 'wfp_food_prices_vnm_2026-11-23.csv', parse_dates=['date'])
wfp = wfp[wfp.commodity.eq('Rice') & wfp.pricetype.eq('Wholesale')]
whole = wfp.groupby(wfp.date.dt.to_period('M').dt.to_timestamp()).agg(usd_kg=('usdprice', 'mean'), vnd_kg=('price', 'mean'), n_markets=('market', 'nunique'))
print('export series:', px_.index.min().date(), '→', px_.index.max().date(), '| WFP wholesale:', whole.index.min().date(), '→', whole.index.max().date(), f'({len(whole)} months)')

lv = np.log(px_['Rice, Viet Namese 5%']); spread = lv - np.log(px_['Rice, Thai 5%'])
H = 6
chg = (lv.shift(-H) - lv).dropna(); dsp = (spread.shift(-H) - spread).dropna()
EVENTS = [('Salinity 2015/16', '2015-12-01', 'salinity'), ('Salinity 2019/20', '2019-12-01', 'salinity'), ('Salinity 2023/24', '2023-12-01', 'salinity'),
          ('VN export suspension 25/03/2020', '2020-03-01', 'trade'), ('India ban 20/07/2023', '2023-07-01', 'trade'),
          ('India lifts ban 28/09/2024', '2024-09-01', 'trade')]
rows = []
for name, start, kind in EVENTS:
    t0 = pd.Timestamp(start)
    c, d_ = chg.get(t0, np.nan), dsp.get(t0, np.nan)
    rows.append(dict(event=name, kind=kind, start=t0.strftime('%Y-%m'), vn5_change_6m_pct=100 * (np.exp(c) - 1),
                     pctile_vs_all_6m=100 * (chg < c).mean() if np.isfinite(c) else np.nan,
                     spread_change_6m_pts=100 * d_, spread_pctile=100 * (dsp < d_).mean() if np.isfinite(d_) else np.nan))
ev = pd.DataFrame(rows)
print(ev.round(1).to_string(index=False))
print('\nAbsolute 6-month export-price change, mean by kind (%):', ev.groupby('kind').vn5_change_6m_pct.apply(lambda v: v.abs().mean()).round(1).to_dict(),
      '| without the confounded 2019/20 window:', ev[ev.event != 'Salinity 2019/20'].groupby('kind').vn5_change_6m_pct.apply(lambda v: v.abs().mean()).round(1).to_dict())

# pass-through: Δlog wholesale (US$/kg) on Δlog export price, lags 0–2, OLS with HAC (Newey–West, 3 lags)
import statsmodels.api as sm
dd = pd.DataFrame({'dw': np.log(whole.usd_kg).diff(), 'dx0': lv.diff()}).dropna()
dd['dx1'], dd['dx2'] = lv.diff().shift(1).reindex(dd.index), lv.diff().shift(2).reindex(dd.index)
dd = dd.dropna(); full_months = whole.index.to_series().diff().dt.days.reindex(dd.index).le(31)
dd = dd[full_months]
fit = sm.OLS(dd.dw, sm.add_constant(dd[['dx0', 'dx1', 'dx2']])).fit(cov_type='HAC', cov_kwds={'maxlags': 3})
lr = fit.params[['dx0', 'dx1', 'dx2']].sum(); lr_se = np.sqrt(np.ones(3) @ fit.cov_params().loc[['dx0', 'dx1', 'dx2'], ['dx0', 'dx1', 'dx2']].values @ np.ones(3))
print(f'\nPass-through, consecutive months only (n = {int(fit.nobs)}): contemporaneous {fit.params.dx0:.2f} (SE {fit.bse.dx0:.2f}); '
      f'cumulative 0–2 months {lr:.2f} (95% CI {lr - 1.96 * lr_se:.2f} to {lr + 1.96 * lr_se:.2f}); R² {fit.rsquared:.2f}')
pd.concat([ev.assign(table='event_windows')]).to_csv(BASE / 'report' / 'C18_event_windows.csv', index=False)
""")

code(r"""
fig, (a1, a2) = plt.subplots(2, 1, figsize=(12.5, 8.6), height_ratios=[1.55, 1], layout='constrained')
a1.plot(px_.index, px_['Rice, Viet Namese 5%'], color=hs.HOUSE['text'], lw=1.8, label='Viet Nam 5% broken, export (US$/t)')
a1.plot(px_.index, px_['Rice, Thai 5%'], color=hs.PALETTE['Sky'], lw=1.4, label='Thailand 5% broken, export (US$/t)')
wm = whole.usd_kg.reindex(pd.date_range(whole.index.min(), whole.index.max(), freq='MS'))   # gaps stay gaps
a1.plot(wm.index, wm * 1000, color=hs.PALETTE['Gold'], lw=1.4, label='Mekong wholesale rice, WFP (US$/t)')
tr_y = iter([985, 985, 860])
for name, start, kind in EVENTS:
    t0 = pd.Timestamp(start)
    if kind == 'salinity':
        a1.axvspan(t0, t0 + pd.DateOffset(months=5), color=hs.PALETTE['Brick'], alpha=.13, lw=0)
        a1.text(t0 + pd.DateOffset(months=2), 1035, name.replace('Salinity ', 'mặn '), fontsize=8, ha='center', va='bottom', color='#8E2A1E')
    else:
        y_ = next(tr_y)
        a1.axvline(t0, color=hs.HOUSE['text'], ls='--', lw=1, ymax=.925)
        a1.text(t0 - pd.DateOffset(days=25), y_, name, fontsize=8, va='top', ha='right', rotation=90,
                bbox=dict(boxstyle='round,pad=0.15', fc='white', ec='none', alpha=.85))
a1.set_ylim(0, 1090); a1.set_ylabel('US$ per tonne'); hs.finish_axes(a1, 'y')
a1.legend(loc='upper left', ncol=1, frameon=True, framealpha=.95, edgecolor='none', bbox_to_anchor=(0.005, 0.995))
a1.set_title('C18 · Rice prices 2004–2026 with salinity seasons (shaded) and trade-policy shocks (dashed) (action title: team)', fontsize=13, fontweight='bold', pad=12, loc='left')
# panel b: each event's 6-month change against the spread of all 6-month windows
allc = 100 * (np.exp(chg) - 1); q5, q50, q95 = np.percentile(allc, [5, 50, 95])
evp_ = ev.sort_values('vn5_change_6m_pct').reset_index(drop=True)
a2.axvspan(q5, q95, color=hs.HOUSE['grid'], alpha=.9, lw=0, label='5th–95th percentile of all 6-month windows')
a2.axvline(q50, color='#9A9A9A', lw=1, label='median window')
for i, r in evp_.iterrows():
    c = hs.PALETTE['Pink'] if r.kind == 'salinity' else hs.HOUSE['text']
    a2.plot([0, r.vn5_change_6m_pct], [i, i], color=c, lw=1.2)
    a2.scatter(r.vn5_change_6m_pct, i, s=60, color=c, marker='o' if r.kind == 'salinity' else 's', zorder=3)
    a2.text(r.vn5_change_6m_pct + (1.5 if r.vn5_change_6m_pct >= 0 else -1.5), i, f'{r.vn5_change_6m_pct:+.0f}% (p{r.pctile_vs_all_6m:.0f})',
            va='center', ha='left' if r.vn5_change_6m_pct >= 0 else 'right', fontsize=8.5)
a2.set_yticks(range(len(evp_)), [f"{r.event}{' *' if r.event == 'Salinity 2019/20' else ''}" for _, r in evp_.iterrows()], fontsize=9)
a2.axvline(0, color=hs.HOUSE['text'], lw=.8); a2.set_xlim(min(-40, evp_.vn5_change_6m_pct.min() - 10), max(45, evp_.vn5_change_6m_pct.max() + 12))
a2.set_xlabel('6-month change in the Viet Nam 5% export price from the event month (%)'); hs.finish_axes(a2, 'x')
a2.legend(loc='lower right', frameon=False, fontsize=8.5)
a2.set_title('Event windows: circles = salinity seasons, squares = trade-policy shocks; p = percentile among all 6-month windows 2004–2026', fontsize=10, loc='left')
fig.text(.01, -.01, '* overlaps Viet Nam\'s export suspension (25/03–10/04/2020) and COVID-19. Sources: World Bank Pink Sheet monthly (CMO, updated 03/11/2026); '
         'WFP/HDX Viet Nam Food Prices (wholesale rice, 2008–06/2022, gaps not joined); salinity seasons from T05; India: DGFT notifications 20/07/2023, 28/09/2024; '
         'Viet Nam: Government Office 2280/VPCP-NN (25/03/2020).', fontsize=8, va='top', wrap=True)
hs.export_figure(fig, FIG / 'C18_price_longrun'); plt.show()
""")

md(r"""
**Field audit vs export price (descriptive only).** The four audit weeks (26/10–22/11/2026) are compared with the last two export months below. Four weeks of retail prices from six shops cannot test a climate effect (brief T13).
""")

code(r"""
wk = pr[~pr.label_changed].pivot_table(index=['shop', 'rice_type_vi'], columns='week', values='price_vnd_per_kg').dropna()
chg14 = 100 * (wk[4] / wk[1] - 1)
print(f'Field audit, change week 1 → 4 within the same shop × type (label unchanged, n = {len(chg14)} series): median {chg14.median():+.1f}%, '
      f'share with any increase {100 * (chg14 > 0).mean():.0f}%, range {chg14.min():+.1f}% to {chg14.max():+.1f}%')
print('Viet Nam 5% export price, last months (US$/t):', px_['Rice, Viet Namese 5%'].tail(3).round(1).to_dict())
""")

# ---------------- Part C
md(r"""
## Part C · T09 (Thắng, Thư): coding, agreement and joint display (C22)

Inputs: `data/clean/interviews.csv`, `data/clean/interview_segments.csv` (T08) and the coding files in `evidence/field_interviews/coding/`: `codebook.csv` (hybrid: deductive by SQ + two inductive codes), `coding_coder1_Thang.csv` (all codable segments; the column `ai_draft_codes` is an AI suggestion that coder 1 accepts or edits into `codes_coder1`), `coding_coder2_Thu_blind.csv` (≥30% sample, no suggestions, coded blind), `joint_display_claims.csv`, `quote_bank.csv`.

**Until coder 1 fills `codes_coder1`, the matrix below uses the AI draft and is labelled provisional.** Cohen's kappa is computed between the two people only (brief T09); the AI draft is never one of the two coders. Answers are the collectors' notes, not transcripts: quotes must be checked against the audio (INT01, INT03) or with the collector before use.
""")

code(r"""
COD = BASE / 'evidence' / 'field_interviews' / 'coding'
cb = pd.read_csv(COD / 'codebook.csv')
c1 = pd.read_csv(COD / 'coding_coder1_Thang.csv', dtype=str).fillna('')
c2 = pd.read_csv(COD / 'coding_coder2_Thu_blind.csv', dtype=str).fillna('')
iv = pd.read_csv(CLEAN / 'interviews.csv')
human1 = c1.codes_coder1.str.strip().ne('').any()
c1['codes_used'] = np.where(c1.codes_coder1.str.strip().ne(''), c1.codes_coder1, c1.ai_draft_codes)
STATUS = 'coder 1 (Thắng)' if human1 else 'PROVISIONAL: AI draft, not yet reviewed by coder 1'
split = lambda s: {c.strip() for c in s.split(';') if c.strip()}
bad = {c for s in c1.codes_used for c in split(s)} - set(cb.code)
assert not bad, f'codes not in codebook: {bad}'
print('coding status:', STATUS, '| codable segments:', len(c1), '| coder-2 sample:', len(c2), f'({len(c2)/len(c1):.0%})')

def kappa(a, b):
    a, b = np.asarray(a, bool), np.asarray(b, bool)
    po = (a == b).mean(); pe = a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean())
    return np.nan if pe == 1 else (po - pe) / (1 - pe)

if human1 and c2.codes_coder2.str.strip().ne('').all():
    j = c2.merge(c1[['segment_id', 'codes_coder1']], on='segment_id')
    rows = []
    for code in cb.code:
        a = j.codes_coder1.map(lambda s: code in split(s)); b = j.codes_coder2.map(lambda s: code in split(s))
        if a.any() or b.any():
            rows.append(dict(code=code, n_coder1=int(a.sum()), n_coder2=int(b.sum()), kappa=round(kappa(a, b), 2)))
    kt = pd.DataFrame(rows)
    pooled = kappa(np.concatenate([j.codes_coder1.map(lambda s, c=c: c in split(s)).values for c in cb.code]),
                   np.concatenate([j.codes_coder2.map(lambda s, c=c: c in split(s)).values for c in cb.code]))
    kt.to_csv(COD / 'kappa_report.csv', index=False)
    print(f'pooled Cohen kappa over {len(j)} segments × {len(cb)} codes: {pooled:.2f}'); print(kt.to_string())
else:
    print('Kappa not computed yet: coder 1 must fill codes_coder1 and coder 2 must fill codes_coder2 for every sampled segment.')
""")

code(r"""
# Code × interview matrix (presence), grouped by theme and by sellers / farmers
c1['interview_id'] = c1.segment_id.str[:5]
pres = (c1.assign(code=c1.codes_used.map(lambda s: sorted(split(s)))).explode('code').dropna(subset=['code'])
        .groupby(['code', 'interview_id']).size().unstack(fill_value=0).gt(0).astype(int))
ids = iv.sort_values(['role_group', 'interview_id']).interview_id.tolist()
pres = pres.reindex(index=cb.code, columns=ids, fill_value=0)
grp = iv.set_index('interview_id').role_group
theme = cb.set_index('code').theme
fig, ax = plt.subplots(figsize=(8.2, 7.4))
ax.imshow(pres.values, cmap=hs.SEQUENTIAL, vmin=0, vmax=1.4, aspect='auto')
ax.set_xticks(range(len(ids)), [f'{i}\n{"bán" if grp[i].startswith("Người bán") else "trồng"}' for i in ids], fontsize=8.5)
ax.set_yticks(range(len(pres)), [f'{c}' for c in pres.index], fontsize=8.5)
prev = None
for k, c in enumerate(pres.index):
    if theme[c] != prev:
        ax.axhline(k - .5, color='white', lw=3); ax.text(len(ids) - .4, k - .3, theme[c], fontsize=7.5, va='top')
        prev = theme[c]
nb_s = int(sum(grp[i].startswith('Người bán') for i in ids)); ax.axvline(nb_s - .5, color=hs.HOUSE['text'], lw=1)
ax.set_title('T09 · Codes by interview (' + ('coder 1' if human1 else 'provisional AI draft') + ')', fontsize=12)
for sp in ax.spines.values(): sp.set_visible(False)
fig.tight_layout(); hs.export_figure(fig, FIG / 'T09_theme_matrix'); plt.show()
theme_counts = pres.groupby(theme).sum().T.groupby(grp).sum().T
print(theme_counts.to_string())
pres.to_csv(COD / 'code_matrix_used.csv')
""")

md(r"""
### C22 · Joint display: what people remember vs what the provincial data show

**Recall caveat (added 23/11):** the farmers said they do not remember the years clearly, and the two farmer records consolidate answers from one group conversation with 5 farmers (count corrected from 4 on 24/11). The ±1-year column is therefore a sensitivity check reported beside the main rule, not a replacement for it.

**Rule (set before looking at the match):** a claim of severe crop loss in a year *matches* if the province's ĐX yield anomaly that year is ≤ −10%; a claim that weather did not cause the problem (or had no significant effect) *matches* if the anomaly is within ±10% in every claimed year. Claims about prices only (no statement about the harvest) get no verdict: the bars are shown for context. ĐX harvested in early year *t* is GSO year *t* ("cuối 2018 – đầu 2019" = ĐX 2019). Province averages can hide one district (L20), and recall can be off by a season (L18): a mismatch is a finding, not an error to fix.
""")

code(r"""
cl = pd.read_csv(COD / 'joint_display_claims.csv', dtype=str)
mdx = m[(m.season_short == 'ĐX') & ~m.is_preliminary].set_index(['province_old', 'year'])
evp = pd.read_csv(CLEAN / 'event_panel.csv').set_index(['province_old', 'year']).ev_documented
rows = []
for _, r in cl.iterrows():
    for p in r.province_old.split(';'):
        yrs = [int(y) for y in r.claim_years.split(';')]
        an = [mdx.yield_anom_pct.get((p, y), np.nan) for y in yrs]
        sev = r.claim_type == 'mất mùa nặng'
        ruled = sev or r.claim_type.startswith('không')
        ok = ((all(a <= -10 for a in an) if sev else all(abs(a) < 10 for a in an)) if all(np.isfinite(an)) else None) if ruled else 'na'
        # Sensitivity (added 23/11 after respondents said they do not remember years clearly): a severe-loss claim also
        # counts if a neighbouring season (claimed year ± 1) shows the loss. Reported next to, not instead of, the main rule.
        pm1 = ok
        if sev and ok is False:
            near = [mdx.yield_anom_pct.get((p, y + d), np.nan) for y in yrs for d in (-1, 1)]
            pm1 = any(np.isfinite(a) and a <= -10 for a in near)
        wpool = mdx.loc[p].loc[2014:2024]; worst = wpool[~wpool.flag_small_area].yield_anom_pct.idxmin()  # small-area years excluded (L06)
        rows.append(dict(segment_id=r.segment_id, province=p, claim_years=r.claim_years, claim_type=r.claim_type,
                         anomaly_pct='; '.join(f'{y}: {a:+.1f}' for y, a in zip(yrs, an)),
                         worst_2014_2024=f'{worst}: {mdx.yield_anom_pct.get((p, worst)):+.1f}',
                         documented_events=', '.join(str(y) for y in range(2014, 2025) if evp.get((p, y), 0) == 1),
                         match={True: 'khớp', False: 'không khớp', None: 'thiếu số liệu', 'na': 'chỉ đối chiếu'}[ok],
                         match_pm1={True: 'khớp', False: 'không khớp', None: 'thiếu số liệu', 'na': 'chỉ đối chiếu'}[pm1], summary=r.claim_summary))
jd = pd.DataFrame(rows)
jd.to_csv(COD / 'joint_display_table.csv', index=False)
print(jd.drop(columns='summary').to_string())

import textwrap
fig = plt.figure(figsize=(13, 1.05 * len(jd) + 1.6))
gs = fig.add_gridspec(len(jd), 3, width_ratios=[1.15, 1.25, .32], hspace=.5, wspace=.04,
                      left=.01, right=.99, top=1 - .75 / (1.05 * len(jd) + 1.6), bottom=.9 / (1.05 * len(jd) + 1.6))
yrs = list(range(2014, 2025)); n20 = hs.anomaly_norm(20)
for k, r in jd.iterrows():
    axt = fig.add_subplot(gs[k, 0]); axt.axis('off')
    axt.text(0, .62, f'{r.segment_id} · {r.province}', fontsize=9.5, fontweight='semibold', va='center')
    axt.text(0, .22, textwrap.fill(r.summary, 62), fontsize=8.6, va='center', linespacing=1.25)
    axb = fig.add_subplot(gs[k, 1])
    vals = [mdx.yield_anom_pct.get((r.province, y), np.nan) for y in yrs]
    claimed = [int(y) for y in r.claim_years.split(';')]
    nv = np.nan_to_num(vals)
    axb.bar(yrs, np.clip(nv, -40, 40), color=[hs.anomaly_color(v) for v in nv], width=.75,
            hatch=['///' if v < 0 else '' for v in nv],
            edgecolor=[hs.HOUSE['text'] if y in claimed else '#B0B0B0' for y in yrs], linewidth=[1.8 if y in claimed else .3 for y in yrs])
    for y in yrs:
        v = vals[yrs.index(y)]
        if evp.get((r.province, y), 0) == 1:
            axb.text(y, 43, '▼', ha='center', va='center', fontsize=7, color=hs.HOUSE['text'])
        if bool(mdx.flag_small_area.get((r.province, y), False)):
            axb.text(y, (max(v, 0) if np.isfinite(v) else 0) + 6, '◦', ha='center', va='center', fontsize=9, color=hs.HOUSE['text'])
        if not np.isfinite(v):
            axb.text(y, 0, '·', ha='center', va='center', fontsize=13, color='#9A9A9A')
        elif v < -40:
            axb.text(y, -38, f'{v:.0f}', ha='center', va='bottom', fontsize=6.5, color=hs.HOUSE['text'], rotation=90,
                     bbox=dict(boxstyle='round,pad=0.1', fc='white', ec='none', alpha=.85))
    axb.set_ylim(-42, 48); axb.set_xlim(2013.4, 2024.6); axb.axhline(0, color=hs.HOUSE['text'], lw=.6)
    axb.set_yticks([-25, 0, 25]); axb.tick_params(axis='y', labelsize=7.5)
    axb.set_xticks(yrs, [str(y) for y in yrs] if k == len(jd) - 1 else [''] * len(yrs), fontsize=7.5)
    for sp in ['top', 'right']: axb.spines[sp].set_visible(False)
    axv = fig.add_subplot(gs[k, 2]); axv.axis('off')
    axv.text(.08, .5, r.match + ('\n±1 năm: ' + r.match_pm1 if r.match_pm1 != r.match else ''), fontsize=9, va='center',
             fontweight='bold' if r.match != 'chỉ đối chiếu' else 'normal', color=hs.HOUSE['text'])
fig.suptitle('C22 · Interview claims next to the ĐX yield anomaly (% of trend) of the province they refer to, 2014–2024',
             x=.01, y=.995, ha='left', va='top', fontsize=13, fontweight='bold')
fig.text(.01, .005, textwrap.fill('Bars: house anomaly classes (brown, hatched = below trend; jade = above; darkest brown = below −50%), height clipped at ±40% with the true value printed. '
         'Outlined bar = year named in the interview; ▼ = documented drought/salinity year (T05); · = no ĐX data; ◦ = planted area < 5,000 ha (noisy, L06). '
         'Right column: verdict under the rule fixed beforehand; "±1 năm" = recall sensitivity. Text = collectors\' notes, not verbatim; '
         'farmer records consolidate 5 respondents (one group conversation) who said they do not remember years clearly. Sources: field interviews (T08), GSO via 01_data.', 190),
         fontsize=7.5, va='bottom')
hs.export_figure(fig, FIG / 'C22_joint_display'); plt.show()
""")

md(r"""
## Context figure (T04): projected warming over the Mekong Delta box, CMIP6 via World Bank CCKP

Redrawn in house style from `data/raw/climate/cckp_tas_delta.csv` (T04 extracted it from the CCKP S3 store, 16/11/2026). Shown as change
against the 1995–2014 mean, the IPCC AR6 reference period, so the two scenarios can be read as warming rather than absolute temperature.
Two limits the caption carries: the box (8.4–11.0°N, 104.4–107.0°E) includes coastal sea, and the band is the box mean of grid-cell
p10/p90 across models, which is not the same as the p10–p90 of the box-mean warming; read it as indicative spread only.
Context for the story opening only; not used in any analysis.
""")

code(r"""
ck = pd.read_csv(BASE / 'data/raw/climate/cckp_tas_delta.csv')
base_t = ck[(ck.scenario == 'historical') & ck.year.between(1995, 2014)]['median'].mean()
fig, ax = plt.subplots(figsize=(10.5, 5.2), layout='constrained')
sty = {'historical': (hs.HOUSE['text'], 'Historical (CMIP6 runs)'), 'ssp245': (hs.PALETTE['Sky'], 'SSP2-4.5'), 'ssp585': (hs.PALETTE['Ember'], 'SSP5-8.5')}
for sc, (c, lab) in sty.items():
    g = ck[ck.scenario == sc]
    ax.fill_between(g.year, g.p10 - base_t, g.p90 - base_t, color=c, alpha=.18, lw=0)
    ax.plot(g.year, g['median'] - base_t, color=c, lw=1.8)
    if sc != 'historical':
        e = g[g.year.between(2081, 2100)]
        d50 = e['median'].mean() - base_t
        ax.text(2101.5, g['median'].iloc[-1] - base_t, f"{lab}\n2081–2100: +{d50:.1f}°C\n(band {e.p10.mean()-base_t:+.1f} to {e.p90.mean()-base_t:+.1f})",
                va='center', fontsize=8.5, color=c if sc == 'ssp585' else hs.HOUSE['text'])
    else:
        ax.text(1952, .55, lab, fontsize=8.5, color=c)
ax.axhline(0, color='#9A9A9A', lw=.8); ax.axvspan(1995, 2014, color=hs.HOUSE['grid'], alpha=.8, lw=0)
ax.text(2004.5, -1.05, 'reference\n1995–2014', ha='center', fontsize=8, color='#6B6B6B')
ax.set_xlim(1950, 2100); ax.set_ylabel('Change in annual mean air temperature vs 1995–2014 (°C)')
hs.finish_axes(ax, 'y')
ax.set_title('Context · Projected warming over the Mekong Delta box, CMIP6 ensemble (action title: team)', loc='left', fontsize=12.5, fontweight='bold')
fig.text(.01, -.02, textwrap.fill('Lines = box mean of the ensemble median; bands = box mean of grid-cell p10–p90 across models (indicative, not the p10–p90 of the regional mean). '
         'Box 8.4–11.0°N, 104.4–107.0°E includes coastal sea. Source: World Bank Climate Change Knowledge Portal, CMIP6 0.25° (wbg-cckp), extracted by T04 on 16/11/2026.', 175),
         fontsize=7.5, va='top')
hs.export_figure(fig, FIG / 'cckp_context'); plt.show()
print(f'Baseline 1995–2014 = {base_t:.2f}°C')
""")

code(r"""
for f in ['C01_yield_lines', 'C02_dumbbell', 'C03_decomposition', 'C05_anomaly_bars', 'C06_rain_scatter',
          'C16_price_dotplot', 'C17_price_weeks', 'C18_price_longrun', 'C22_joint_display', 'T09_theme_matrix', 'cckp_context']:
    assert (FIG / f'{f}.png').exists() and (FIG / f'{f}.pdf').exists(), f
print('Figures written to', FIG)
""")


def main():
    base = Path(sys.argv[1])
    nb = nbf.v4.new_notebook()
    nb.cells = CELLS
    nb.metadata = {"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
                   "language_info": {"name": "python"}, "colab": {"provenance": []}}
    out = base / "notebooks" / "02_core_charts.ipynb"
    nbf.write(nb, out)
    print("wrote", out, len(CELLS), "cells")


if __name__ == "__main__":
    main()
