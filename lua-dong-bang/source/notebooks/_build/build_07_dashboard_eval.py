"""Builds notebooks/07_dashboard_eval.ipynb (M5 T15; M8 T21 results; M10 T24, T25).
Run: python build_07_dashboard_eval.py <Final Project folder>"""
import sys
from pathlib import Path

import nbformat as nbf

CELLS = []
md = lambda s: CELLS.append(nbf.v4.new_markdown_cell(s.strip("\n")))
code = lambda s: CELLS.append(nbf.v4.new_code_cell(s.strip("\n")))

md(r"""
# P12 Salt and Rice · 07_dashboard_eval

| Item | Content |
|---|---|
| Modules | **Part A** M5 T15 (Đ.Minh, Tín): dashboard *Season risk monitor* + extract for the second tool. **Part B** M8 T21 (Tín, Thư): 2D vs 3D experiment results. **Part C** M10 T24 (Tín, Thắng): usability results + improvement log. **Part D** M10 T25 (Thắng, Hân): Vietnamese chart + alt text + risk-message test |
| Inputs | `data/clean/master_long.csv`, `event_panel.csv`, `P12_Admin_Pre2025.geojson`, `data/derived/risk_rank.csv` (T18 Demo, 13 old provinces); test sheets in `evidence/user_tests/` |
| Outputs | `report/figures/C21_dashboard_v2` (PNG + PDF; v1 of 23/11 kept on Drive), `report/T15/powerbi_extract.csv`, `C23_vn_chart` + `report/T25/alt_text_vi.md`; result charts for T21/T24 once the sheets are filled |
| AI use | Code drafted with an AI assistant (Claude) on 23/11/2026 at Đ.Minh's request; record it in the AI log. Numbers on the dashboard are computed here; the action title, the 300-word tool comparison, the risk-message wording and every conclusion from the tests are written by the team (brief §10). |

**Run:** Runtime > Restart and run all. Parts B–D print *waiting for data* until the sheets hold real answers; nothing is simulated.
""")

code(r"""
import os, sys, glob, json, warnings, textwrap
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
    raise FileNotFoundError('Final Project folder not found (see README) or set P12_BASE.')
BASE = Path(hits[0]).parent
DATA, CLEAN, DER, NB, FIG = BASE/'data', BASE/'data'/'clean', BASE/'data'/'derived', BASE/'notebooks', BASE/'report'/'figures'
TESTS = BASE/'evidence'/'user_tests'
for p in (FIG, BASE/'report'/'T15', BASE/'report'/'T25', TESTS): p.mkdir(parents=True, exist_ok=True)
import numpy as np, pandas as pd, matplotlib.pyplot as plt
from matplotlib.patches import Polygon
from matplotlib.collections import PatchCollection
from matplotlib.lines import Line2D
sys.path.insert(0, str(NB)); import house_style as hs
hs.use_house_style(); warnings.filterwarnings('ignore', category=FutureWarning)
m = pd.read_csv(CLEAN/'master_long.csv'); m['is_preliminary'] = m.is_preliminary.astype(bool)
pdim = pd.read_csv(CLEAN/'province_dim.csv').set_index('province_old'); COAST = pdim.coastal.astype(bool)
ORDER = pdim.assign(c=~COAST).sort_values(['c', 'centroid_lat'], ascending=[True, False]).index.tolist()
evp = pd.read_csv(CLEAN/'event_panel.csv')
rr = pd.read_csv(DER/'risk_rank.csv').sort_values('rank_median')
geo = json.load(open(CLEAN/'P12_Admin_Pre2025.geojson', encoding='utf-8'))
dx = m[m.season_short == 'ĐX'].copy(); dx['flag_small_area'] = dx.flag_small_area.astype(bool)
print('BASE =', BASE, '| ĐX rows:', len(dx), '| ranking rows:', len(rr))
""")

md(r"""
## Part A · T15 · Dashboard *Season risk monitor* (C21 v2)

One page, `plt.subplot_mosaic`, read top to bottom in the order the client decides: **(1)** four KPIs for the latest official season; **(2)** where and when Đông xuân fell below trend (province × year, binned anomaly classes, every loss ≤ −20% printed); **(3)** which provinces rank highest and how sure that is (median rank, 5–95% of the T18 Monte Carlo, P(top 3)); **(4)** where they are, with 2025 province outlines over the old provinces; **(5)** how the event seasons looked for the region.

**v1 → v2 (24/11, improvement log):** anomaly from the robust LOESS trend (01_data) instead of a straight line; binned brown/jade classes instead of a ±20 clip that drew −99% like −20%; colour only for the shortlist in the rank panel (v1 used colour for three things at once); map larger and with 2025 outlines, so "Trà Vinh" is read as the old province now inside Vĩnh Long; event notes turned into a regional bar strip; KPI labels name the boundary. The frozen v1 (23/11) stays on Drive as `C21_dashboard_v1`.

**Boundary decision (24/11, L29):** ranking and anomalies stay on the 13 old provinces. The 2025 provinces are aggregates of 2–3 old ones (Vĩnh Long = Vĩnh Long + Bến Tre + Trà Vinh), so a single value per new province would average Bến Tre's −99% seasons with inland Vĩnh Long, and 5 items are too few for a ranking or clustering. The client reads results as "old province, now in …".

Regional figures are area-weighted: anomaly = (Σ production − Σ trend × area) / Σ (trend × area). Preliminary 2025 values are drawn but labelled. `ACTION_TITLE` is left for the team to write (brief §10); until then the page shows a descriptive title.
""")

code(r"""
ACTION_TITLE = ''   # team writes the one-line finding here (brief §10); the page falls back to a descriptive title
NEW_OF = pdim.province_new_2025.to_dict()
def regional_anom(d):
    d = d.dropna(subset=['production_t', 'area_ha', 'yield_trend_t_ha'])
    exp = (d.yield_trend_t_ha * d.area_ha).sum()
    return (100 * (d.production_t.sum() - exp) / exp if exp else np.nan), len(d)
LAST = int(dx[~dx.is_preliminary].year.max())
k1, n1 = regional_anom(dx[dx.year == LAST])
k4, n4 = regional_anom(dx[dx.year == LAST + 1])
low = dx[(dx.year == LAST) & (dx.yield_anom_pct <= -5) & ~dx.flag_small_area].province_old.tolist()
SHORT = rr[rr.p_top3 >= .8].province_old.tolist()
REG = pd.Series({y: regional_anom(dx[dx.year == y])[0] for y in range(2004, LAST + 2)})
EV_N = evp[evp.ev_documented == 1].groupby('year').province_old.nunique()
kpi = pd.DataFrame({'kpi': [f'Đông xuân {LAST}, whole delta, vs trend', f'old provinces ≥5% below trend, ĐX {LAST}',
                            'in the top 3 in ≥80% of 10,000 T18 runs', f'Đông xuân {LAST + 1}, whole delta (preliminary)'],
                    'value': [f'{k1:+.1f}%', f'{len(low)} of 13', ', '.join(SHORT) or 'none', f'{k4:+.1f}%'],
                    'sub': ['area-weighted, 13 old provinces', ', '.join(low) or '—',
                            '; '.join(f'old province, in {NEW_OF[p]} since 07/2025' for p in SHORT) or '—', 'GSO preliminary; may be revised']})
print(kpi.to_string(index=False))
print('Regional ĐX anomaly by year (%):'); print(REG.round(1).to_string())
""")

code(r"""
geo_new = json.load(open(CLEAN/'P12_Admin2025.geojson', encoding='utf-8'))
def rings(g):
    return [np.array(poly[0]) for poly in (g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']])]
def draw_map(ax, values, cmap, vmin, vmax, labels=()):
    patches, cols = [], []
    for f in geo['features']:
        for r in rings(f['geometry']):
            patches.append(Polygon(r, closed=True)); cols.append(values.get(f['properties']['province_old'], np.nan))
    pc = PatchCollection(patches, cmap=cmap, edgecolor='white', linewidth=.7)
    pc.set_array(np.ma.masked_invalid(np.array(cols, float))); pc.set_clim(vmin, vmax); ax.add_collection(pc)
    for f in geo_new['features']:                      # 2025 provinces: thick outline over the old ones
        for r in rings(f['geometry']):
            ax.add_patch(Polygon(r, closed=True, fill=False, edgecolor=hs.HOUSE['text'], lw=1.3))
    for f in geo_new['features']:
        r = max(rings(f['geometry']), key=len); c = r.mean(axis=0)
        ax.text(c[0] - .25, c[1] + .05, f["properties"]["province_new_2025"].upper(), fontsize=6, ha='center', color='#8A8A8A', style='italic')
    offs = [(42, 26), (46, -24), (-46, -6), (-40, 24), (40, 0)]
    for k, p in enumerate(labels):        # labels outside the map with leader lines, so neighbours do not overlap
        f = next(f for f in geo['features'] if f['properties']['province_old'] == p)
        r = max(rings(f['geometry']), key=len)
        ax.annotate(f'{p} {values[p]:.0%}', r.mean(axis=0), xytext=offs[k % len(offs)], textcoords='offset points', fontsize=8.5,
                    ha='center', va='center', color=hs.HOUSE['text'], fontweight='bold',
                    bbox=dict(boxstyle='round,pad=0.2', fc='white', ec='#BBBBBB', lw=.5),
                    arrowprops=dict(arrowstyle='-', color=hs.HOUSE['text'], lw=.7))
    ax.autoscale_view(); ax.set_aspect('equal'); ax.axis('off'); return pc

YEARS = list(range(2010, LAST + 2))
fig, ax = plt.subplot_mosaic([['k1', 'k2', 'k3', 'k4'], ['strip', 'strip', 'rank', 'map'], ['reg', 'reg', 'rank', 'map']],
                             figsize=(17, 10.4), height_ratios=[.42, 1.75, .62],
                             gridspec_kw=dict(hspace=.62, wspace=.28, top=.9, bottom=.075, left=.075, right=.985))
for key, (_, r) in zip(['k1', 'k2', 'k3', 'k4'], kpi.iterrows()):
    a = ax[key]; a.axis('off')
    a.axhline(1, color=hs.HOUSE['highlight'] if key == 'k3' else hs.HOUSE['grid'], lw=3)
    a.text(0, .66, r.value, fontsize=24 if len(r.value) < 12 else 18, fontweight='bold', color=hs.HOUSE['text'], va='center')
    a.text(0, .24, r.kpi, fontsize=9.5, color=hs.HOUSE['text'], va='center')
    a.text(0, -.02, textwrap.shorten(r['sub'], 70), fontsize=8, color='#6A6A6A', va='center')
# (2) anomaly heatmap, binned classes
A = dx.pivot_table(index='province_old', columns='year', values='yield_anom_pct').reindex(index=ORDER, columns=YEARS)
a = ax['strip']
a.imshow(np.ma.masked_invalid(A.values), cmap=hs.ANOM_CMAP, norm=hs.ANOM_NORM, aspect='auto')
for (i, j), v in np.ndenumerate(A.values):
    if np.isfinite(v) and v <= -20:
        a.text(j, i + .1, f'{v:.0f}', ha='center', va='center', fontsize=7, color='white', fontweight='semibold')
    elif not np.isfinite(v):
        a.text(j, i, 'no data', ha='center', va='center', fontsize=5, color='#7A7A7A')
E = evp.pivot_table(index='province_old', columns='year', values='ev_documented').reindex(index=ORDER, columns=YEARS)
yy, xx = np.where(E.values == 1); a.scatter(xx - .33, yy - .3, s=9, color=hs.HOUSE['text'], zorder=3)
SM = dx.pivot_table(index='province_old', columns='year', values='flag_small_area', aggfunc='max').reindex(index=ORDER, columns=YEARS)
for i, j in zip(*np.where(SM.fillna(0).astype(bool).values)): a.text(j + .33, i + .28, '◦', ha='center', va='center', fontsize=8, color=hs.HOUSE['text'])
a.set_xticks(range(len(YEARS)), [f"{y}{'*' if y > LAST else ''}" for y in YEARS], fontsize=8, rotation=90)
a.set_yticks(range(len(ORDER)), [f"{p}{' ▲' if COAST[p] else ''}" for p in ORDER], fontsize=9)
a.axhline(COAST.sum() - .5, color='white', lw=4)
a.text(len(YEARS) - .45, COAST.sum() / 2 - .5, 'coastal', rotation=270, va='center', fontsize=8, color='#6A6A6A')
a.text(len(YEARS) - .45, COAST.sum() + (len(ORDER) - COAST.sum()) / 2 - .5, 'inland', rotation=270, va='center', fontsize=8, color='#6A6A6A')
for sp in a.spines.values(): sp.set_visible(False)
a.set_title('Where and when Đông xuân fell below trend · % of each province\'s trend', fontsize=11, loc='left', fontweight='semibold', pad=24)
hs.anomaly_legend(a, loc='lower left', bbox_to_anchor=(0, 1.0), ncol=10, fontsize=6.8, handlelength=1.1, columnspacing=.6, borderaxespad=.2)
a.set_xlabel('● documented drought/salinity season (T05) · ◦ planted area < 5,000 ha, noisy (L06)\n'
             'no data = GSO has no ĐX value · * 2025 preliminary · numbers = losses ≥ 20%', fontsize=7.5, color='#4A4A4A', labelpad=4)
# (3) rank with interval: colour only for the shortlist
a = ax['rank']; r2 = rr.iloc[::-1].reset_index(drop=True)
for i, r in r2.iterrows():
    sel = r.p_top3 >= .8; c = hs.HOUSE['highlight'] if sel else '#8A8A8A'
    a.plot([r.rank_p05, r.rank_p95], [i, i], color=c, lw=3 if sel else 2, solid_capstyle='round', alpha=1 if sel else .75)
    a.scatter(r.rank_median, i, color='white' if not sel else c, edgecolor=hs.HOUSE['text'], s=46, zorder=3, lw=1.2)
    a.text(14.2, i, f'{r.p_top3:.0%}', fontsize=8.5, va='center', ha='left', fontweight='bold' if sel else 'normal')
a.text(14.2, len(r2) - .35, 'P(top 3)', fontsize=7.5, ha='left', color='#6A6A6A')
a.set_yticks(range(len(r2)), [f"{p}{' ▲' if COAST[p] else ''}" for p in r2.province_old], fontsize=9)
a.set_xlim(.5, 15.4); a.invert_xaxis(); a.set_ylim(-.7, len(r2) - .2)
a.axvspan(.5, 3.5, color='#F0F0F0', lw=0); a.text(2, -.55, 'top 3', ha='center', fontsize=7.5, color='#6A6A6A')
a.set_xticks([1, 3, 5, 7, 9, 11, 13]); a.set_xlabel('risk rank (1 = highest) · ○ median · line = 5–95% of runs', fontsize=8.5)
hs.finish_axes(a, 'x')
a.set_title('Which provinces rank highest, and how sure', fontsize=11, loc='left', fontweight='semibold')
# (4) map
a = ax['map']; pc = draw_map(a, rr.set_index('province_old').p_top3.to_dict(), hs.SEQUENTIAL_RISK, 0, 1, labels=rr.head(3).province_old.tolist())
a.set_title('Where they are · P(top 3), old provinces;\nthick lines and CAPITALS = 2025 provinces', fontsize=11, loc='left', fontweight='semibold')
a.set_anchor('N')
cb = fig.colorbar(pc, ax=a, orientation='horizontal', fraction=.04, pad=.02, shrink=.7, panchor=(.5, 1.0)); cb.ax.tick_params(labelsize=7.5)
cb.set_label('share of runs in the top 3', fontsize=8)
box = a.get_subplotspec().get_position(fig)
alt = rr[(rr.p_top3 < .8) & (rr.p_top3 >= .5)]
fig.text(box.x0, box.y0 + .005, textwrap.fill(
    'How the ranking is built (T18): three pillars (hazard, sensitivity, low adaptive capacity), eight indicators, '
    '10,000 runs that vary the weights, the normalisation, the years used and drop one indicator in a quarter of runs. '
    f'Shortlist rule fixed before the results: top 3 in at least 80% of runs. It holds for {", ".join(SHORT) or "no province"}; '
    + (f'{", ".join(f"{p} ({q:.0%})" for p, q in zip(alt.province_old, alt.p_top3))} reach the top 3 in most but not 80% of runs.' if len(alt) else ''),
    62), fontsize=7.8, va='bottom', color=hs.HOUSE['text'], linespacing=1.35,
    bbox=dict(boxstyle='round,pad=0.5', fc='#F7F7F7', ec='#DDDDDD', lw=.6))
# (5) regional strip
a = ax['reg']; yrs = YEARS; v = REG.reindex(yrs); xs = np.arange(len(yrs))   # same columns as the heatmap above
a.bar(xs, v, color=[hs.anomaly_color(x) for x in v], hatch=['///' if x < 0 else '' for x in v], edgecolor='#7A7A7A', lw=.4, width=.8)
for j, y in enumerate(yrs):
    n = int(EV_N.get(y, 0)); a.text(j, (v.iloc[j] if v.iloc[j] < 0 else 0) - .9, f'{v.iloc[j]:+.1f}', ha='center', va='top', fontsize=6.5, color='#4A4A4A')
    if n >= 3: a.text(j, max(v.iloc[j], 0) + .5, f'●{n}', ha='center', fontsize=7.5, color=hs.HOUSE['text'])
a.set_xlim(-.5, len(yrs) - .5); a.set_ylim(min(v.min() - 3, -4), max(v.max() + 2.5, 4))
a.axhline(0, color=hs.HOUSE['text'], lw=.7); a.set_xticks(xs, [f"{y}{'*' if y > LAST else ''}" for y in yrs], rotation=90); a.tick_params(labelsize=8)
a.set_ylabel('% vs trend', fontsize=8); hs.finish_axes(a, 'y')
a.set_title('Whole delta, Đông xuân vs trend (area-weighted, %) · ●n = provinces with a documented event (n ≥ 3)', fontsize=10, loc='left')
title = ACTION_TITLE or 'Season risk monitor · Đông xuân (winter–spring rice), 13 old Mekong Delta provinces, to 2024 (2025 preliminary)'
fig.suptitle(title, x=.01, ha='left', fontsize=16, fontweight='bold')
fig.text(.01, .935, 'v2 · 24/11/2026 · trend = robust LOESS per province (01_data) · ranking = T18 Monte Carlo, 10,000 runs, 13 old provinces (L29)',
         fontsize=9, color='#4A4A4A')
fig.text(.01, .008, 'Sources: GSO (NSO) province × season yields via 01_data; events T05 (documented = ≥1 independent source); ranking T18 (risk_rank.csv); '
         'boundaries Resolution 202/2025/QH15. Association only, not a forecast.', fontsize=7.5, color='#4A4A4A')
hs.export_figure(fig, FIG/'C21_dashboard_v2'); plt.show()
""")

md(r"""
### Second tool (Power BI or Tableau Public) and the 300-word comparison

The cell below writes one tidy extract for the second tool: `report/T15/powerbi_extract.csv` (province × season × year with yield, trend, anomaly, event flag, 2025 province, T18 Demo ranking). Rebuild the page there (v2, 24/11: KPI cards from `pbi_kpi.csv`; the anomaly matrix coloured with the `anom_color` column as *Field value*, so the classes match exactly; the rank interval as a floating stacked bar from `pbi_rank.csv`; the regional strip from `pbi_regional.csv`), save screenshots or a public link in `report/T15/`, then write `comparison_300w.md` yourselves: what was easy, what could not be done (e.g. intervals, diverging scale centred at 0, CVD palette), which tool to hand to the client and why.
""")

code(r"""
ex = (m[['province_old', 'province_new_2025', 'coastal', 'season_short', 'year', 'is_preliminary', 'area_ha', 'production_t',
         'yield_t_ha', 'yield_trend_t_ha', 'yield_anom_pct']]
      .merge(evp[['province_old', 'year', 'ev_documented', 'ev_verified']], on=['province_old', 'year'], how='left')
      .merge(rr[['province_old', 'rank_median', 'rank_p05', 'rank_p95', 'p_top3']], on='province_old', how='left'))
ex['anom_class'] = ex.yield_anom_pct.map(hs.anomaly_bin)
ex['anom_color'] = ex.yield_anom_pct.map(hs.anomaly_color)          # hex colour of the house class: Power BI "Field value" formatting
ex['anom_label'] = ex.anom_class.map(lambda i: hs.ANOM_LABELS[i] if i >= 0 else 'no data')
ex['coastal_mark'] = np.where(ex.coastal.astype(bool), '▲', '')
ex['row_order'] = ex.province_old.map({p: i for i, p in enumerate(ORDER)})
ex.to_csv(BASE/'report'/'T15'/'powerbi_extract.csv', index=False, encoding='utf-8-sig')
print('powerbi_extract.csv:', ex.shape, '| columns:', ', '.join(ex.columns))
# small tables for the other views, so Power BI needs no DAX for them
rk = rr[['province_old', 'rank_median', 'rank_p05', 'rank_p95', 'p_top3']].copy()
rk['label'] = rk.province_old + np.where(rk.p_top3 >= .8, ' ★', '') + np.where(rk.province_old.map(COAST), ' ▲', '')
rk['seg_base'] = rk.rank_p05 - .15                                       # floating bar: transparent base, p05→median, a 0.3-wide marker at the median, median→p95
rk['seg_low'] = (rk.rank_median - .15 - rk.seg_base).clip(lower=0)
rk['seg_mark'] = .3
rk['seg_high'] = (rk.rank_p95 + .15 - (rk.seg_base + rk.seg_low + rk.seg_mark)).clip(lower=0)
rk['sort'] = range(len(rk)); rk['p_top3_pct'] = (100 * rk.p_top3).round(0)
rk.to_csv(BASE/'report'/'T15'/'pbi_rank.csv', index=False, encoding='utf-8-sig')
kp = kpi.rename(columns={'kpi': 'label', 'sub': 'note'}); kp['order'] = range(1, len(kp) + 1)
kp.to_csv(BASE/'report'/'T15'/'pbi_kpi.csv', index=False, encoding='utf-8-sig')
rg = REG.rename('regional_anom_pct').rename_axis('year').reset_index()
rg['anom_color'] = rg.regional_anom_pct.map(hs.anomaly_color); rg['events_documented'] = rg.year.map(EV_N).fillna(0).astype(int)
rg.round(2).to_csv(BASE/'report'/'T15'/'pbi_regional.csv', index=False, encoding='utf-8-sig')
print(rk.round(2).to_string(index=False)); print(kp.to_string(index=False))
""")

md(r"""
## Part B · T21 · 2D vs 3D experiment (results)

Sheet: `evidence/user_tests/T21_experiment.csv` (copy of `T21_experiment_blank.csv` filled during the sessions; one row per participant × view × question; `seconds` timed with a phone stopwatch; `answer` exactly as said). The cell scores answers against the key computed from the same data the maps show (`t21_lowland_admin2025.csv`, % of surface ≤1 m by 2025 province) when that file is present, otherwise it uses the `correct` column (1/0). Brief: ≥5 people outside the team (target 10), counterbalanced order; report honestly even if 3D loses.
""")

code(r"""
f = TESTS/'T21_experiment.csv'
key_src = sorted(BASE.rglob('t21_lowland_admin2025.csv'))
if key_src:
    lw = pd.read_csv(key_src[0]).set_index('province_new_2025').percent_surface_le_1m
    KEY = {'Tỉnh nào có tỷ lệ cao nhất?': lw.idxmax(),
           'Vĩnh Long hay Cần Thơ có tỷ lệ cao hơn?': 'Vĩnh Long' if lw['Vĩnh Long'] > lw['Cần Thơ'] else 'Cần Thơ',
           'Tỷ lệ tại An Giang là bao nhiêu phần trăm?': round(lw['An Giang'], 1)}
    print('answer key:', KEY, '(numeric answers count as correct within ±2 percentage points)')
else:
    KEY = None; print('t21_lowland_admin2025.csv not found: scoring uses the correct column.')
ex21 = pd.read_csv(f) if f.exists() else pd.DataFrame()
ex21 = ex21.dropna(subset=['answer', 'seconds']) if len(ex21) else ex21
if ex21.empty or ex21.participant.nunique() < 5:
    print(f'Waiting for data: {0 if ex21.empty else ex21.participant.nunique()} participants with answers (need ≥5, target 10).')
else:
    def score(r):
        if KEY is None: return float(r.correct)
        k = KEY.get(r.question)
        if isinstance(k, float):
            v = pd.to_numeric(str(r.answer).replace('%', '').replace(',', '.'), errors='coerce'); return float(abs(v - k) <= 2)
        return float(str(r.answer).strip().lower() == str(k).lower())
    ex21['ok'] = ex21.apply(score, axis=1)
    res = ex21.groupby('view').agg(n=('participant', 'nunique'), accuracy=('ok', 'mean'), median_s=('seconds', 'median'))
    pp = ex21.groupby(['participant', 'view']).agg(acc=('ok', 'mean'), sec=('seconds', 'median')).unstack()
    print(res.round(2).to_string()); print('participants faster with 2D:', int((pp.sec['2D'] < pp.sec['3D']).sum()), 'of', len(pp))
    fig, axs = plt.subplots(1, 2, figsize=(9, 3.6))
    for a, col, lab in [(axs[0], 'acc', 'share correct'), (axs[1], 'sec', 'median seconds')]:
        for _, r in pp[col].iterrows(): a.plot([0, 1], [r['2D'], r['3D']], color='#BBBBBB', lw=1)
        a.scatter([0] * len(pp), pp[col]['2D'], color=hs.PALETTE['Sky']); a.scatter([1] * len(pp), pp[col]['3D'], color=hs.HOUSE['highlight'])
        a.set_xticks([0, 1], ['2D map', '3D terrain']); a.set_ylabel(lab); hs.finish_axes(a, 'y')
    fig.suptitle(f'T21 · Same questions on 2D and 3D, n = {len(pp)} (action title: team)', x=.01, ha='left', fontsize=12, fontweight='bold')
    fig.tight_layout(); hs.export_figure(fig, FIG/'T21_experiment_result'); plt.show()
""")

md(r"""
## Part C · T24 · Usability test and improvement log

Protocol: `evidence/user_tests/T24_test_protocol.md`. Sheet: `T24_test_results.csv` (one row per participant × task). Improvement log: `report/improvement_log.csv` (≥8 changes v1 → v2, each with evidence). Brief: ≥5 people outside the team, ≥1 who works in agriculture; tasks, success, time, think-aloud, five-second test.
""")

code(r"""
f = TESTS/'T24_test_results.csv'
t24 = pd.read_csv(f) if f.exists() else pd.DataFrame()
t24 = t24.dropna(subset=['success']) if len(t24) else t24
if t24.empty or t24.participant.nunique() < 5:
    print(f'Waiting for data: {0 if t24.empty else t24.participant.nunique()} participants (need ≥5, ≥1 in agriculture).')
else:
    s = t24.groupby('task_id').agg(n=('participant', 'nunique'), success=('success', 'mean'), median_s=('seconds', 'median'),
                                   errors=('errors', 'sum'))
    print(s.round(2).to_string()); print('agriculture participants:', t24[t24.agri_background.eq(1)].participant.nunique())
    fig, a = plt.subplots(figsize=(8, .45 * len(s) + 1.2))
    a.barh(s.index, s.success, color=[hs.HOUSE['highlight'] if v < .8 else hs.PALETTE['Sky'] for v in s.success])
    for i, (t, r) in enumerate(s.iterrows()): a.text(r.success + .01, i, f'{r.success:.0%} · {r.median_s:.0f}s', va='center', fontsize=8)
    a.set_xlim(0, 1.15); a.invert_yaxis(); hs.finish_axes(a, 'x'); a.set_xlabel('task success rate (ember = below 80%)')
    a.set_title(f'T24 · Usability tasks, n = {t24.participant.nunique()} (action title: team)', loc='left', fontsize=12)
    fig.tight_layout(); hs.export_figure(fig, FIG/'T24_usability'); plt.show()
log = pd.read_csv(BASE/'report'/'improvement_log.csv')
print(f'improvement_log: {len(log)} changes; by evidence type:', log.evidence_type.value_counts().to_dict())
""")

md(r"""
## Part D · T25 · Vietnamese chart, alt text and risk message (C23)

For local audiences (extension officers, cooperatives): ĐX yield vs trend in the three provinces that the T18 Demo ranks highest, Vietnamese labels and decimal comma. The alt text below is a **factual draft generated from the same numbers**: the team checks and edits it (and writes the title). The early-warning message is written by the team in `report/T25/risk_message_v1.md` and tested with ≥2 people from rural backgrounds (`evidence/user_tests/T25_message_test.csv`); AI may only help translate (log it).
""")

code(r"""
TOP = rr.head(3).province_old.tolist(); YRS = list(range(2010, LAST + 1))
fig, axs = plt.subplots(1, 3, figsize=(13, 3.8), sharey=True)
alt = []
for a, p in zip(axs, TOP):
    s = dx[(dx.province_old == p) & dx.year.isin(YRS)].set_index('year').yield_anom_pct.reindex(YRS)
    sm = dx[(dx.province_old == p) & dx.year.isin(YRS)].set_index('year').flag_small_area.reindex(YRS).fillna(False)
    ev = set(evp[(evp.province_old == p) & (evp.ev_documented == 1)].year)
    a.bar(YRS, s.clip(-40, 40), color=[hs.anomaly_color(v) for v in s.fillna(0)], width=.75,
          hatch=['///' if v < 0 else '' for v in s.fillna(0)], edgecolor='#9A9A9A', linewidth=.3)
    for y in YRS:
        if y in ev: a.text(y, 37, '▼', ha='center', fontsize=8)
        if sm[y]: a.text(y, (s[y] if s[y] > 0 else 0) + 2, '◦', ha='center', fontsize=9)
        if pd.isna(s[y]): a.text(y, 1, '·', ha='center', color='#9A9A9A')
        elif s[y] < -40: a.text(y, -38, hs.format_number(s[y], 0, 'vi'), ha='center', fontsize=7, color='white', rotation=90, va='bottom')
    a.axhline(0, color=hs.HOUSE['text'], lw=.7); a.set_ylim(-42, 42); a.set_title(p, fontsize=11, loc='left')
    if s.isna().any(): a.text(YRS[0], 30, textwrap.fill('Không có số liệu ĐX: ' + ', '.join(str(y) for y in YRS if pd.isna(s[y])), 34), fontsize=7.5, color='#6A6A6A', va='top')
    a.set_xticks(YRS[::2], [str(y) for y in YRS[::2]], fontsize=8); hs.finish_axes(a, 'y')
    a.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: hs.format_number(v, 0, 'vi') + '%'))
    lo = s.idxmin(); miss = [y for y in YRS if pd.isna(s[y])]
    alt.append(f'{p}: thấp nhất năm {lo} ({hs.format_number(s[lo], 1, "vi")}% so với xu hướng); '
               f'năm có ghi nhận hạn/mặn: {", ".join(map(str, sorted(y for y in ev if y in YRS))) or "không"}'
               + (f'; không có số liệu năm {", ".join(map(str, miss))}' if miss else '')
               + (f'; năm diện tích dưới 5.000 ha (số liệu nhiễu): {", ".join(str(y) for y in YRS if sm[y])}' if sm.any() else '') + '.')
axs[0].set_ylabel('Năng suất so với xu hướng')
fig.suptitle('Năng suất lúa Đông Xuân so với mức bình thường, 2010–' + str(LAST) + ' (tiêu đề hành động: nhóm viết)', x=.01, ha='left', fontsize=13, fontweight='bold')
fig.text(.01, -.04, 'Cột nâu có gạch = thấp hơn xu hướng (nâu đậm nhất = mất trên 50%), cột xanh ngọc = cao hơn (thang màu chung của nhóm); ▼ = năm có ghi nhận hạn hoặc xâm nhập mặn (≥1 nguồn độc lập); ◦ = diện tích gieo trồng dưới 5.000 ha (số liệu dễ nhiễu); cột cắt ở ±40% và ghi số thật. '
         'Nguồn: Tổng cục Thống kê (NSO), xử lý bởi nhóm P12. Đây là liên hệ, không phải dự báo.', fontsize=8)
fig.tight_layout(); hs.export_figure(fig, FIG/'C23_vn_chart'); plt.show()
alt_txt = ('Bản nháp alt text (nhóm kiểm và sửa):\n\nBiểu đồ cột gồm 3 khung nhỏ cho ' + ', '.join(TOP) + f', trục ngang là năm 2010–{LAST}, '
           'trục dọc là phần trăm năng suất lúa vụ Đông Xuân cao hơn hoặc thấp hơn mức xu hướng của tỉnh. ' + ' '.join(alt))
(BASE/'report'/'T25'/'alt_text_vi.md').write_text(alt_txt + '\n', encoding='utf-8'); print(alt_txt)
f = TESTS/'T25_message_test.csv'
mt = pd.read_csv(f).dropna(subset=['paraphrase']) if f.exists() else pd.DataFrame()
print(f'T25 message test: {mt.participant.nunique() if len(mt) else 0} people tested (need ≥2 from rural backgrounds).')
""")

md(r"""
### Constraint card: "readable on a phone held at arm's length" (C23m, team choice 24/11)

The lecturer left checkpoint-type choices to the team, so the team chose this card from the brief's own examples (§6.1) because the risk message reaches farmers through Zalo on a phone. It is applied to the Vietnamese chart (C23). Design changes the card forced, for the team to explain in the report: one province per image instead of three; portrait 1080 × 1350 px (4:5, fills a phone screen in Zalo/Facebook); text ≥ 30 px at that size and only five words in the axis; no legend (the two colours are named in the subtitle); only losses ≥ 10% carry a number; years every two; the source line kept but small. Test it as the T25 testers will see it: on a phone, at arm's length, five seconds.
""")
code(r"""
for p in list(dict.fromkeys(SHORT + TOP[:2])):   # the shortlisted province first, then the top two by median rank
    s = dx[(dx.province_old == p) & dx.year.isin(YRS)].set_index('year').yield_anom_pct.reindex(YRS)
    ev = set(evp[(evp.province_old == p) & (evp.ev_documented == 1)].year)
    fig, a = plt.subplots(figsize=(10.8, 13.5), dpi=100)                 # 1080 × 1350 px
    fig.subplots_adjust(left=.13, right=.96, top=.76, bottom=.14)
    v = s.fillna(0).clip(-60, 40)
    a.bar(YRS, v, color=[hs.anomaly_color(x) for x in s.fillna(0)], hatch=['///' if x < 0 else '' for x in s.fillna(0)],
          edgecolor='#7A7A7A', linewidth=.6, width=.78)
    for y in YRS:
        if pd.notna(s[y]) and s[y] <= -10:
            a.text(y, max(v[y], -58) - 2, hs.format_number(s[y], 0, 'vi') + '%', ha='center', va='top', fontsize=20, fontweight='bold', color=hs.HOUSE['text'])
        if y in ev: a.text(y, 37, '▼', ha='center', fontsize=20, color=hs.HOUSE['text'])
    a.axhline(0, color=hs.HOUSE['text'], lw=1.5); a.set_ylim(min(-25, v.min() - 14), 42)
    a.set_xticks(YRS[::2], [str(y) for y in YRS[::2]], fontsize=22); a.tick_params(axis='y', labelsize=20)
    a.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: hs.format_number(x, 0, 'vi') + '%'))
    for sp in ['top', 'right']: a.spines[sp].set_visible(False)
    a.grid(axis='y', color='#E5E5E5'); a.set_axisbelow(True)
    fig.text(.06, .945, p + ' · lúa Đông Xuân', fontsize=44, fontweight='bold', color=hs.HOUSE['text'], va='top')
    fig.text(.06, .893, '(tiêu đề hành động: nhóm viết)', fontsize=26, color='#6A6A6A', va='top')
    fig.text(.06, .85, 'Năng suất so với mức bình thường của tỉnh.\nCột nâu = thấp hơn · ▼ = năm có hạn, mặn', fontsize=27, color=hs.HOUSE['text'], linespacing=1.35, va='top')
    fig.text(.06, .045, 'Nguồn: Tổng cục Thống kê; nhóm P12 (UEH). Liên hệ quá khứ, không phải dự báo.', fontsize=17, color='#6A6A6A')
    hs.export_figure(fig, FIG/f'C23m_phone_{p.replace(" ", "_")}'); plt.close(fig)
    print('C23m written for', p)
""")

nb = nbf.v4.new_notebook(); nb.cells = CELLS
nb.metadata = {'kernelspec': {'name': 'python3', 'display_name': 'Python 3', 'language': 'python'}, 'language_info': {'name': 'python'}}
out = Path(sys.argv[1]) / 'notebooks' / '07_dashboard_eval.ipynb'
nbf.write(nb, out); print('wrote', out, len(CELLS), 'cells')
