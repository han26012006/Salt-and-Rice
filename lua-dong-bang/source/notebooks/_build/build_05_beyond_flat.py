"""Builds notebooks/05_beyond_flat.ipynb (M8, T21). Run: python build_05_beyond_flat.py <Final Project folder>"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from nbcommon import Book, SETUP

b = Book()
b.md(r"""
# P12 Salt and Rice · 05_beyond_flat (M8, T21)

| Item | Content |
|---|---|
| Module | M8 Beyond the flat screen: a real 3D terrain view of the delta (C14) and its best 2D alternative (C13: flat elevation map + ranked low-land shares), plus the 2D-vs-3D experiment sheet (results: C15 in `07_dashboard_eval` Part B) |
| Owner | Tín (T21 lead), Thư (support) |
| Client question | "Which provinces are most at risk?" — here: which provinces are most low-lying, so that a salinity or flood event reaches more of their land |
| Data | `data/raw/dem/openmeteo_elevation_grid_0p05deg_2026-11-24.csv` (Copernicus GLO-90 via Open-Meteo, 2,703 points, 0.05°); province statistics from the full-resolution GLO-30 in `data/clean/province_dim.csv` (check); 13 pre-2025 provinces (`P12_Admin_Pre2025.geojson`, team boundary decision L29) |
| Outputs | `report/figures/C13_lowland_2d` (PNG + PDF + `.html`), `C14_terrain_3d` (PNG + PDF + `.html`); `data/derived/t21_lowland_old13.csv`; `evidence/user_tests/T21_experiment_v3_blank.csv` |
| Revised 25/11/2026 | By Đ.Minh with an AI assistant (log it). v2 drew the share of low land as the *height* of flat province blocks, which is not terrain (reviewer feedback 24/11). v3 uses a real elevation surface, the same grid in 2D and 3D, the 13 old provinces of the analysis, and a new question set whose answers agree across two DEMs (GLO-90 grid and GLO-30 statistics). The v2 blank sheets were never filled, so no data are lost. |
| Team writes | why 3D does or does not help, the experiment conclusion (honest even if 3D loses) |

**Data caveat (L10).** Copernicus GLO-30/90 are surface models (trees, buildings). In the delta they read high: Minderhoud et al. (2019, *Nature Communications* 10:3847) put the mean elevation near 0.8 m above local sea level, against about 2.6 m in global DEMs. Absolute heights here are therefore too high; only the *ranking* of provinces is used, and the threshold is "≤ 2 m in the surface model" (≈ the lowest land once the bias is removed). The grid holds point samples every ~5.5 km, not cell means, so small provinces have few points (n is printed).
""")
b.code(SETUP)
b.code(r"""
from matplotlib.path import Path as PolygonPath
import plotly.graph_objects as go
geo = json.loads((CLEAN / 'P12_Admin_Pre2025.geojson').read_text(encoding='utf-8'))
dem = pd.read_csv(DATA / 'raw' / 'dem' / 'openmeteo_elevation_grid_0p05deg_2026-11-24.csv')
assert len(dem) == 2703 and dem.elevation_m.sum() == 11059          # integrity check written in the raw README
lons, lats = np.sort(dem.lon.unique()), np.sort(dem.lat.unique())
Z = dem.pivot(index='lat', columns='lon', values='elevation_m').loc[lats, lons].to_numpy(float)
xx, yy = np.meshgrid(lons, lats); pts = np.column_stack([xx.ravel(), yy.ravel()])
owner = np.full(len(pts), None, dtype=object); rings = {}
for f in geo['features']:
    name = f['properties']['province_old']; g_ = f['geometry']
    polys = g_['coordinates'] if g_['type'] == 'MultiPolygon' else [g_['coordinates']]
    rings[name] = [np.array(p[0]) for p in polys]
    for shell, *holes in polys:
        m = PolygonPath(shell).contains_points(pts)
        for h in holes: m &= ~PolygonPath(h).contains_points(pts)
        owner[m] = name
OWN = owner.reshape(Z.shape); LAND = OWN != None
ZL = np.where(LAND, Z, np.nan)                                       # the 13 provinces only
d = pd.DataFrame({'province_old': owner, 'z': Z.ravel()}).dropna(subset=['province_old'])
dim = pd.read_csv(CLEAN / 'province_dim.csv').set_index('province_old')
low = (d.groupby('province_old').z.agg(n_points='size', share_le_1m=lambda s: (s <= 1).mean(), share_le_2m=lambda s: (s <= 2).mean(),
                                        median_m='median')
        .join(dim[['share_le_1p0m', 'share_le_2p0m', 'elev_median_m']].rename(columns=lambda c: 'glo30_' + c))
        .sort_values('share_le_2m', ascending=False))
rho2 = low[['share_le_2m', 'glo30_share_le_2p0m']].corr('spearman').iloc[0, 1]
rho1 = low[['share_le_1m', 'glo30_share_le_1p0m']].corr('spearman').iloc[0, 1]
print(low.round(3).to_string())
print(f'\nRank agreement with full-resolution GLO-30 (Spearman): share ≤ 2 m ρ = {rho2:.2f}; share ≤ 1 m ρ = {rho1:.2f}')
""")
b.md(r"""
**Why "≤ 2 m" and not "≤ 1 m".** With point samples, the ≤ 1 m share is dominated by a few points on rivers and canals that the DEM returns as 0, and it ranks provinces differently from the full-resolution GLO-30 (ρ printed above, ≈ 0.6). The ≤ 2 m share agrees well (ρ ≈ 0.86), so the views and the experiment use ≤ 2 m. Both columns are kept in `t21_lowland_old13.csv`.

## Shared encoding of C13 and C14

Five elevation classes on the house *water* ramp, darker = lower (the task is about low land, so the eye goes to the darkest areas): ≤ 1 m, 1–2 m, 2–3 m, 3–5 m, and > 5 m in a neutral sand colour (land that is not low; the Thất Sơn and Hà Tiên hills reach 401 m and are cut at 6 m in 3D). Outside the 13 provinces: blank.
""")
b.code(r"""
EBINS = [-10, 1, 2, 3, 5, 1e4]
ECOLS = [hs.RAMP_RIVER[6], hs.RAMP_RIVER[4], hs.RAMP_RIVER[2], hs.RAMP_RIVER[1], '#E3D9BF']
ELABS = ['≤ 1 m', '1–2 m', '2–3 m', '3–5 m', '> 5 m']
from matplotlib.colors import ListedColormap, BoundaryNorm
ECMAP = ListedColormap(ECOLS); ECMAP.set_bad('white'); ENORM = BoundaryNorm(EBINS, len(ECOLS))
# The surface model has single-point spikes (tree rows, houses, canals returned as 0). For the two MAP views only, a 3×3
# median within the 13 provinces removes them; statistics in (b) and the dot plot use the raw points.
from scipy.ndimage import generic_filter
ZS = generic_filter(np.where(LAND, Z, np.nan), np.nanmedian, size=3, mode='constant', cval=np.nan)
ZS = np.where(LAND, ZS, np.nan)
ECLASS = np.where(LAND, np.digitize(ZS, EBINS[1:-1], right=True), np.nan)   # 0..4, what both maps show
disp = pd.DataFrame({'province_old': OWN[LAND], 'zs': ZS[LAND]}).groupby('province_old').zs.apply(lambda s: (s <= 2).mean())
low['shown_share_le_2m'] = disp
low.round(3).to_csv(DER / 't21_lowland_old13.csv')
def label_point(name):
    ring = max(rings[name], key=len); m = OWN == name
    cx, cy = xx[m].mean(), yy[m].mean(); k = np.argmin((xx[m] - cx) ** 2 + (yy[m] - cy) ** 2)
    return xx[m][k], yy[m][k]
LABEL_XY = {n: label_point(n) for n in rings}
""")
b.md(r"""
## C13 · Best 2D alternative: flat elevation map + ranked low-land share

**Task (T02/T21):** identify the most low-lying provinces. **Idiom:** (a) raster map with province outlines and the same five classes as the 3D view (used in the experiment); (b) dot plot of the share of points ≤ 2 m per province, sorted, with the full-resolution GLO-30 value as a hollow check mark. Position on a common scale answers "which province is lowest?" more accurately than colour or height. **Action title:** team (Tín).
""")
b.code(r"""
fig, ax = plt.subplot_mosaic([['map', 'dot']], figsize=(13.5, 7.2), width_ratios=[1.35, 1], layout='constrained')
a = ax['map']; dx = (lons[1] - lons[0]) / 2
a.imshow(np.ma.masked_invalid(ZS), cmap=ECMAP, norm=ENORM, origin='lower', interpolation='nearest',
         extent=[lons[0] - dx, lons[-1] + dx, lats[0] - dx, lats[-1] + dx])
for n, rs in rings.items():
    for r in rs: a.plot(r[:, 0], r[:, 1], color='white', lw=1.6); a.plot(r[:, 0], r[:, 1], color=hs.HOUSE['text'], lw=.5)
    x, y = LABEL_XY[n]
    a.text(x, y, n, ha='center', va='center', fontsize=8.5, fontweight='semibold', color=hs.HOUSE['text'],
           bbox=dict(boxstyle='round,pad=.18', fc='white', ec='none', alpha=.85))
a.set_aspect('equal'); a.set_xlim(104.35, 106.95); a.set_ylim(8.5, 11.2); a.axis('off')
from matplotlib.patches import Patch
a.legend(handles=[Patch(fc=c, ec='#8A928C', lw=.4, label=l) for c, l in zip(ECOLS, ELABS)], title='Surface elevation (GLO-90)',
         loc='lower left', fontsize=8.5, title_fontsize=9, frameon=True, facecolor='white', edgecolor='none')
a.set_title('(a) Elevation class (0.05° points, 3×3 median), 13 old provinces', fontsize=11)
a = ax['dot']; L = low.sort_values('share_le_2m'); y = np.arange(len(L))
a.hlines(y, 0, L.share_le_2m * 100, color=hs.HOUSE['grid'], lw=2)
a.scatter(L.share_le_2m * 100, y, s=70, color=hs.RAMP_RIVER[5], zorder=3, label='GLO-90 points (this grid)')
a.scatter(L.glo30_share_le_2p0m * 100, y, s=60, facecolor='none', edgecolor=hs.HOUSE['text'], lw=1.1, zorder=4, label='GLO-30 full resolution (check)')
for yi, (n, r) in zip(y, L.iterrows()):
    a.text(r.share_le_2m * 100 + 2, yi, f'{r.share_le_2m * 100:.0f}%', va='center', fontsize=8.5, color=hs.HOUSE['text'])
a.set_yticks(y, [f'{n}  (n={int(r.n_points)})' for n, r in L.iterrows()]); a.set_xlim(0, 100)
a.set_xlabel('% of land ≤ 2 m in the surface model (reads high, L10)'); hs.finish_axes(a, 'x')
a.legend(loc='lower right', fontsize=8.5); a.set_title(f'(b) Share of land ≤ 2 m · rank agreement ρ = {rho2:.2f}', fontsize=11)
fig.suptitle('C13 · Where the delta is lowest: the Cà Mau peninsula and the Gulf of Thailand coast (action title: team)', x=.01, ha='left',
             fontsize=13, fontweight='bold')
fig.text(.01, -.02, 'Copernicus DEM GLO-90 (via Open-Meteo, 24/11/2026) sampled every 0.05°; hollow marks: GLO-30 statistics over all pixels (province_dim.csv). '
         'Surface models read high in the delta (Minderhoud et al. 2019): use for ranking only.', fontsize=8, va='top', color=hs.HOUSE['muted'])
hs.export_figure(fig, FIG / 'C13_lowland_2d'); plt.show()
""")
b.md(r"""
## C14 · 3D terrain (static for the report, interactive for the experiment)

**Idiom:** surface, height = elevation (clipped at 8 m, vertical exaggeration so that 1–2 m differences are visible), colour = the same five classes, province outlines draped on the surface. **Why it might help:** the reader sees the delta as a basin that the sea can enter. **Why it might not:** occlusion and perspective make equal heights look different; values cannot be read off. The experiment decides.
""")
b.code(r"""
ZC = np.clip(ZS, 0, 6)
from matplotlib.colors import LightSource
fig = plt.figure(figsize=(12, 8)); a = fig.add_subplot(projection='3d', computed_zorder=False)
rgb = ECMAP(ENORM(np.nan_to_num(ZS, nan=-99)))
shade = LightSource(azdeg=315, altdeg=45).shade_rgb(rgb[..., :3], np.nan_to_num(ZC, nan=0) * 4, blend_mode='soft', fraction=.6)
fc = np.dstack([shade, np.where(LAND, 1., 0.)])
a.plot_surface(xx, yy, np.where(LAND, ZC, np.nan), facecolors=fc, rstride=1, cstride=1, linewidth=0, antialiased=True, shade=False)
for n, rs in rings.items():
    for r in rs:
        if len(r) < 40: continue                                    # skip islets
        iy = np.clip(np.round((r[:, 1] - lats[0]) / .05).astype(int), 0, len(lats) - 1); ix = np.clip(np.round((r[:, 0] - lons[0]) / .05).astype(int), 0, len(lons) - 1)
        zz = np.where(np.isfinite(ZC[iy, ix]), ZC[iy, ix], np.nan)
        a.plot(r[:, 0], r[:, 1], pd.Series(zz).ffill().bfill().to_numpy() + .15, color=hs.HOUSE['text'], lw=.7, zorder=5)
for n in rings:
    x, y = LABEL_XY[n]; a.text(x, y, 7.6, n, fontsize=8.5, ha='center', color=hs.HOUSE['text'], fontweight='semibold', zorder=10)
a.set_box_aspect((1, 1.05, .22)); a.view_init(elev=42, azim=-70); a.set_zlim(0, 8)
a.set_xlim(104.4, 106.9); a.set_ylim(8.55, 11.15)
a.set_zticks([0, 2, 4, 6]); a.set_xticks([]); a.set_yticks([]); a.set_zlabel('m (cut at 6)', labelpad=2)
for ax_ in (a.xaxis, a.yaxis, a.zaxis): ax_.pane.set_visible(False); ax_._axinfo['grid']['color'] = (0, 0, 0, .08)
a.set_title('C14 · The same elevation in 3D: height = surface elevation (×~40 vertical exaggeration; action title: team)', fontsize=12, loc='left')
fig.legend(handles=[Patch(fc=c, ec='#8A928C', lw=.4, label=l) for c, l in zip(ECOLS, ELABS)], loc='lower center', ncol=5, fontsize=9, frameon=False,
           title='Surface elevation (GLO-90, 3×3 median)', title_fontsize=9)
fig.subplots_adjust(left=0, right=1, top=.95, bottom=.06)
hs.export_figure(fig, FIG / 'C14_terrain_3d'); plt.show()
""")
b.code(r"""
# Interactive twins for the experiment: same grid, same classes, same labels; only the third dimension differs.
cs = []
for i, c in enumerate(ECOLS): cs += [[i / 5, c], [(i + 1) / 5, c]]
cbar = dict(title='Độ cao', tickvals=[.5, 1.5, 2.5, 3.5, 4.5], ticktext=['≤ 1 m', '1–2 m', '2–3 m', '3–5 m', '> 5 m'], len=.6)
hov = [[f'{OWN[i, j]}<br>{ZS[i, j]:.1f} m (điểm gốc {Z[i, j]:.0f} m)' if LAND[i, j] else '' for j in range(len(lons))] for i in range(len(lats))]
lines2d, lines3d, labs = [], [], []
for n, rs in rings.items():
    for r in rs:
        iy = np.clip(np.searchsorted(lats, r[:, 1]), 0, len(lats) - 1); ix = np.clip(np.searchsorted(lons, r[:, 0]), 0, len(lons) - 1)
        lines2d.append(go.Scatter(x=r[:, 0], y=r[:, 1], mode='lines', line=dict(color=hs.HOUSE['text'], width=1), hoverinfo='skip', showlegend=False))
        lines3d.append(go.Scatter3d(x=r[:, 0], y=r[:, 1], z=pd.Series(ZC[iy, ix]).ffill().bfill().to_numpy() + .2, mode='lines',
                                    line=dict(color=hs.HOUSE['text'], width=3), hoverinfo='skip', showlegend=False))
lx, ly = zip(*LABEL_XY.values())
f2 = go.Figure([go.Heatmap(x=lons, y=lats, z=ECLASS + .5, zmin=0, zmax=5, colorscale=cs, colorbar=cbar, text=hov, hoverinfo='text', hoverongaps=False)]
               + lines2d + [go.Scatter(x=lx, y=ly, text=list(LABEL_XY), mode='text', textfont=dict(size=12, color=hs.HOUSE['text']), hoverinfo='skip', showlegend=False)])
f2.update_yaxes(scaleanchor='x', visible=False); f2.update_xaxes(visible=False)
f2.update_layout(title='C13 · Độ cao bề mặt đồng bằng (2D) · 13 tỉnh cũ', plot_bgcolor='white', height=720)
f3 = go.Figure([go.Surface(x=lons, y=lats, z=np.where(LAND, ZC, np.nan), surfacecolor=ECLASS + .5, cmin=0, cmax=5, colorscale=cs, colorbar=cbar, text=hov, hoverinfo='text',
                           connectgaps=False, lighting=dict(ambient=.85, diffuse=.4))]
               + lines3d + [go.Scatter3d(x=lx, y=ly, z=[7.6] * len(lx), text=list(LABEL_XY), mode='text', textfont=dict(size=12, color=hs.HOUSE['text']),
                                         hoverinfo='skip', showlegend=False)])
f3.update_layout(title='C14 · Cùng độ cao ở dạng 3D (chiều cao = độ cao bề mặt, cắt ở 6 m)', height=720,
                 scene=dict(aspectmode='manual', aspectratio=dict(x=1, y=1.05, z=.22), xaxis_title='Kinh độ', yaxis_title='Vĩ độ', zaxis_title='m',
                            camera=dict(eye=dict(x=-.9, y=-1.5, z=1.1))))
hs.write_plotly_html(f2, FIG / 'C13_lowland_2d.html'); hs.write_plotly_html(f3, FIG / 'C14_terrain_3d.html')
print('interactive views:', FIG / 'C13_lowland_2d.html', FIG / 'C14_terrain_3d.html')
""")
b.md(r"""
## Experiment sheet v3 (counterbalanced, ≥ 5 people outside the team, target 10)

Three questions, same for both views; half the participants see 2D first. Each key below is computed from the displayed (median-filtered) grid, from the raw points, **and** agrees with the GLO-30 statistics (checked in code), so a "wrong" answer cannot be an artefact of the coarse grid. Results are analysed in `07_dashboard_eval` Part B (C15).
""")
b.code(r"""
Q = ['Trong ba tỉnh Bạc Liêu, Sóc Trăng, Trà Vinh, tỉnh nào có nhiều đất thấp (≤ 2 m) nhất?',
     'Vĩnh Long hay Bến Tre: tỉnh nào có tỷ lệ đất thấp (≤ 2 m) cao hơn?',
     'Vùng thấp nhất của đồng bằng nằm ở đâu: (A) ven biển Đông (Bến Tre – Trà Vinh – Sóc Trăng) hay (B) bán đảo Cà Mau và ven vịnh Thái Lan?']
def pick(cols, names): return [max(names, key=lambda n: low.loc[n, c]) for c in cols]
k1 = pick(['shown_share_le_2m', 'share_le_2m', 'glo30_share_le_2p0m'], ['Bạc Liêu', 'Sóc Trăng', 'Trà Vinh'])
k2 = pick(['shown_share_le_2m', 'share_le_2m', 'glo30_share_le_2p0m'], ['Vĩnh Long', 'Bến Tre'])
A, B_ = ['Bến Tre', 'Trà Vinh', 'Sóc Trăng'], ['Cà Mau', 'Bạc Liêu', 'Kiên Giang']
k3 = ['B' if low.loc[B_, c].mean() > low.loc[A, c].mean() else 'A' for c in ['shown_share_le_2m', 'share_le_2m', 'glo30_share_le_2p0m']]
assert len(set(k1)) == len(set(k2)) == len(set(k3)) == 1, 'keys disagree between the shown map, raw points or GLO-30: change the question'
key = {Q[0]: k1[0], Q[1]: k2[0], Q[2]: k3[0]}
print('Answer key (session lead only):'); [print(' -', q, '→', a) for q, a in key.items()]
sheet = BASE / 'evidence' / 'user_tests' / 'T21_experiment_v3_blank.csv'
if not sheet.exists():
    orders = np.array(['2D-3D', '3D-2D'] * 5); np.random.default_rng(20261125).shuffle(orders)
    rows = [dict(participant=f'P{i:02}', order=o, view=v, question=q, answer='', seconds='', correct='')
            for i, o in enumerate(orders, 1) for v in o.split('-') for q in Q]
    sheet.parent.mkdir(parents=True, exist_ok=True); pd.DataFrame(rows).to_csv(sheet, index=False, encoding='utf-8-sig')
pd.Series(key, name='answer').rename_axis('question').to_csv(BASE / 'evidence' / 'user_tests' / 'T21_answer_key_v3.csv', encoding='utf-8-sig')
print('experiment sheet:', sheet)
""")
b.write(Path(sys.argv[1]) / 'notebooks' / '05_beyond_flat.ipynb')
