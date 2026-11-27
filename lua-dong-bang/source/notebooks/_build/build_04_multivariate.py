"""Builds notebooks/04_multivariate.ipynb (M7, T20). Run: python build_04_multivariate.py <Final Project folder>"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from nbcommon import Book, SETUP

b = Book()
b.md(r"""
# P12 Salt and Rice · 04_multivariate (M7, T20)

| Item | Content |
|---|---|
| Module | M7 Many dimensions: C07 heatmap (province × year), C04 treemap (2025 province → old province → season), C11 parallel coordinates (province profiles by T17 segment) |
| Owner | Hân (T20 lead), Thư (support) |
| Inputs | `data/clean/master_long.csv`, `event_panel.csv`, `crosswalk_2025.csv`, `gso_rice_long.csv`; `data/derived/province_features.csv`, `province_clusters.csv` (03 Part A); the 2025-province panel and T18 client ranking are rebuilt here by `notebooks/p12_admin2025.py` and `notebooks/t18_admin2025.py` |
| Outputs | `report/figures/C07_anomaly_heatmap`, `C04_treemap` (PNG + PDF, interactive `.html`), `C11_parallel_coordinates`; `data/derived/P12_panel_admin2025_QA.csv`, `t18_risk_admin2025.csv`, `t18_admin2025_inputs.csv` |
| Revised 23/11/2026 | By Đ.Minh with an AI assistant (log it). The 19/11 version: (1) read two derived files that no notebook wrote, so it failed from a fresh folder; (2) used colour maps outside the house style (BrBG, YlGnBu, default cycle); (3) wrote to `report/` instead of `report/figures/`; (4) its "parallel coordinates" showed 3 risk pillars for 5 merged provinces, while M7 asks for the province features of the 13 provinces coloured by cluster; (5) the treemap had no old-province level, so the 2025 merger could not be read from it; (6) `06_story` carried a copy of this code. Kept from 19/11: the idea of seriating rows by profile, the comparable-province rule for the 2025 panel. |
| Team writes | action titles, the seriation rationale, what each chart shows (brief §10) |
""")
b.code(SETUP)
b.code(r"""
# Rebuild the 2025-province panel and the T18 client ranking (both used by 06_story and the dashboard v2)
import runpy
sys.path.insert(0, str(NB))
import p12_admin2025
panel = p12_admin2025.build_panel(BASE)
panel.to_csv(DER / 'P12_panel_admin2025_QA.csv', index=False, encoding='utf-8-sig')
os.environ['P12_BASE'] = str(BASE)
runpy.run_path(str(NB / 't18_admin2025.py'), run_name='__main__')
print('panel rows:', len(panel), '| comparable whole-province rows:', int(panel.comparable_whole_province.sum()))
""")
b.code(r"""
m = pd.read_csv(CLEAN / 'master_long.csv'); m['is_preliminary'] = m.is_preliminary.astype(bool); m['flag_small_area'] = m.flag_small_area.astype(bool)
evp = pd.read_csv(CLEAN / 'event_panel.csv')
pdim = pd.read_csv(CLEAN / 'province_dim.csv').set_index('province_old'); COAST = pdim.coastal.astype(bool)
feat = pd.read_csv(DER / 'province_features.csv').set_index('province_old')
seg = pd.read_csv(DER / 'province_clusters.csv').set_index('province_old').segment
SEG_COLORS = dict(zip('ABC', hs.CATEGORICAL))
dx = m[(m.season_short == 'ĐX') & ~m.is_preliminary & m.year.between(2004, 2024)]
print(seg.value_counts().to_dict())
""")
b.md(r"""
## C07 · Đông xuân yield anomaly, province × year (heatmap)

**Task (T02):** identify province × year patterns of yield anomaly. **Idiom:** heatmap with the house anomaly scale: 10 classes, brown = below trend, jade = above, darkest brown = near-total loss (< −50%); every cell ≤ −20% prints its value, so a −99% collapse is not read as just another bad year (changed 24/11; the old ±20 clip hid it). **Seriation:** rows grouped by the T17 segment, and within a segment by mean anomaly; a distance-to-sea order was not possible because the data carry only a coastal flag. Dots = documented drought/salinity year (T05); ◦ = planted area < 5,000 ha (noisy, L06); grey = no GSO value. 2004–2024 because Cần Thơ/Hậu Giang split in 2004 and 2025 is preliminary. **Why this idiom / action title:** team (Hân).
""")
b.code(r"""
YEARS = list(range(2004, 2025))
A = dx.pivot_table(index='province_old', columns='year', values='yield_anom_pct').reindex(columns=YEARS)
order = (A.mean(axis=1).rename('mean').to_frame().join(seg).sort_values(['segment', 'mean']).index.tolist())
A = A.loc[order]
E = evp.pivot_table(index='province_old', columns='year', values='ev_documented').reindex(index=order, columns=YEARS)
S = dx.pivot_table(index='province_old', columns='year', values='flag_small_area', aggfunc='max').reindex(index=order, columns=YEARS)
fig, ax = plt.subplots(figsize=(12.5, 5.6), layout='constrained')
im = ax.imshow(np.ma.masked_invalid(A.values), cmap=hs.ANOM_CMAP, norm=hs.ANOM_NORM, aspect='auto')
for (i, j), v in np.ndenumerate(A.values):
    if np.isfinite(v) and v <= -20:   # print the size of every serious loss, so −99% is not read as one more dark cell
        ax.text(j, i + .12, f'{v:.0f}', ha='center', va='center', fontsize=7, fontweight='semibold', color='white')
yy, xx = np.where(E.values == 1); ax.scatter(xx - .28, yy - .26, s=10, color=hs.HOUSE['text'], edgecolor='white', lw=.4, zorder=3)   # top-left corner, never on the number
yy, xx = np.where(S.fillna(0).astype(bool).values); ax.scatter(xx + .3, yy - .28, s=14, facecolors='none', edgecolors=hs.HOUSE['text'], lw=.7, zorder=3)
ax.set_xticks(range(len(YEARS)), YEARS, rotation=90, fontsize=8.5)
ax.set_yticks(range(len(order)), [f"{p}{' ▲' if COAST[p] else ''}" for p in order], fontsize=9.5)
prev = None
for i, p in enumerate(order):
    if seg[p] != prev:
        if prev is not None: ax.axhline(i - .5, color='white', lw=3)
        n = int((seg == seg[p]).sum()); ax.text(len(YEARS) - .3, i - .5 + n / 2, f'segment {seg[p]}', va='center', fontsize=9, color=hs.HOUSE['text'])
        prev = seg[p]
for s_ in ax.spines.values(): s_.set_visible(False)
hs.anomaly_legend(ax, loc='upper center', bbox_to_anchor=(.5, -.13), ncol=10, fontsize=7.5, title='Đông xuân yield vs trend, % (brown, hatched in the legend = below trend; values printed where ≤ −20%)', title_fontsize=8)
ax.set_title('C07 · Đông xuân yield vs trend by province and year, 2004–2024 (action title: team)', fontsize=13, fontweight='bold')
fig.text(.01, -.01, '● documented drought/salinity year (T05) · ◦ planted area < 5,000 ha (L06) · grey = no GSO value · ▲ coastal. '
         'Rows grouped by T17 segment, then by mean anomaly. Source: GSO via 01_data; anomaly vs province trend (T16).', fontsize=8, va='top')
hs.export_figure(fig, FIG / 'C07_anomaly_heatmap'); plt.show()
print(A.round(1).to_string())
""")
b.md(r"""
## C04 · Production 2024: 2025 province → old province → season (treemap)

**Task (T02):** summarise production shares from the 2025 province to the old province to the season. **Idiom:** treemap; area = production 2024 (official), colour = that season's yield anomaly (house diverging scale). The 2025 level shows the merger, the old-province level keeps the series the analysis uses. Long An is shown under Tây Ninh but is only part of it (L04). Static version for the report (squarified layout) and an interactive version (`C04_treemap.html`). **Why / action title:** team.
""")
b.code(r"""
def squarify(values, x, y, w, h):
    # Squarified treemap (Bruls, Huizing & van Wijk 2000): rectangles for values (sorted descending) inside x, y, w, h.
    vals = list(values); total = sum(vals); out = []
    if total <= 0: return [(x, y, 0, 0)] * len(vals)
    vals = [v * w * h / total for v in vals]
    def worst(row, side):
        s = sum(row); return max(max(side * side * r / (s * s), (s * s) / (side * side * r)) for r in row)
    i = 0
    while i < len(vals):
        side = min(w, h); row = [vals[i]]; i += 1
        while i < len(vals) and worst(row + [vals[i]], side) <= worst(row, side):
            row.append(vals[i]); i += 1
        s = sum(row)
        if w >= h:
            cw = s / h; cy = y
            for r in row: out.append((x, cy, cw, r / cw)); cy += r / cw
            x += cw; w -= cw
        else:
            ch = s / w; cx = x
            for r in row: out.append((cx, y, r / ch, ch)); cx += r / ch
            y += ch; h -= ch
    return out

t = m[(m.year == 2024) & ~m.is_preliminary & m.production_t.gt(0)][['province_new_2025', 'province_old', 'season_short', 'production_t', 'yield_anom_pct']]
new_tot = t.groupby('province_new_2025').production_t.sum().sort_values(ascending=False)
fig, ax = plt.subplots(figsize=(13, 7.2), layout='constrained')
norm = hs.anomaly_norm(20)
for (nx, ny, nw, nh), pn in zip(squarify(new_tot.values, 0, 0, 100, 60), new_tot.index):
    old_tot = t[t.province_new_2025 == pn].groupby('province_old').production_t.sum().sort_values(ascending=False)
    pad = .5
    for (ox, oy, ow, oh), po in zip(squarify(old_tot.values, nx + pad, ny + pad + 3.2, nw - 2 * pad, nh - 2 * pad - 3.2), old_tot.index):
        ss = t[(t.province_old == po)].set_index('season_short').reindex(['ĐX', 'HT+TĐ', 'Mùa']).dropna(subset=['production_t'])
        for (sx, sy, sw, sh), (sn, r) in zip(squarify(ss.production_t.values, ox, oy, ow, oh), ss.iterrows()):
            c = hs.anomaly_color(r.yield_anom_pct)
            ax.add_patch(Rectangle((sx, sy), sw, sh, facecolor=c, edgecolor='white', lw=.8, hatch='///' if r.yield_anom_pct < 0 else None))
            if sw > 3.2 and sh > 2.2:
                ax.text(sx + .4, sy + .4, f'{sn}', fontsize=7.5, va='top', color=hs.HOUSE['text'])
        ax.add_patch(Rectangle((ox, oy), ow, oh, fill=False, edgecolor=hs.HOUSE['text'], lw=1.1))
        if ow > 6 and oh > 4:
            ax.text(ox + ow / 2, oy + oh / 2, f'{po}\n{old_tot[po] / 1e6:.2f} Mt', ha='center', va='center', fontsize=8.5, fontweight='semibold',
                    bbox=dict(boxstyle='round,pad=0.2', fc='white', ec='none', alpha=.8))
    ax.add_patch(Rectangle((nx, ny), nw, nh, fill=False, edgecolor=hs.HOUSE['text'], lw=2.4))
    ax.text(nx + .8, ny + .6, f'{pn} · {new_tot[pn] / 1e6:.1f} Mt' + (' (Long An only)' if pn == 'Tây Ninh' else ''), fontsize=10,
            fontweight='bold', va='top', color=hs.HOUSE['text'])
ax.set_xlim(0, 100); ax.set_ylim(60, 0); ax.axis('off')
hs.anomaly_legend(ax, loc='upper center', bbox_to_anchor=(.5, .0), ncol=10, fontsize=7.5, title='season yield vs trend, % (hatched = below trend)', title_fontsize=8)
ax.set_title('C04 · Rice production 2024 by 2025 province, old province and season (action title: team)', fontsize=13, fontweight='bold')
fig.text(.01, -.01, 'Area = production 2024 (tonnes). Colour = that season\'s yield anomaly; hatched = below trend. Thick frame = 2025 province, thin frame = old province. '
         'Source: GSO via 01_data; crosswalk Resolution 202/2025/QH15.', fontsize=8, va='top')
hs.export_figure(fig, FIG / 'C04_treemap'); plt.show()

import plotly.express as px
tt = t.assign(production_kt=t.production_t / 1000, anomaly=t.yield_anom_pct.round(1))
fig_ = px.treemap(tt, path=['province_new_2025', 'province_old', 'season_short'], values='production_kt', color='anomaly',
                  color_continuous_scale=hs.anomaly_plotly()['colorscale'], range_color=(-100, 40),
                  labels={'production_kt': 'Sản lượng (nghìn tấn)', 'anomaly': 'So với xu hướng (%)'},
                  title='C04 · Sản lượng lúa 2024: tỉnh mới → tỉnh cũ → vụ (màu: năng suất so với xu hướng)')
fig_.update_layout(margin=dict(t=60, b=10, l=10, r=10))
hs.write_plotly_html(fig_, FIG / 'C04_treemap.html')
print(new_tot.div(1e6).round(2).to_string())
""")
b.md(r"""
## C11 · Province profiles across the T17 features (parallel coordinates)

**Task (T02):** compare provinces across trend, volatility, climate anomalies and season shares. **Idiom:** parallel coordinates; each line = one old province, standardised (z) values of the five T17 features, colour = T17 segment, solid = coastal, dashed = inland. **Axis order:** chosen so that adjacent axes have the strongest correlations (greedy order printed below), which keeps crossings readable. **Why / action title:** team.
""")
b.code(r"""
FEATURES = ['yield_trend', 'log_vol_dx', 'dry_share_dx', 'share_dx', 'share_mua']
NAMES = {'yield_trend': 'Yield trend\n(t/ha per year)', 'log_vol_dx': 'ĐX volatility\n(log SD of anomaly)', 'dry_share_dx': 'Dry ĐX seasons\n(SPEI-3 ≤ −1)',
         'share_dx': 'ĐX share of\nplanted area', 'share_mua': 'Mùa share of\nplanted area'}
Z = (feat[FEATURES] - feat[FEATURES].mean()) / feat[FEATURES].std(ddof=0)
C = Z.corr().abs()
axes = [C.sum().idxmax()]
while len(axes) < len(FEATURES):
    axes.append(max([f for f in FEATURES if f not in axes], key=lambda f: C.loc[axes[-1], f]))
print('axis order:', axes, '| adjacent |r|:', [round(C.loc[a, b_], 2) for a, b_ in zip(axes, axes[1:])])
fig, ax = plt.subplots(figsize=(12, 6), layout='constrained')
x = np.arange(len(axes))
for p, r in Z[axes].iterrows():
    ax.plot(x, r.values, color=SEG_COLORS[seg[p]], lw=2.2 if seg[p] != 'A' else 1.6, ls='-' if COAST[p] else '--', alpha=.95, marker='o', ms=4)
ends = Z[axes[-1]]
pos = hs.spread_labels(ends.values, .24)
for (p, v), yv in zip(ends.items(), pos):
    ax.plot([x[-1], x[-1] + .1], [v, yv], color='#B0B0B0', lw=.6)
    ax.text(x[-1] + .12, yv, f'{p} ({seg[p]})', va='center', fontsize=8.5, color=hs.HOUSE['text'])
top, bot = Z[axes].max().max() + .45, Z[axes].min().min() - .45
for xi, f in zip(x, axes):
    ax.axvline(xi, color=hs.HOUSE['text'], lw=.8)

ax.set_xticks(x, [f'{NAMES[f]}\nraw {feat[f].min():.2f} – {feat[f].max():.2f}' for f in axes], fontsize=9.5); ax.set_xlim(-.2, len(axes) - .3)
ax.set_ylim(bot - .35, top + .35); ax.tick_params(axis='x', pad=6, length=0)
ax.set_ylabel('standardised value (z)'); ax.axhline(0, color=hs.HOUSE['grid'], lw=1, zorder=0)
for s_ in ['top', 'right', 'bottom']: ax.spines[s_].set_visible(False)
ax.legend(handles=[Line2D([], [], color=SEG_COLORS[s], lw=2.2, label=f'segment {s} (n = {(seg == s).sum()})') for s in sorted(SEG_COLORS)]
          + [Line2D([], [], color=hs.HOUSE['text'], ls='-', label='coastal'), Line2D([], [], color=hs.HOUSE['text'], ls='--', label='inland')],
          loc='lower left', bbox_to_anchor=(0, 1.02), ncol=5, frameon=False)
ax.set_title('C11 · Province profiles on the five T17 features, 2004–2024 (action title: team)', fontsize=13, fontweight='bold', pad=28)
fig.text(.01, -.01, 'raw = range of the unstandardised feature across the 13 provinces. Segments from 03_structure Part A (k-means, k = 3). '
         'Source: data/derived/province_features.csv (GSO, ERA5 SPEI-3).', fontsize=8, va='top')
hs.export_figure(fig, FIG / 'C11_parallel_coordinates'); plt.show()
""")
b.code(r"""
for f in ['C07_anomaly_heatmap', 'C04_treemap', 'C11_parallel_coordinates']:
    assert (FIG / f'{f}.png').exists() and (FIG / f'{f}.pdf').exists(), f
assert (FIG / 'C04_treemap.html').exists() and (DER / 't18_risk_admin2025.csv').exists()
print('04_multivariate outputs written to', FIG)
""")
b.write(Path(sys.argv[1]) / 'notebooks' / '04_multivariate.ipynb')
