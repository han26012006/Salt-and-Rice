"""Builds notebooks/03_structure.ipynb (T17 M6 + T16 corrected + T18 risk rank + T19 optional).
Run: python build_03_structure.py <Final Project folder>"""
import sys
from pathlib import Path

import nbformat as nbf

CELLS = []


def md(s):
    CELLS.append(nbf.v4.new_markdown_cell(s.strip("\n")))


def code(s):
    CELLS.append(nbf.v4.new_code_cell(s.strip("\n")))


md(r"""
# P12 Salt and Rice · 03_structure

| Item | Content |
|---|---|
| Module | M6 Hidden structure (T17), with the extensions planned in T02: climate–yield association and C08 (T16), province risk ranking and C12 (T18), optional ML check (T19); Part E robustness and event accounting |
| Owner | V.Minh (T16, T17, T18), Đ.Minh (T19, review) |
| Inputs | `data/clean/` only (written by `01_data.ipynb`): `master_long.csv`, `gso_rice_long.csv`, `province_dim.csv`, `socio_context.csv` |
| Outputs | `report/figures/` (C08, C09, C10, C12 and M6 diagnostics, PNG + PDF); `data/derived/` (`province_features.csv`, `province_clusters.csv`, `t16_coef_table.csv`, `t16_event_composite.csv`, `risk_rank.csv`, `t19_cv.csv`) |
| AI use | Code drafted with an AI assistant (Claude) on 19/11/2026 at Đ.Minh's request, then run and checked against the clean tables. Record it in the AI log. Chart titles below are descriptive; the team writes the action titles, segment names and every interpretation paragraph (brief §10). |

**Run:** Runtime > Restart and run all. The notebook reads only `data/clean/` and writes only to `data/derived/` and `report/figures/`.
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
DATA, CLEAN, NB = BASE / 'data', BASE / 'data' / 'clean', BASE / 'notebooks'
DERIVED, FIG = DATA / 'derived', BASE / 'report' / 'figures'
for p in (DERIVED, FIG):
    p.mkdir(parents=True, exist_ok=True)

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats
from scipy.cluster.hierarchy import linkage, fcluster, dendrogram, cophenet
from scipy.spatial.distance import pdist
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score, adjusted_rand_score

sys.path.insert(0, str(NB))
import house_style as hs
hs.use_house_style()
warnings.filterwarnings('ignore', category=FutureWarning)
SEED = 2026


def place_labels(ax, xs, ys, labels, fontsize=9, color=None):
    '''Label points without overlaps: try offsets around each point; reject a position that hits another label,
    any data point or the axes edge. Points (not only labels) are obstacles, so a name never sits on another marker.'''
    fig = ax.figure; fig.canvas.draw(); r = fig.canvas.get_renderer()
    pts = ax.transData.transform(np.column_stack([xs, ys]))
    from matplotlib.transforms import Bbox
    obstacles = [Bbox.from_extents(px - 6, py - 6, px + 6, py + 6) for px, py in pts]
    axbox = ax.get_window_extent(r)
    cands = [(7, 0, 'left', 'center'), (-7, 0, 'right', 'center'), (6, 8, 'left', 'bottom'), (-6, 8, 'right', 'bottom'),
             (6, -8, 'left', 'top'), (-6, -8, 'right', 'top'), (0, 10, 'center', 'bottom'), (0, -10, 'center', 'top'),
             (10, 18, 'left', 'bottom'), (-10, 18, 'right', 'bottom'), (10, -18, 'left', 'top'), (-10, -18, 'right', 'top')]
    placed = [t_.get_window_extent(r) for t_ in ax.texts if t_.get_text()]   # existing texts (e.g. loading names) are obstacles too
    for i, (x, y, t) in enumerate(zip(xs, ys, labels)):
        own = obstacles[i]
        best = None
        for dx_, dy_, ha, va in cands:
            a = ax.annotate(t, (x, y), xytext=(dx_, dy_), textcoords='offset points', ha=ha, va=va, fontsize=fontsize,
                            color=color or hs.HOUSE['text'])
            bb = a.get_window_extent(r).expanded(1.04, 1.1)
            hits = sum(bb.overlaps(b) for b in placed) * 3 + sum(bb.overlaps(b) for j, b in enumerate(obstacles) if j != i)
            inside = axbox.contains(bb.x0, bb.y0) and axbox.contains(bb.x1, bb.y1)
            score = hits + (0 if inside else 2)
            if best is None or score < best[0]:
                if best is not None: best[1].remove()
                best = (score, a, bb)
            else:
                a.remove()
            if score == 0: break
        placed.append(best[2])
        if abs(best[1].xyann[0]) >= 10 or abs(best[1].xyann[1]) >= 18:   # far label: add a thin leader line to its point
            a_ = best[1]
            ax.annotate(a_.get_text(), (x, y), xytext=a_.xyann, textcoords='offset points', ha=a_.get_ha(), va=a_.get_va(),
                        fontsize=fontsize, color=color or hs.HOUSE['text'], arrowprops=dict(arrowstyle='-', color='#9A9A9A', lw=.6, shrinkA=0, shrinkB=4))
            a_.remove()


print('BASE =', BASE)
""")

code(r"""
# Load the clean tables
m = pd.read_csv(CLEAN / 'master_long.csv')
g = pd.read_csv(CLEAN / 'gso_rice_long.csv')
pdim = pd.read_csv(CLEAN / 'province_dim.csv').set_index('province_old')
socio = pd.read_csv(CLEAN / 'socio_context.csv')
for df in (m, g, socio):
    df['is_preliminary'] = df['is_preliminary'].astype(bool)
m['flag_small_area'] = m['flag_small_area'].astype(bool)

PROVS = sorted(pdim.index)
COAST = pdim['coastal'].astype(bool)
assert len(PROVS) == 13 and m['province_old'].nunique() == 13
P0, P1 = 2004, 2024   # common period: Cần Thơ/Hậu Giang split in 2004; 2025 is preliminary


def analysis_rows(season, y0=P0, y1=P1):
    '''Rows usable for yield analysis: final values, area >= 5,000 ha, anomaly defined, no boundary break.'''
    d = m[(m.season_code == season) & ~m.is_preliminary & ~m.flag_small_area
          & m.yield_anom_pct.notna() & m.year.between(y0, y1)]
    d = d[~(d.province_old.isin(['Cần Thơ', 'Hậu Giang']) & (d.year < 2004))]
    return d.copy()


dx = analysis_rows('DONG_XUAN')
print('Đông xuân rows 2004–2024:', len(dx), '| provinces:', dx.province_old.nunique())
""")

# ---------------------------------------------------------------- Part A: T17
md(r"""
## Part A · T17 Hidden structure (M6, charts C09 and C10)

**Items** = 13 old provinces. **Features** (brief M6: yield trend, volatility, climate anomalies, share of each season), all over 2004–2024:

| Feature | Definition | Why this form |
|---|---|---|
| `yield_trend` | OLS slope of the annual (Cả năm) yield, t/ha per year | Annual totals are not affected by the 2015 Mùa → HT+TĐ reclassification (L21) |
| `log_vol_dx` | log of the SD of the Đông xuân yield anomaly (%) | ĐX is the salinity-exposed season. The log stops Bến Tre's two near-total losses (2016, 2020) from defining the whole axis |
| `dry_share_dx` | share of ĐX seasons with SPEI-3 minimum ≤ −1 | Drought frequency, from the climate anomalies in `master_long` |
| `share_dx`, `share_mua` | share of each season in planted area, 2020–2024 | HT+TĐ = 1 − both, so it is left out to avoid exact collinearity |

The ĐX temperature anomaly is kept as a **profile variable only**: on the ~25 km ERA5 grid its spread across the 13 provinces is about 0.1 °C, and standardising such a small spread would give noise the same weight as real differences. The same applies to the event counts (single-source dossier, L11) and the DEM shares (biased, L10).
""")

code(r"""
ca = g[(g.unit_type == 'province') & (g.season_code == 'CA_NAM') & ~g.is_preliminary & g.year.between(P0, P1)]
area = (m[~m.is_preliminary & m.year.between(2020, 2024)]
        .groupby(['province_old', 'season_code']).area_ha.sum().unstack().fillna(0))
share = area.div(area.sum(axis=1), axis=0)

feat = pd.DataFrame(index=pd.Index(PROVS, name='province_old'))
feat['yield_trend'] = ca.groupby('unit_name')[['year', 'yield_t_ha']].apply(lambda d: np.polyfit(d.year, d.yield_t_ha, 1)[0])
feat['log_vol_dx'] = np.log(dx.groupby('province_old').yield_anom_pct.std())
feat['dry_share_dx'] = dx.groupby('province_old').spei3_min.apply(lambda s: (s <= -1).mean())
feat['share_dx'] = share['DONG_XUAN']
feat['share_mua'] = share['MUA']
FEATURES = list(feat.columns)
assert feat.notna().all().all(), feat[feat.isna().any(axis=1)]

soc24 = socio[(socio.year == 2024) & ~socio.is_preliminary].set_index('unit_name')
prof = pd.DataFrame(index=feat.index)
prof['coastal'] = COAST
prof['vol_dx_pct'] = np.exp(feat['log_vol_dx'])
prof['event_years_dx'] = dx.groupby('province_old').ev_documented.sum()
prof['tmean_anom_recent_c'] = dx[dx.year >= 2015].groupby('province_old').tmean_anom_c.mean()
prof['share_le_1m'] = pdim['share_le_1p0m']
prof['income_2024_kvnd'] = soc24['income_pc_month_kvnd']
prof['poverty_2024_pct'] = soc24['poor_household_rate_pct']

print(feat.round(3).to_string())
print('\nSpread of the ĐX temperature anomaly 2015–2024 across provinces: %.2f °C'
      % (prof.tmean_anom_recent_c.max() - prof.tmean_anom_recent_c.min()))
print('\nFeature correlations (Pearson):')
print(feat.corr().round(2).to_string())
""")

code(r"""
# Standardise, then PCA (scree + biplot = C09)
X = StandardScaler().fit_transform(feat[FEATURES])
pca = PCA(random_state=SEED).fit(X)
scores = pca.transform(X)
evr = pca.explained_variance_ratio_
load = pd.DataFrame(pca.components_[:2].T, index=FEATURES, columns=['PC1', 'PC2'])
print('Explained variance:', dict(zip([f'PC{i+1}' for i in range(len(evr))], evr.round(3))))
print(load.round(2).to_string())

fig, ax = plt.subplots(figsize=(7, 4))
ax.bar(range(1, len(evr) + 1), evr * 100, color=hs.PALETTE['Sky'], edgecolor=hs.HOUSE['text'], lw=.5)
ax.plot(range(1, len(evr) + 1), np.cumsum(evr) * 100, color=hs.HOUSE['text'], marker='o')
for i, c in enumerate(np.cumsum(evr) * 100):
    ax.annotate(f'{c:.0f}%', (i + 1, c), xytext=(0, 10), textcoords='offset points', ha='center', fontsize=9,
                bbox=dict(boxstyle='round,pad=0.15', fc='white', ec='none'))
ax.set_xticks(range(1, len(evr) + 1), [f'PC{i}' for i in range(1, len(evr) + 1)])
ax.set_ylabel('Variance explained (%)'); ax.set_ylim(0, 115)
hs.finish_axes(ax, 'y')
ax.set_title(f'PC1 and PC2 explain {np.cumsum(evr)[1]*100:.0f}% of the variance of 5 standardised features', fontsize=12)
hs.export_figure(fig, FIG / 'M6_scree'); plt.show()

fig, ax = plt.subplots(figsize=(9, 7))
scale = np.abs(scores[:, :2]).max() * 0.8
ends = load.to_numpy() * scale
lim_x = np.r_[scores[:, 0], ends[:, 0] * 1.2]; lim_y = np.r_[scores[:, 1], ends[:, 1] * 1.2]
ax.set_xlim(lim_x.min() - .6, lim_x.max() + 1.2); ax.set_ylim(lim_y.min() - .5, lim_y.max() + .5)
for f, (e1, e2) in zip(FEATURES, ends):
    ax.annotate('', xy=(e1, e2), xytext=(0, 0), arrowprops=dict(arrowstyle='->', color=hs.PALETTE['Tangerine'], lw=1.6))
    ax.annotate(f, (e1 * 1.1, e2 * 1.1), color='#972815', fontsize=9, ha='center', va='center')
for i, p in enumerate(PROVS):
    ax.scatter(scores[i, 0], scores[i, 1], marker='^' if COAST[p] else 'o', s=60, color=hs.HOUSE['text'], zorder=3)
place_labels(ax, scores[:, 0], scores[:, 1], PROVS)
ax.axhline(0, color=hs.HOUSE['grid'], lw=1); ax.axvline(0, color=hs.HOUSE['grid'], lw=1)
ax.set_xlabel(f'PC1 ({evr[0]*100:.0f}% of variance)'); ax.set_ylabel(f'PC2 ({evr[1]*100:.0f}% of variance)')
ax.scatter([], [], marker='^', color=hs.HOUSE['text'], label='coastal'); ax.scatter([], [], marker='o', color=hs.HOUSE['text'], label='inland')
ax.legend(loc='upper center', bbox_to_anchor=(.5, -.09), ncol=2)
ax.set_title('C09 · Provinces on the first two principal components, with feature loadings (arrows)', fontsize=12)
fig.text(.01, -.03, 'Arrows: loadings × %.1f (direction and relative size only). Source: GSO via master_long / gso_rice_long (T06), ERA5 SPEI-3 (T04). 2004–2024, preliminary 2025 excluded.' % scale, fontsize=8)
hs.export_figure(fig, FIG / 'C09_pca_biplot'); plt.show()
""")

code(r"""
# k-means: elbow, silhouette and stability across two random seeds
rows = []
for k in range(2, 7):
    km1 = KMeans(k, n_init=50, random_state=1).fit(X)
    km2 = KMeans(k, n_init=50, random_state=2).fit(X)
    sizes = np.bincount(km1.labels_)
    rows.append(dict(k=k, inertia=km1.inertia_, silhouette=silhouette_score(X, km1.labels_),
                     ari_seed1_vs_seed2=adjusted_rand_score(km1.labels_, km2.labels_),
                     singletons=int((sizes == 1).sum()), groups_2plus=int((sizes >= 2).sum())))
kdiag = pd.DataFrame(rows).set_index('k')
print(kdiag.round(3).to_string())

# Decision rule. The silhouette of a one-province cluster is 0 by definition, so a split that only isolates
# one outlier can still score well. A segmentation needs at least two groups with 2+ provinces each:
# among those k, take the best silhouette. If the data change, the rule picks k again.
eligible = kdiag[kdiag.groups_2plus >= 2]
K = int(eligible.silhouette.idxmax())
assert kdiag.loc[K, 'ari_seed1_vs_seed2'] == 1.0
print(f'Chosen k = {K}: best silhouette among partitions with ≥ 2 multi-province groups '
      f'(k = {kdiag.silhouette.idxmax()} has the highest silhouette overall but isolates {kdiag.loc[kdiag.silhouette.idxmax(), "singletons"]} province(s) and groups the rest).')

fig, axs = plt.subplots(1, 2, figsize=(10, 3.8))
axs[0].plot(kdiag.index, kdiag.inertia, marker='o', color=hs.HOUSE['text'])
axs[0].set_xlabel('k'); axs[0].set_ylabel('Within-cluster sum of squares'); axs[0].set_title('Elbow', fontsize=12)
axs[1].plot(kdiag.index, kdiag.silhouette, marker='o', color=hs.HOUSE['text'])
axs[1].set_xlabel('k'); axs[1].set_ylabel('Mean silhouette'); axs[1].set_title('Silhouette', fontsize=12)
for a in axs:
    a.axvline(K, color=hs.PALETTE['Tangerine'], ls='--', lw=1.2); a.set_xticks(kdiag.index); hs.finish_axes(a, 'y')
fig.suptitle(f'k = {K}: silhouette {kdiag.loc[K, "silhouette"]:.2f}, best among partitions with ≥ 2 multi-province groups '
             f'(k = {kdiag.silhouette.idxmax()} only splits off {kdiag.loc[kdiag.silhouette.idxmax(), "singletons"]} province); seeds 1 and 2 agree',
             fontsize=11, x=.01, ha='left')
fig.tight_layout(); hs.export_figure(fig, FIG / 'M6_kmeans_diagnostics'); plt.show()
""")

code(r"""
# Hierarchical clustering: compare linkages, use Ward (same within-cluster variance objective as k-means)
coph = {}
for meth in ['ward', 'average', 'complete', 'single']:
    Zm = linkage(X, meth)
    coph[meth] = (cophenet(Zm, pdist(X))[0], fcluster(Zm, K, 'maxclust'))
print('Cophenetic correlation:', {k: round(v[0], 3) for k, v in coph.items()})
Z = linkage(X, 'ward')
hc = fcluster(Z, K, 'maxclust')
km = KMeans(K, n_init=50, random_state=1).fit(X)
print('ARI k-means vs Ward:', round(adjusted_rand_score(km.labels_, hc), 3),
      '| vs average:', round(adjusted_rand_score(km.labels_, coph['average'][1]), 3),
      '| vs complete:', round(adjusted_rand_score(km.labels_, coph['complete'][1]), 3))

# Segment letters by size (A = largest), so the labels do not depend on the algorithm's arbitrary numbering
order = pd.Series(km.labels_).value_counts().index
letter = {c: 'ABCDEFG'[i] for i, c in enumerate(order)}
clusters = pd.DataFrame({'segment': [letter[c] for c in km.labels_], 'ward_cluster': hc}, index=feat.index)
SEG_COLORS = dict(zip('ABCD', hs.CATEGORICAL))

from scipy.cluster.hierarchy import set_link_color_palette
fig, ax = plt.subplots(figsize=(9, 4.5))
cut = (Z[-K, 2] + Z[-K + 1, 2]) / 2
leaves = dendrogram(Z, labels=PROVS, no_plot=True)['ivl']
seg_order = [s for s in dict.fromkeys(clusters.loc[leaves, 'segment']) if (clusters.segment == s).sum() > 1]
set_link_color_palette([SEG_COLORS[s] for s in seg_order])
dendrogram(Z, labels=PROVS, ax=ax, color_threshold=cut, above_threshold_color='#9A9A9A', leaf_rotation=45)
set_link_color_palette(None)
ax.set_xticks(ax.get_xticks(), [f"{p} ({clusters.loc[p, 'segment']})" for p in leaves], rotation=40, ha='right', fontsize=9.5)
ax.axhline(cut, color=hs.PALETTE['Tangerine'], ls='--', lw=1.2)
ax.set_ylabel('Ward linkage distance'); hs.finish_axes(ax, 'y')
ax.set_title(f'C10 · Ward dendrogram of the 13 provinces, cut at {K} clusters (cophenetic r = {coph["ward"][0]:.2f})', fontsize=12)
hs.export_figure(fig, FIG / 'C10_dendrogram'); plt.show()
print(clusters.sort_values('segment').to_string())
""")

code(r"""
# Stability beyond the two seeds: drop one feature at a time, drop one province at a time
base = km.labels_
lofo = {}
for f in FEATURES:
    Xf = StandardScaler().fit_transform(feat[[c for c in FEATURES if c != f]])
    lofo[f] = adjusted_rand_score(base, KMeans(K, n_init=50, random_state=1).fit_predict(Xf))
lopo = {}
for i, p in enumerate(PROVS):
    keep = [j for j in range(len(PROVS)) if j != i]
    Xp = StandardScaler().fit_transform(feat.iloc[keep][FEATURES])
    lopo[p] = adjusted_rand_score(base[keep], KMeans(K, n_init=50, random_state=1).fit_predict(Xp))
stab = pd.concat([pd.Series(lofo, name='ARI').to_frame().assign(test='drop feature'),
                  pd.Series(lopo, name='ARI').to_frame().assign(test='drop province')])
print(stab.round(2).to_string())
print('\nShare of leave-one-out runs that reproduce the partition exactly (ARI = 1): %.0f%%' % (100 * (stab.ARI > 0.999).mean()))
""")

code(r"""
# Segment profiles: standardised feature means (what separates the segments) + profile-only variables
zf = pd.DataFrame(X, index=feat.index, columns=FEATURES).join(clusters.segment)
zmean = zf.groupby('segment')[FEATURES].mean()
raw = feat.join(prof).join(clusters.segment).groupby('segment').agg(
    n=('yield_trend', 'size'), **{c: (c, 'mean') for c in FEATURES},
    vol_dx_pct=('vol_dx_pct', 'mean'), coastal_share=('coastal', 'mean'), event_years_dx=('event_years_dx', 'mean'),
    tmean_anom_recent_c=('tmean_anom_recent_c', 'mean'), share_le_1m=('share_le_1m', 'mean'),
    income_2024_kvnd=('income_2024_kvnd', 'mean'), poverty_2024_pct=('poverty_2024_pct', 'mean'))
members = clusters.reset_index().groupby('segment').province_old.apply(', '.join)
print(members.to_string()); print(); print(raw.round(3).T.to_string())

fig, ax = plt.subplots(figsize=(9, 3.2 + 0.4 * K))
lim = np.ceil(np.abs(zmean.values).max())
im = ax.imshow(zmean.values, cmap=hs.DIVERGING, norm=hs.anomaly_norm(lim), aspect='auto')
for (i, j), v in np.ndenumerate(zmean.values):
    ax.text(j, i, f'{v:+.1f}', ha='center', va='center', fontsize=10)
ax.set_xticks(range(len(FEATURES)), FEATURES, rotation=20)
ax.set_yticks(range(K), [f'{s} (n={int(raw.loc[s, "n"])})' for s in zmean.index])
fig.colorbar(im, ax=ax, label='Mean of standardised feature (SD units)', shrink=.8)
ax.set_title('Segment profiles: mean standardised feature value per k-means segment', fontsize=12)
ax.set_xticklabels(FEATURES, rotation=20, ha='right')
fig.text(.01, -.08, 'Members: ' + ' | '.join(f'{s}: {members[s]}' for s in members.index), fontsize=8)
hs.export_figure(fig, FIG / 'M6_segment_profiles'); plt.show()

feat.join(prof).to_csv(DERIVED / 'province_features.csv')
clusters.to_csv(DERIVED / 'province_clusters.csv')
""")

md(r"""
**Team to write (T17 owner, not AI):** segment names, the one-page segment profile, and *what the clusters do not mean*. Points that page has to cover:

- 13 items and 5 equally weighted features: a different feature set or period can move provinces between segments (see the leave-one-out table above).
- The segments describe 2004–2024 history; they are not forecasts and not causal groupings.
- Boundaries changed in 2025 (merged provinces); the segments refer to the old provinces.
- Bến Tre's position comes mainly from two near-total ĐX losses, which the log only softens.
""")

# ---------------------------------------------------------------- Part B: T16
md(r"""
## Part B · T16 Climate anomalies and yield (SQ2, H2, H3, chart C08)

**Why this replaces the run of 18/11** (`T16/03_structure.ipynb`):

1. That run merged `master_long` with a separate climate file on (province, year, season); only the Mùa codes matched, so every model used Mùa only, while H2 and H3 are about Đông xuân. `master_long` already carries the climate, ENSO and discharge values for each season window, so no merge is needed.
2. The event dummy was "any province had an event that year", applied to all 13 provinces. `master_long` has the province-year flag `ev_documented`.
3. ONI, discharge and most climate shocks are common to all provinces in a year. A bootstrap that resamples provinces treats those years as independent across provinces and gives intervals that are too narrow (for the climate variables the 18/11 bootstrap standard errors were 2.3–4.5 times smaller than the Driscoll–Kraay ones). Driscoll–Kraay standard errors allow for common year shocks and autocorrelation and are used here; with T ≈ 28 years they are still approximate.
4. Rows flagged as small area, preliminary 2025 and the Cần Thơ/Hậu Giang boundary break are excluded, and the anomaly with the 2015 level shift from 01_data is used (L13, L21).

**Sample:** province fixed effects; 1997–2024 (discharge starts in 1997, L08), all three GSO seasons estimated separately.
""")

code(r"""
def dk_fe(d, y, xs):
    '''Within-province OLS with Driscoll–Kraay SE (Bartlett kernel). Returns coef table, within R², n, T.'''
    d = d.dropna(subset=[y] + xs)
    yd = (d[y] - d.groupby('province_old')[y].transform('mean')).to_numpy()
    Xd = (d[xs] - d.groupby('province_old')[xs].transform('mean')).to_numpy()
    XtXi = np.linalg.inv(Xd.T @ Xd)
    b = XtXi @ Xd.T @ yd
    e = yd - Xd @ b
    years = np.sort(d.year.unique()); T = len(years); yr = d.year.to_numpy()
    lag = int(np.floor(4 * (T / 100) ** (2 / 9)))
    h = np.array([Xd[yr == t].T @ e[yr == t] for t in years])
    S = h.T @ h
    for l in range(1, lag + 1):
        G = h[l:].T @ h[:-l]
        S += (1 - l / (lag + 1)) * (G + G.T)
    se = np.sqrt(np.diag(XtXi @ S @ XtXi))
    tcrit = stats.t.ppf(.975, T - 1)
    out = pd.DataFrame({'coef': b, 'se_dk': se, 'p_dk': 2 * stats.t.sf(np.abs(b / se), T - 1),
                        'ci_low': b - tcrit * se, 'ci_high': b + tcrit * se}, index=xs)
    return out, 1 - (e @ e) / (yd @ yd), len(d), T


XVARS = {'precip_anom_pct': 'rainfall anomaly (%)', 'tmean_anom_c': 'temperature anomaly (°C)',
         'spei3_min': 'SPEI-3 minimum', 'oni_mean': 'ONI (season mean)',
         'q_kratie_dry_anom_pct': 'Kratie dry-season discharge anomaly (%)', 'ev_documented': 'documented drought/salinity year (0/1)'}
rows = []
for season in ['DONG_XUAN', 'HE_THU_THU_DONG', 'MUA']:
    d = analysis_rows(season, 1997, 2024)
    for x in XVARS:
        t, r2, n, T = dk_fe(d, 'yield_anom_pct', [x])
        rows.append(t.assign(season=season, model='single', r2_within=r2, n=n, T=T).rename_axis('variable').reset_index())
    t, r2, n, T = dk_fe(d, 'yield_anom_pct', list(XVARS))
    rows.append(t.assign(season=season, model='joint', r2_within=r2, n=n, T=T).rename_axis('variable').reset_index())
coef = pd.concat(rows, ignore_index=True)
coef.to_csv(DERIVED / 't16_coef_table.csv', index=False)
show = coef.assign(coef=coef.coef.round(3), ci=lambda t: '[' + t.ci_low.round(2).astype(str) + ', ' + t.ci_high.round(2).astype(str) + ']',
                   p_dk=coef.p_dk.round(3), r2_within=coef.r2_within.round(3))
print(show[show.model == 'single'][['season', 'variable', 'coef', 'ci', 'p_dk', 'r2_within', 'n', 'T']].to_string(index=False))
print('\nJoint models:')
print(show[show.model == 'joint'][['season', 'variable', 'coef', 'ci', 'p_dk']].to_string(index=False))
""")

md(r"""
**H2 test (ĐX, coastal vs inland).** Mean ĐX anomaly in documented event years minus the mean in other years, separately for the 8 coastal and 5 inland provinces, and the difference between the two (coastal − inland). The p-values come from 5,000 permutations of whole years: the event pattern of a year is moved to another year for all provinces at once, which keeps the spatial co-occurrence of events. Because two Bến Tre seasons are near-total losses, the test is repeated without Bến Tre and with medians.
""")

code(r"""
dxa = analysis_rows('DONG_XUAN', 1995, 2024)


def diffs(d, ev, stat='mean'):
    out = {}
    for grp, sub in d.groupby(d.province_old.map(COAST).map({True: 'coastal', False: 'inland'})):
        a, b = sub.loc[sub[ev] == 1, 'yield_anom_pct'], sub.loc[sub[ev] == 0, 'yield_anom_pct']
        out[grp] = (getattr(a, stat)() - getattr(b, stat)(), getattr(a, stat)(), getattr(b, stat)(), len(a))
    return out


def year_permutation_p(d, n=5000, seed=SEED):
    rng = np.random.default_rng(seed)
    years = np.sort(d.year.unique())
    E = d.pivot_table(index='year', columns='province_old', values='ev_documented')
    obs = diffs(d, 'ev_documented')
    obs_did = obs['coastal'][0] - obs['inland'][0]
    sims = np.empty((n, 3))
    prov, yr = d.province_old.to_numpy(), d.year.to_numpy()
    for k in range(n):
        perm = dict(zip(years, rng.permutation(years)))
        dd = d.assign(evp=[E.at[perm[y], p] for y, p in zip(yr, prov)])
        s = diffs(dd, 'evp')
        sims[k] = (s['coastal'][0], s['inland'][0], s['coastal'][0] - s['inland'][0])
    obs_v = np.array([obs['coastal'][0], obs['inland'][0], obs_did])
    return obs, obs_did, (np.abs(sims) >= np.abs(obs_v)).mean(axis=0)


rows = []
for label, d in [('all 13 provinces', dxa), ('without Bến Tre', dxa[dxa.province_old != 'Bến Tre'])]:
    obs, did, p = year_permutation_p(d)
    med = diffs(d, 'ev_documented', 'median')
    for i, grp in enumerate(['coastal', 'inland']):
        rows.append(dict(sample=label, group=grp, event_rows=obs[grp][3], mean_event=obs[grp][1], mean_other=obs[grp][2],
                         diff_mean=obs[grp][0], p_perm=p[i], diff_median=med[grp][0]))
    rows.append(dict(sample=label, group='coastal − inland', diff_mean=did, p_perm=p[2]))
comp = pd.DataFrame(rows)
comp.to_csv(DERIVED / 't16_event_composite.csv', index=False)
print(comp.round(2).to_string(index=False))
print('\nVerified-only rows (ev_verified = 1):', int(dxa.ev_verified.sum()), '— too few for a separate test; listed for transparency:')
print(dxa[dxa.ev_verified == 1][['province_old', 'year', 'yield_t_ha', 'yield_anom_pct']].to_string(index=False))
""")

code(r"""
# C08 · interval plot: ĐX anomaly in documented event years vs other years, coastal vs inland
# CI: bootstrap that resamples whole years (keeps common year shocks together)
def year_boot_ci(sub, n=4000, seed=SEED):
    rng = np.random.default_rng(seed)
    by_year = {y: v.yield_anom_pct.to_numpy() for y, v in sub.groupby('year')}
    ys = np.array(list(by_year))
    means = [np.concatenate([by_year[y] for y in rng.choice(ys, len(ys))]).mean() for _ in range(n)]
    return np.percentile(means, [2.5, 97.5])

groups = [('coastal', 1), ('coastal', 0), ('inland', 1), ('inland', 0)]
fig, ax = plt.subplots(figsize=(9, 5))
rng = np.random.default_rng(SEED)
for i, (grp, ev) in enumerate(groups):
    sub = dxa[(dxa.province_old.map(COAST) == (grp == 'coastal')) & (dxa.ev_documented == ev)]
    lo, hi = year_boot_ci(sub)
    colour = hs.HOUSE['event'] if ev else hs.HOUSE['context']
    ax.scatter(sub.yield_anom_pct, i + rng.uniform(-.18, .18, len(sub)), s=12, color=colour, alpha=.55, zorder=2)
    ax.errorbar(sub.yield_anom_pct.mean(), i, xerr=[[sub.yield_anom_pct.mean() - lo], [hi - sub.yield_anom_pct.mean()]],
                fmt='D', color=hs.HOUSE['text'], ms=7, capsize=4, lw=2, zorder=3)
    ax.annotate(f'mean {sub.yield_anom_pct.mean():+.1f}%  (n = {len(sub)})', (1.0, i), xycoords=('axes fraction', 'data'), xytext=(6, 0),
                textcoords='offset points', va='center', ha='left', fontsize=9, annotation_clip=False)
for n_, (_, r) in enumerate(dxa[dxa.yield_anom_pct < -40].sort_values('yield_anom_pct').iterrows()):
    i = groups.index(('coastal' if COAST[r.province_old] else 'inland', int(r.ev_documented)))
    ax.annotate(f'{r.province_old} {r.year} ({r.yield_anom_pct:.0f}%)', (r.yield_anom_pct, i), xytext=(6, 10 if n_ % 2 == 0 else -14),
                textcoords='offset points', fontsize=8)
ax.axvline(0, color=hs.HOUSE['text'], lw=1)
ax.set_yticks(range(4), ['Coastal · documented year', 'Coastal · other years', 'Inland · documented year', 'Inland · other years'])
ax.invert_yaxis(); ax.set_xlabel('Đông xuân yield anomaly (% of trend)')
hs.finish_axes(ax, 'x')
ax.set_title('C08 · Đông xuân yield anomaly by documented drought/salinity year, coastal vs inland, 1995–2024', fontsize=12)
fig.text(.01, -.02, 'Dots: province-years. Diamonds: means with 95% year-bootstrap intervals. "Other years" includes years with no record, '
         'which is not proof that no event occurred (L11). Source: GSO, T05 dossier via master_long.', fontsize=8, va='top')
hs.export_figure(fig, FIG / 'C08_event_interval'); plt.show()
""")

code(r"""
# L13 robustness: the main anomaly (01_data, from 24/11) is a robust LOESS trend, span 0.5. Check the results
# against (a) the linear trend used before 24/11 and (b) a smoother robust LOESS (span 0.75).
from statsmodels.nonparametric.smoothers_lowess import lowess

parts = []
for p, d in analysis_rows('DONG_XUAN', 1995, 2024).groupby('province_old'):
    d = d.sort_values('year').copy()
    tr = lowess(d.yield_t_ha.to_numpy(), d.year.to_numpy(), frac=0.75, it=3, return_sorted=False)
    d['anom_loess75'] = 100 * (d.yield_t_ha - tr) / tr
    parts.append(d)
dl = pd.concat(parts)
dl = dl[dl.year >= 1997]
print('Correlation of the main anomaly with the linear version: %.2f; with robust LOESS span 0.75: %.2f'
      % (dl[['yield_anom_pct', 'yield_anom_pct_linear']].corr().iloc[0, 1], dl[['yield_anom_pct', 'anom_loess75']].corr().iloc[0, 1]))
rob = []
for y in ['yield_anom_pct', 'yield_anom_pct_linear', 'anom_loess75']:
    for x in ['oni_mean', 'ev_documented', 'precip_anom_pct', 'q_kratie_dry_anom_pct']:
        for label, d in [('all', dl), ('without Bến Tre', dl[dl.province_old != 'Bến Tre'])]:
            t, r2, n, T = dk_fe(d, y, [x])
            rob.append(dict(anomaly=y, variable=x, sample=label, coef=t.coef.iloc[0], ci_low=t.ci_low.iloc[0],
                            ci_high=t.ci_high.iloc[0], p_dk=t.p_dk.iloc[0]))
print(pd.DataFrame(rob).round(3).to_string(index=False))
""")

md(r"""
**Team to write (T16 owner, not AI):** the SQ2 conclusion from the tables above, replacing the 18/11 "Kết luận SQ2". Use association language only (L01). Things the conclusion has to state:

- which seasons and years each result covers, and that ONI and discharge vary only by year (identification comes from about 28 years, not 13 × 28 rows);
- how much of the coastal event-year gap comes from Bến Tre (compare the two samples);
- that discharge is simulated GloFAS data (L08), and that "no record" years are not event-free (L11).
""")

# ---------------------------------------------------------------- Part C: T18
md(r"""
## Part C · T18 Province risk ranking with uncertainty (chart C12)

A composite of three pillars, scored for each province (higher = more at risk for the ĐX crop):

| Pillar | Indicator | Direction |
|---|---|---|
| Hazard | share of ĐX years 2004–2024 with a documented drought/salinity event (`ev_documented`) | + |
| Hazard | share of ĐX seasons with SPEI-3 minimum ≤ −1 | + |
| Hazard | share of land ≤ 1 m (Copernicus DEM; used only through ranks or rescaling, L10) | + |
| Sensitivity | ĐX yield gap in documented years (mean other years − mean event years, % points); provinces without event years get the median | + |
| Sensitivity | share of ĐX seasons with a yield anomaly ≤ −10% | + |
| Adaptive capacity | income per capita 2024 | − |
| Adaptive capacity | poor-household rate 2024 | + |
| Adaptive capacity | agricultural share of household income 2024 | + |

**Monte Carlo (10,000 draws).** Each draw: pillar weights from Dirichlet(2, 2, 2); weights inside a pillar from Dirichlet(1, …); one normalisation chosen at random (min–max, z-score or percentile rank); years 2004–2024 resampled with replacement (the same years for all provinces) before the yield and climate indicators are recomputed; with probability 0.25 one indicator is dropped (never the last one in its pillar). Output: each province's rank distribution (1 = highest risk).
""")

code(r"""
YEARS = np.arange(P0, P1 + 1)
piv = lambda col: dx.pivot_table(index='year', columns='province_old', values=col).reindex(index=YEARS, columns=PROVS)
EV, SPEI, AN = piv('ev_documented'), piv('spei3_min'), piv('yield_anom_pct')
static = pd.DataFrame({'h_lowland': pdim.loc[PROVS, 'share_le_1p0m'],
                       'a_income': -soc24.loc[PROVS, 'income_pc_month_kvnd'],      # sign flipped: low income = more risk
                       'a_poverty': soc24.loc[PROVS, 'poor_household_rate_pct'],
                       'a_agri_dep': soc24.loc[PROVS, 'agri_income_share']})
PILLARS = {'hazard': ['h_event_share', 'h_dry_share', 'h_lowland'],
           'sensitivity': ['s_event_gap', 's_loss_share'],
           'capacity': ['a_income', 'a_poverty', 'a_agri_dep']}


def indicators(idx):
    ev, sp, an = EV.iloc[idx].to_numpy(), SPEI.iloc[idx].to_numpy(), AN.iloc[idx].to_numpy()
    ok = ~np.isnan(an)
    with np.errstate(invalid='ignore', divide='ignore'):
        ev_share = np.nansum(ev, 0) / np.sum(~np.isnan(ev), 0)
        dry = np.nansum(sp <= -1, 0) / np.sum(~np.isnan(sp), 0)
        e_mean = np.nansum(np.where(ev == 1, an, 0), 0) / np.nansum((ev == 1) & ok, 0)
        o_mean = np.nansum(np.where(ev == 0, an, 0), 0) / np.nansum((ev == 0) & ok, 0)
        loss = np.nansum(an <= -10, 0) / ok.sum(0)
    gap = o_mean - e_mean
    gap = np.where(np.isfinite(gap), gap, np.nanmedian(gap[np.isfinite(gap)]) if np.isfinite(gap).any() else 0)
    out = pd.DataFrame({'h_event_share': ev_share, 'h_dry_share': dry, 's_event_gap': gap, 's_loss_share': loss}, index=PROVS)
    return out.join(static)


def normalise(df, how):
    if how == 'minmax':
        rngv = (df.max() - df.min()).replace(0, 1)
        return (df - df.min()) / rngv
    if how == 'z':
        return (df - df.mean()) / df.std(ddof=0).replace(0, 1)
    return df.rank(pct=True)


def score(ind, how, w_pillar, w_inner, drop=None):
    z = normalise(ind, how)
    total = 0
    for (pillar, cols), wp in zip(PILLARS.items(), w_pillar):
        cols = [c for c in cols if c != drop]
        wi = np.asarray(w_inner[pillar][:len(cols)]); wi = wi / wi.sum()
        total = total + wp * (z[cols] * wi).sum(axis=1)
    return total


base_ind = indicators(np.arange(len(YEARS)))
print(base_ind.round(3).to_string())
base_score = score(base_ind, 'minmax', [1/3] * 3, {k: np.ones(len(v)) for k, v in PILLARS.items()})
base_rank = base_score.rank(ascending=False).astype(int)

rng = np.random.default_rng(SEED)
N_MC = 10_000
ranks = np.empty((N_MC, len(PROVS)), dtype=int)
droppable = [c for cols in PILLARS.values() if len(cols) > 1 for c in cols]
draws = []                                            # the inputs of every run, kept for the sensitivity analysis below
for k in range(N_MC):
    idx = rng.integers(0, len(YEARS), len(YEARS))
    ind = indicators(idx)
    wp = rng.dirichlet([2, 2, 2])
    wi = {p: rng.dirichlet(np.ones(len(c))) for p, c in PILLARS.items()}
    drop = rng.choice(droppable) if rng.random() < .25 else None
    how = rng.choice(['minmax', 'z', 'rank'])
    s = score(ind, how, wp, wi, drop)
    ranks[k] = s.rank(ascending=False, method='average').to_numpy()
    draws.append(dict(w_hazard=wp[0], w_sensitivity=wp[1], w_capacity=wp[2], normalisation=how, dropped=drop or 'none',
                      years_mean=float(YEARS[idx].mean())))
draws = pd.DataFrame(draws)

rr = pd.DataFrame({'rank_equal_weights': base_rank,
                   'rank_median': np.median(ranks, 0), 'rank_p05': np.percentile(ranks, 5, 0), 'rank_p95': np.percentile(ranks, 95, 0),
                   'p_top3': (ranks <= 3).mean(0), 'coastal': COAST[PROVS].to_numpy()}, index=pd.Index(PROVS, name='province_old'))
rr = rr.join(clusters.segment)
zb = normalise(base_ind, 'minmax')                    # pillar scores (min–max, equal weights inside a pillar), for the explorer sliders
for pillar, cols in PILLARS.items():
    rr['pillar_' + pillar] = zb[cols].mean(axis=1)
rr = rr.sort_values(['rank_median', 'rank_equal_weights'])
rr.to_csv(DERIVED / 'risk_rank.csv')
print(rr.round(2).to_string())
""")

md(r"""
### T18 · Which assumption moves the ranking? (variance-based sensitivity, added 24/11)

The Monte Carlo above says *how uncertain* each rank is. This cell asks *why*: for each province, the share of the variance of its rank explained by each input on its own (first-order index S = Var(E[rank | input]) / Var(rank), Saisana, Saltelli & Tarantola 2005, *JRSS A* 168: 307–323). Continuous inputs (the three pillar weights, the mean of the resampled years) are cut into 20 quantile bins; categorical inputs (normalisation, dropped indicator) use their groups. The remainder (1 − ΣS) is interaction between inputs plus the year resampling that the mean year does not capture. With 10,000 runs, a bin holds about 500 runs, so S below about 0.01 is noise.
""")

code(r"""
def first_order(y, x, bins=20):
    # S = Var(E[y | x]) / Var(y), estimated with group means (quantile bins for numbers, categories otherwise)
    y = pd.Series(np.asarray(y, float))
    x = pd.Series(np.asarray(x))
    g = pd.qcut(x.astype(float), bins, duplicates='drop', labels=False) if pd.api.types.is_numeric_dtype(x) else x
    v = y.var(ddof=0)
    return float(((y.groupby(g.to_numpy()).transform('mean') - y.mean()) ** 2).mean() / v) if v > 0 else 0.0

FACTORS = ['w_hazard', 'w_sensitivity', 'w_capacity', 'normalisation', 'dropped', 'years_mean']
sens = pd.DataFrame({p: {f: first_order(ranks[:, j], draws[f]) for f in FACTORS} for j, p in enumerate(PROVS)}).T
sens['interactions_and_years'] = (1 - sens.sum(axis=1)).clip(lower=0)
sens = sens.loc[rr.index]
# Year sampling alone: 2,000 runs with equal weights, min–max, nothing dropped, only the years resampled.
rng_y = np.random.default_rng(SEED + 1); ry = np.empty((2000, len(PROVS)))
w_eq = {k: np.ones(len(v)) for k, v in PILLARS.items()}
for k in range(2000):
    ry[k] = score(indicators(rng_y.integers(0, len(YEARS), len(YEARS))), 'minmax', [1/3] * 3, w_eq).rank(ascending=False).to_numpy()
sens['years_only_var_ratio'] = pd.Series(ry.var(0) / np.where(ranks.var(0) > 0, ranks.var(0), np.nan), index=PROVS).loc[rr.index]
sens.round(3).to_csv(DERIVED / 't18_sensitivity.csv')
print(sens.round(2).to_string())

top = rr.index[:6]
fig, ax = plt.subplots(figsize=(10.5, 4.2), layout='constrained')
cols = {'w_hazard': hs.CATEGORICAL[0], 'w_sensitivity': hs.CATEGORICAL[1], 'w_capacity': hs.CATEGORICAL[2],
        'normalisation': hs.CATEGORICAL[3], 'dropped': hs.PALETTE['Straw'], 'years_mean': '#B9B9B9', 'interactions_and_years': '#E6E6E6'}
names = {'w_hazard': 'weight on hazard', 'w_sensitivity': 'weight on sensitivity', 'w_capacity': 'weight on adaptive capacity',
         'normalisation': 'normalisation method', 'dropped': 'indicator dropped', 'years_mean': 'which years (mean)',
         'interactions_and_years': 'interactions + other year effects'}
left = np.zeros(len(top))
for f in cols:
    v = sens.loc[top, f].to_numpy()
    ax.barh(range(len(top)), v, left=left, color=cols[f], edgecolor='white', lw=.6, label=names[f])
    for i, (l, w) in enumerate(zip(left, v)):
        if w >= .08: ax.text(l + w / 2, i, f'{w:.0%}', ha='center', va='center', fontsize=8)
    left += v
ax.set_yticks(range(len(top)), [f'{p}  (P(top 3) {rr.loc[p, "p_top3"]:.0%})' for p in top]); ax.invert_yaxis()
ax.set_xlim(0, 1); ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f'{v:.0%}'))
ax.set_xlabel('share of the variance of the province\'s rank explained by each input alone (first-order index)')
ax.legend(ncol=4, loc='upper center', bbox_to_anchor=(.5, -.2), frameon=False, fontsize=8)
ax.set_title('C24 · What moves the risk rank of the six highest-ranked old provinces (T18, 10,000 runs)', loc='left', fontsize=12, fontweight='bold')
fig.text(.01, -.02, 'Grey = interactions between inputs and the year resampling, which no single summary of the years captures. Year sampling on its own '
         '(2,000 extra runs, equal weights, min–max, nothing dropped) gives a rank variance equal to '
         + ', '.join(f'{p} {sens.loc[p, "years_only_var_ratio"]:.0%}' for p in top[:4]) + ' of the full Monte Carlo variance. Method: Saisana et al. (2005).',
         fontsize=7.5, va='top', wrap=True)
hs.finish_axes(ax, 'x'); hs.export_figure(fig, FIG / 'C24_rank_sensitivity'); plt.show()
""")

code(r"""
fig, ax = plt.subplots(figsize=(9, 6))
for i, (p, r) in enumerate(rr.iterrows()):
    ax.plot([r.rank_p05, r.rank_p95], [i, i], color=SEG_COLORS[r.segment], lw=5, alpha=.6, solid_capstyle='round')
    ax.scatter(r.rank_median, i, marker='^' if r.coastal else 'o', s=70, color=hs.HOUSE['text'], zorder=3)
    ax.annotate(f'P(top 3) = {r.p_top3:.0%}', (r.rank_p95, i), xytext=(8, 0), textcoords='offset points', va='center', fontsize=9)
ax.set_yticks(range(len(rr)), rr.index); ax.invert_yaxis()
ax.set_xlim(0.5, 14.8); ax.set_xticks(range(1, 14)); ax.set_xlabel('Risk rank (1 = highest risk for the Đông xuân crop)')
for s, c in SEG_COLORS.items():
    if s in rr.segment.values:
        ax.plot([], [], color=c, lw=5, alpha=.6, label=f'segment {s} (Part A)')
ax.scatter([], [], marker='^', color=hs.HOUSE['text'], label='coastal'); ax.scatter([], [], marker='o', color=hs.HOUSE['text'], label='inland')
ax.legend(loc='upper center', bbox_to_anchor=(.5, -.1), ncol=5, fontsize=9)
hs.finish_axes(ax, 'x')
ax.set_title('C12 · Province risk rank: median and 90% interval over 10,000 weightings, normalisations and year resamples', fontsize=12)
fig.text(.01, -.07, 'Indicators: hazard (documented events, SPEI ≤ −1, land ≤ 1 m), sensitivity (ĐX yield gap, loss frequency), '
         'capacity (income, poverty, agricultural income share, 2024). Sources: GSO, ERA5, T05 dossier, Copernicus DEM.', fontsize=8)
hs.export_figure(fig, FIG / 'C12_risk_rank'); plt.show()
""")

md(r"""
**Team to write (T18 owner, not AI):** which provinces the client should pilot first and why, using the rank *intervals* rather than the median alone. A province whose interval spans most of the range is not robustly high or low risk.
""")

# ---------------------------------------------------------------- Part D: T19
md(r"""
## Part D · T19 (optional) Can a machine-learning model predict ĐX yield anomalies?

A check of predictive skill, not a forecasting product. Target: ĐX yield anomaly (%), 1997–2024. Features: the seasonal climate anomalies, ONI, Kratie discharge anomaly and three static province features (coastal, median elevation, share ≤ 1 m). Event flags are left out because they are recorded after the fact.

**Validation:** leave-one-year-out, so a model never sees another province in the same year (common shocks would otherwise leak). Skill is measured against the trivial forecast "anomaly = 0" (the trend). Importance: permutation importance on the held-out year, averaged over folds.
""")

code(r"""
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.inspection import permutation_importance

ML_X = ['precip_anom_pct', 'tmean_anom_c', 'tmax_anom_c', 'hot_days_anom', 'spei3_min', 'oni_mean', 'q_kratie_dry_anom_pct']
dm = analysis_rows('DONG_XUAN', 1997, 2024).dropna(subset=ML_X).copy()
dm = dm.join(pdim[['elev_median_m', 'share_le_1p0m']], on='province_old')
dm['coastal_num'] = dm.province_old.map(COAST).astype(int)
FX = ML_X + ['coastal_num', 'elev_median_m', 'share_le_1p0m']
Xm, ym, yrs = dm[FX].to_numpy(), dm.yield_anom_pct.to_numpy(), dm.year.to_numpy()

models = {'ridge': lambda: make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-2, 3, 20))),
          'gradient boosting': lambda: HistGradientBoostingRegressor(max_depth=3, learning_rate=.05, max_iter=200, random_state=SEED)}
pred = {k: np.zeros_like(ym) for k in models}
imp = {k: [] for k in models}
for y_out in np.unique(yrs):
    tr, te = yrs != y_out, yrs == y_out
    for k, f in models.items():
        mdl = f().fit(Xm[tr], ym[tr])
        pred[k][te] = mdl.predict(Xm[te])
        if te.sum() >= 5:
            imp[k].append(permutation_importance(mdl, Xm[te], ym[te], n_repeats=10, random_state=SEED,
                                                 scoring='neg_mean_absolute_error').importances_mean)

def skill(p, mask=None):
    mask = np.ones_like(ym, bool) if mask is None else mask
    e, e0 = ym[mask] - p[mask], ym[mask]
    return dict(r2_vs_trend=1 - (e @ e) / (e0 @ e0), mae=np.abs(e).mean(), mae_trend=np.abs(e0).mean(), n=int(mask.sum()))

not_bt = dm.province_old.to_numpy() != 'Bến Tre'
cv = pd.DataFrame([dict(model=k, sample=s, **skill(pred[k], msk)) for k in models
                   for s, msk in [('all', None), ('without Bến Tre', not_bt)]])
cv.to_csv(DERIVED / 't19_cv.csv', index=False)
print(cv.round(3).to_string(index=False))
print('\nPermutation importance (mean decrease in MAE on the held-out year, % points):')
print(pd.DataFrame({k: np.mean(v, 0) for k, v in imp.items()}, index=FX).round(3).sort_values('gradient boosting', ascending=False).to_string())
""")

md(r"""
**Reading the T19 table.** `r2_vs_trend` ≤ 0 means the model predicts held-out years no better than the trend line. In that case report it as a negative result: the available climate and hydrology indicators do not give out-of-sample skill for ĐX yield anomalies at province level, which supports keeping the story descriptive (team to write).
""")

code(r"""
# Output check
for f in ['province_features.csv', 'province_clusters.csv', 't16_coef_table.csv', 't16_event_composite.csv', 'risk_rank.csv', 't19_cv.csv']:
    assert (DERIVED / f).exists(), f
for f in ['M6_scree', 'C09_pca_biplot', 'M6_kmeans_diagnostics', 'C10_dendrogram', 'M6_segment_profiles', 'C08_event_interval', 'C12_risk_rank']:
    assert (FIG / f'{f}.png').exists() and (FIG / f'{f}.pdf').exists(), f
print('All outputs written to', DERIVED, 'and', FIG)
""")

md(r"""
## Part E · Robustness and event accounting (T17–T19)

*Merged on 23/11/2026 from `03_structure_extended.ipynb` (19/11), which repeated Parts A–D and added only this part; one notebook now writes every T17–T19 output.*

Run after Parts A–D. Clusters use retrospective full-series anomalies. Period crop shares use the last five years of each window. Missing early Cà Mau is excluded from paired comparisons. Resistance, recovery and resilience adapt Lloret et al. (2011), using two complete pre/post Đông Xuân seasons. Near-zero event yields inflate recovery ratios. Missing eligible observations have no estimated loss. Gross shortfalls use observed harvested/planted area as recorded in GSO and do not identify climate-attributable losses. The common reference of 7,200 VND/kg comes from USDA FAS Vietnam Grain and Feed Quarterly (June 2024 market observation, VM2024-0018). Values are scenarios, not historical receipts. Boundaries follow Resolution 202/2025/QH15. Leave-one-province-out tests geographic transfer of retrospective anomalies, conditional on a locally estimated trend and realized weather, not an operational forecast.
""")

code(r"""
from pathlib import Path
import os
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score, adjusted_rand_score
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import RidgeCV
from sklearn.ensemble import HistGradientBoostingRegressor
from threadpoolctl import threadpool_limits

# Run from Final Project or set P12_BASE. Colab users can reuse BASE from 03_structure.
root = BASE
clean = root / 'data' / 'clean'
out = root / 'data' / 'derived'
out.mkdir(parents=True, exist_ok=True)
m = pd.read_csv(clean / 'master_long.csv')
g = pd.read_csv(clean / 'gso_rice_long.csv')
dim = pd.read_csv(clean / 'province_dim.csv').set_index('province_old')
cw = pd.read_csv(clean / 'crosswalk_2025.csv').set_index('province_old')
m = m.loc[~m.is_preliminary].copy()
dx = m.loc[(m.season_code == 'DONG_XUAN') & ~m.flag_small_area & m.yield_anom_pct.notna()]
dx = dx.loc[~(dx.province_old.isin(['Cần Thơ','Hậu Giang']) & (dx.year < 2004))]
def save(table, name):
    table.to_csv(out / (name + '.csv'), index=False)

# T17. Replicate full-period feature construction and recompute within each half.
def features(lo, hi):
    d = dx[dx.year.between(lo, hi)].groupby('province_old')
    annual = g[(g.unit_type=='province') & (g.season_code=='CA_NAM') & ~g.is_preliminary & g.year.between(lo,hi)]
    slopes = {p:np.polyfit(v.year,v.yield_t_ha,1)[0] for p,v in annual.groupby('unit_name')}
    a = m[m.year.between(hi-4,hi)].groupby(['province_old','season_code']).area_ha.sum().unstack().fillna(0)
    a = a.div(a.sum(axis=1),axis=0)
    f = pd.DataFrame(dict(yield_trend=pd.Series(slopes),log_vol_dx=np.log(d.yield_anom_pct.std()),dry_share_dx=d.spei3_min.apply(lambda v:v.dropna().le(-1).mean()),share_dx=a.DONG_XUAN,share_mua=a.MUA))
    assert f.shape==(13,5)
    return f.sort_index()

def partition(x,k):
    labels = KMeans(k,n_init=20,random_state=1).fit_predict(x)
    score = silhouette_score(x,labels) if (np.bincount(labels)>=2).sum()>=2 else -1
    return score,labels

with threadpool_limits(1):
    fs = [features(a,b) for a,b in [(2004,2024),(2004,2013),(2014,2024)]]
    xs = [StandardScaler().fit_transform(f.dropna()) for f in fs]
    labs = [partition(x,3)[1] for x in xs]
    selected = lambda x:max((partition(x,k)[0],k) for k in range(2,7))
    obs,k = selected(xs[0])
    rng = np.random.default_rng(2026)
    # Keep the two crop shares paired (composition); permute other features independently.
    null = []
    for i in range(199):
        x = xs[0].copy()
        for cols in [[0],[1],[2],[3,4]]:
            x[:,cols] = x[rng.permutation(len(x))][:,cols]
        null.append(selected(x)[0])
    p = (1+sum(t>=obs for t in null))/(1+len(null))
    periods = pd.concat(fs[1:],keys=['early','late'],names=['period','province']).dropna()
    pooled = partition(StandardScaler().fit_transform(periods),3)[1]
    shifts = periods.assign(cluster=pooled).reset_index()
    save(shifts,'t17_pooled_features')
    wide = shifts.pivot(index='province',columns='period',values='cluster').dropna()
    ari = adjusted_rand_score(wide.early,wide.late)
    save(pd.DataFrame({'null_max_silhouette':null}),'t17_null')
    save(pd.DataFrame({key:pd.Series(labels,index=f.dropna().index) for key,labels,f in zip(['full','early','late'],labs,fs)}).rename_axis('province').reset_index(),'t17_periods')
    save(pd.DataFrame([dict(k=k,silhouette=obs,null_median=np.median(null),p_mc=p,ari_halves=ari)]),'t17_summary')
    print('T17',k,obs,np.median(null),p,ari)

# T18. Positive shortfall at observed area, no offsets from above-trend yields.
# Resistance proxy: fraction of trend production retained, capped at 100% per observation.
d = dx[dx.year.between(2004,2024)].copy()
d['expected_t'] = d.area_ha*d.yield_trend_t_ha
d['shortfall_t'] = (d.expected_t-d.production_t).clip(lower=0)
assert d[['expected_t','production_t','shortfall_t']].notna().all().all() and (d.expected_t>0).all()
d['province_new_2025'] = d.province_old.map(cw.province_new_2025)
assert d.province_new_2025.notna().all()
def impacts(keys):
    t = d.groupby(keys).agg(shortfall_t=('shortfall_t','sum'),expected_t=('expected_t','sum'),province_seasons=('shortfall_t','size')).reset_index()
    t['retained_pct'] = 100*(1-t.shortfall_t/t.expected_t)
    t['scenario_billion_vnd_at_7200'] = t.shortfall_t*1000*7200/1e9
    return t
# Event-year observations only; retain all provinces, explicitly show missing windows.
d=d[d.year.isin([2016,2020])].copy()
event_rows=[]
for p in sorted(dim.index):
    obs=dx[dx.province_old==p].set_index('year')
    for y in [2016,2020]:
        pre=obs.yield_t_ha.reindex([y-2,y-1]).mean(skipna=False)
        event=obs.yield_t_ha.get(y,np.nan)
        post=obs.yield_t_ha.reindex([y+1,y+2]).mean(skipna=False)
        event_rows.append(dict(province_old=p,year=y,documented=obs.ev_documented.get(y,np.nan),pre=pre,event_yield=event,post=post,resistance=event/pre,recovery=post/event if event>0 else np.nan,resilience=post/pre))
save(pd.DataFrame(event_rows),'t18_resilience')
rank=pd.read_csv(out/'risk_rank.csv')
save(rank[rank.p_top3>=.8].join(cw.province_new_2025,on='province_old'),'t18_shortlist_2025')
for key,name in [('province_old','old'),('province_new_2025','2025')]:
    t=impacts([key,'year'])
    t['coverage'] = np.where(t[key].eq('Tây Ninh'),'Long An only','observed DX rows')
    save(t,'t18_'+name)
save(impacts(['province_old','year']),'t18_annual')
print('T18', len(d),d.shortfall_t.sum(),t.scenario_billion_vnd_at_7200.sum())

# T19. Same retrospective anomaly and model specifications as Part D.
fx=['precip_anom_pct','tmean_anom_c','tmax_anom_c','hot_days_anom','spei3_min','oni_mean','q_kratie_dry_anom_pct','coastal','elev_median_m','share_le_1p0m']
dm=dx[dx.year.between(1997,2024)].join(dim[['elev_median_m','share_le_1p0m']],on='province_old').dropna(subset=fx)
preds=[]
with threadpool_limits(1):
    for province in sorted(dm.province_old.unique()):
        train=dm[dm.province_old!=province]
        test=dm[dm.province_old==province]
        for name,model in [('ridge',make_pipeline(StandardScaler(),RidgeCV(alphas=np.logspace(-2,3,20)))),('gradient boosting',HistGradientBoostingRegressor(max_depth=3,learning_rate=.05,max_iter=200,random_state=2026))]:
            model.fit(train[fx],train.yield_anom_pct)
            preds.append(test[['province_old','year','yield_anom_pct']].assign(model=name,pred=model.predict(test[fx])))
pr=pd.concat(preds)
assert len(pr)==2*len(dm) and dm.province_old.nunique()==13 and not pr.duplicated(['province_old','year','model']).any()
save(pr,'t19_lopo_predictions')
def scores(v):
    y=v.yield_anom_pct
    e=y-v.pred
    return dict(n=len(v),mae=e.abs().mean(),mae_trend=y.abs().mean(),r2_vs_trend=1-e.pow(2).sum()/y.pow(2).sum())
res=[]
for model,v in pr.groupby('model'):
    for prov,z in v.groupby('province_old'):
        res.append(dict(model=model,sample=prov,**scores(z)))
    res.append(dict(model=model,sample='all',**scores(v)))
save(pd.DataFrame(res),'t19_lopo')
print(pd.DataFrame(res).query("sample=='all'").to_string(index=False))


# Fixed-effects comparator: common climate slopes + province intercepts. For an unseen
# province use the mean training-province intercept. All fits exclude the held-out block.
from sklearn.linear_model import LinearRegression
base=[]
for scheme,group in [('LOPO','province_old'),('LOYO','year')]:
    for held in dm[group].unique():
        tr,te=dm[dm[group]!=held],dm[dm[group]==held]
        inputs=fx[:7]
        means=tr.groupby('province_old')[inputs+['yield_anom_pct']].transform('mean')
        reg=LinearRegression(fit_intercept=False).fit(tr[inputs]-means[inputs],tr.yield_anom_pct-means.yield_anom_pct)
        intercept=(tr.yield_anom_pct-reg.predict(tr[inputs])).groupby(tr.province_old).mean()
        pred=reg.predict(te[inputs])+te.province_old.map(intercept).fillna(intercept.mean())
        base.append(te[['province_old','year','yield_anom_pct']].assign(scheme=scheme,pred=pred))
baseline=pd.concat(base)
save(pd.DataFrame([dict(scheme=k,**scores(z)) for k,z in baseline.groupby('scheme')]),'t19_fe_baseline')


for f in ['t17_pooled_features', 't17_null', 't17_periods', 't17_summary', 't18_resilience', 't18_shortlist_2025', 't18_old', 't18_2025',
          't18_annual', 't19_lopo_predictions', 't19_lopo', 't19_fe_baseline']:
    assert (out / f'{f}.csv').exists(), f
print('Part E outputs written to', out)
""")


def main():
    base = Path(sys.argv[1])
    nb = nbf.v4.new_notebook()
    nb.cells = CELLS
    nb.metadata = {"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
                   "language_info": {"name": "python"}, "colab": {"provenance": []}}
    out = base / "notebooks" / "03_structure.ipynb"
    nbf.write(nb, out)
    print("wrote", out, len(CELLS), "cells")


if __name__ == "__main__":
    main()
