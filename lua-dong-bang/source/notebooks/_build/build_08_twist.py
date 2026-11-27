"""Builds notebooks/08_twist.ipynb (T23 sealed twist, team-defined). Run: python build_08_twist.py <Final Project folder>"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from nbcommon import Book, SETUP

b = Book()
b.md(r"""
# P12 Salt and Rice · 08_twist (T23)

| Item | Content |
|---|---|
| Module | T23 sealed twist (brief §5.1(5)). The lecturer let the team set checkpoint-type items itself (Đ.Minh, 24/11/2026), so the team wrote the change request below in the client's voice; record that decision in the team log |
| Owner | Tín (T23 lead), Đ.Minh (data) |
| Inputs | `data/clean/master_long.csv`, `climate_monthly.csv`, `province_dim.csv`; `data/raw/climate/oni.csv` (NOAA CPC), `discharge_dry.csv` (GloFAS, Kratie) |
| Outputs | `report/figures/C25_early_warning` (PNG + PDF), `data/derived/t23_trigger_table.csv`, `t23_trigger_skill.csv` |
| AI use | Code drafted with an AI assistant on 24/11/2026 at Đ.Minh's request (log it). The written twist response and its recommendation are the team's (brief §10). |

## The change request (team-defined, 24/11/2026)

> *Mekong Rice Alliance:* "Before we fund a salt-tolerant pilot we want the early-warning message to have a trigger we can check **by mid-January**, before the Đông xuân harvest. Using only information available by then, which signal would have flagged the bad Đông xuân seasons since 1997, how many seasons would it have missed, and how many false alarms would our members have received?"

**Definitions fixed before looking at the results.**
- *Bad season* (outcome): a Đông xuân season in which **at least two coastal old provinces** were ≥ 10% below their own trend (robust LOESS, 01_data), small-area rows excluded. Coastal because salinity is the hazard the pilot targets; two provinces so that one province's noise does not count as a regional event.
- *Triggers* (all known by mid-January of the harvest year): **ONI** (NOAA CPC Oct–Dec mean of the previous year) ≥ +0.5 (El Niño) and ≥ +1.0 (moderate El Niño); **rainfall** of the previous Aug–Nov in the coastal provinces ≥ 10% below 1991–2020; and **either** of ONI ≥ 0.5 or the rainfall deficit.
- *Late benchmark* (not usable for a January message): Kratie dry-season discharge (Jan–Apr) ≥ 20% below 1991–2020 (GloFAS, simulated; L08). It shows how much a later signal would add.
- *Scores:* hits, misses, false alarms; hit rate H = hits / bad seasons; false-alarm ratio FAR = false alarms / alarms; Peirce skill score PSS = H − F (F = false alarms / good seasons; 0 = no skill, 1 = perfect). With 28 seasons and 7 bad ones the p-value comes from 10,000 random re-orderings of the years.
""")
b.code(SETUP)
b.code(r"""
m = pd.read_csv(CLEAN / 'master_long.csv'); m['is_preliminary'] = m.is_preliminary.astype(bool)
pdim = pd.read_csv(CLEAN / 'province_dim.csv').set_index('province_old'); COAST = pdim.coastal.astype(bool)
oni = pd.read_csv(DATA / 'raw' / 'climate' / 'oni.csv')
dis = pd.read_csv(DATA / 'raw' / 'climate' / 'discharge_dry.csv').query("station == 'Kratie'").set_index('year')
cm = pd.read_csv(CLEAN / 'climate_monthly.csv')
Y0, Y1 = 1997, 2024
d = m[(m.season_short == 'ĐX') & ~m.is_preliminary & ~m.flag_small_area.astype(bool) & m.yield_anom_pct.notna() & m.year.between(Y0, Y1)]
co = d[d.province_old.map(COAST)]
n_loss = co[co.yield_anom_pct <= -10].groupby('year').province_old.nunique().reindex(range(Y0, Y1 + 1), fill_value=0)
who = co[co.yield_anom_pct <= -10].groupby('year').province_old.apply(lambda s: ', '.join(sorted(s))).reindex(range(Y0, Y1 + 1)).fillna('')
oni_ond = oni[oni.season3 == 'OND'].set_index('year').oni
cm = cm[cm.clim_version == m.clim_version.dropna().iloc[0]]          # same climate version as master_long (rice-area points)
rain = cm[cm.province_old.map(COAST).fillna(False).astype(bool) & cm.month.between(8, 11)].groupby(['province_old', 'year']).precip_mm.sum()
yrs_ = rain.index.get_level_values('year')
base = rain[(yrs_ >= 1991) & (yrs_ <= 2020)].groupby('province_old').mean()
rain_anom = (100 * (rain / base.reindex(rain.index.get_level_values(0)).to_numpy() - 1)).groupby('year').mean()
T = pd.DataFrame({'bad': (n_loss >= 2).astype(int), 'n_coastal_loss': n_loss, 'provinces': who,
                  'oni_ond_prev': oni_ond.reindex(np.arange(Y0, Y1 + 1) - 1).to_numpy(),
                  'rain_augnov_prev_pct': rain_anom.reindex(np.arange(Y0, Y1 + 1) - 1).to_numpy(),
                  'kratie_janapr_pct': dis.anom_pct.reindex(range(Y0, Y1 + 1)).to_numpy()}, index=pd.Index(range(Y0, Y1 + 1), name='year'))
TRIG = {'ONI ≥ 0.5 (El Niño)': T.oni_ond_prev >= .5, 'ONI ≥ 1.0': T.oni_ond_prev >= 1.0,
        'Aug–Nov rain ≤ −10%': T.rain_augnov_prev_pct <= -10,
        'ONI ≥ 0.5 or rain ≤ −10%': (T.oni_ond_prev >= .5) | (T.rain_augnov_prev_pct <= -10),
        'late: Kratie Jan–Apr ≤ −20%': T.kratie_janapr_pct <= -20}
for k, v in TRIG.items(): T[k] = v.astype(int)
T.round(1).to_csv(DER / 't23_trigger_table.csv')
print(T.round(1).to_string())
""")
b.code(r"""
rng = np.random.default_rng(SEED)
def skill(alarm, bad):
    alarm, bad = np.asarray(alarm, bool), np.asarray(bad, bool)
    h, mi, fa, cn = (alarm & bad).sum(), (~alarm & bad).sum(), (alarm & ~bad).sum(), (~alarm & ~bad).sum()
    H = h / max(h + mi, 1); F = fa / max(fa + cn, 1)
    return h, mi, fa, cn, H, (fa / max(h + fa, 1)), H - F
rows = []
for k in TRIG:
    a = T[k].to_numpy(); h, mi, fa, cn, H, FAR, PSS = skill(a, T.bad)
    null = np.array([skill(rng.permutation(a), T.bad)[-1] for _ in range(10_000)])
    rows.append(dict(trigger=k, alarms=int(a.sum()), hits=h, misses=mi, false_alarms=fa, correct_quiet=cn,
                     hit_rate=H, false_alarm_ratio=FAR, peirce=PSS, p_perm=(null >= PSS).mean()))
SK = pd.DataFrame(rows); SK.round(3).to_csv(DER / 't23_trigger_skill.csv', index=False)
print(SK.round(2).to_string(index=False))
print('\nBad seasons:', ', '.join(f'{y} ({T.provinces[y]})' for y in T.index[T.bad == 1]))
""")
b.code(r"""
fig, ax = plt.subplots(2, 1, figsize=(13, 6.2), height_ratios=[1, 1.5], sharex=True, layout='constrained')
yrs = T.index.to_numpy()
a = ax[0]
a.bar(yrs, T.n_coastal_loss, color=[hs.ANOM_COLORS[1] if b_ else '#CFCFCF' for b_ in T.bad], width=.75)
for y in yrs[T.bad == 1]: a.text(y, T.n_coastal_loss[y] + .1, str(y), ha='center', fontsize=8, rotation=90, va='bottom')
a.axhline(1.5, color=hs.HOUSE['text'], lw=.8, ls=':'); a.text(yrs[-1] + 1.0, 1.6, 'bad season: ≥ 2 coastal\nprovinces ≥ 10% below trend', fontsize=8, va='bottom')
a.set_ylabel('coastal provinces\n≥10% below trend', fontsize=9); a.set_ylim(0, 4.2); hs.finish_axes(a, 'y')
a.set_title('C25 · Would a mid-January trigger have flagged the bad Đông xuân seasons, 1997–2024? (T23, team-defined twist)', loc='left', fontsize=12.5, fontweight='bold')
a = ax[1]; keys = list(TRIG)
for i, k in enumerate(keys):
    for y in yrs:
        al, bd = T.loc[y, k] == 1, T.loc[y, 'bad'] == 1
        if al and bd: a.scatter(y, i, s=70, color=hs.ANOM_COLORS[1], marker='o', zorder=3)
        elif al: a.scatter(y, i, s=60, facecolors='white', edgecolors=hs.HOUSE['text'], marker='o', zorder=3)
        elif bd: a.scatter(y, i, s=55, color=hs.HOUSE['highlight'], marker='x', zorder=3)
    r = SK.set_index('trigger').loc[k]
    a.text(yrs[-1] + 1.0, i, f'hits {int(r.hits)}/{int(r.hits + r.misses)} · false alarms {int(r.false_alarms)} · PSS {r.peirce:+.2f} (p {r.p_perm:.2f})', va='center', fontsize=8.3)
a.set_yticks(range(len(keys)), keys, fontsize=9); a.invert_yaxis(); a.set_xlim(yrs[0] - .7, yrs[-1] + 11.5)
a.axhline(len(keys) - 1.5, color='#BBBBBB', lw=.8)
for y in yrs[T.bad == 1]: a.axvspan(y - .45, y + .45, color='#EBEBEB', lw=0)
a.set_xticks(yrs[::3]); hs.finish_axes(a, 'x')
from matplotlib.lines import Line2D
a.legend(handles=[Line2D([], [], marker='o', ls='', color=hs.ANOM_COLORS[1], label='alarm, bad season (hit)'),
                  Line2D([], [], marker='o', ls='', mfc='white', mec=hs.HOUSE['text'], label='alarm, normal season (false alarm)'),
                  Line2D([], [], marker='x', ls='', color=hs.HOUSE['highlight'], label='no alarm, bad season (miss)')],
         loc='upper center', bbox_to_anchor=(.4, -.12), ncol=3, frameon=False, fontsize=8.5)
fig.text(.01, -.06, 'ONI = NOAA CPC Oct–Dec mean of the year before the harvest; rain = Aug–Nov total of the coastal provinces vs 1991–2020 (ERA5 via Open-Meteo); '
         'late benchmark = Kratie Jan–Apr discharge (GloFAS, simulated, L08) — known only in April. PSS = Peirce skill score; p from 10,000 re-orderings of years. '
         'Yields: GSO via 01_data, robust LOESS trend. Association, not a forecast model.', fontsize=7.5, wrap=True)
hs.export_figure(fig, FIG / 'C25_early_warning'); plt.show()
""")
b.md(r"""
**Team to write (T23, not AI):** the 1–2 page twist response (`report/T23/twist_response`): what the client asked, which trigger you would recommend (or not) and why, what a member would experience in a typical decade (alarms, false alarms, misses), the seasons no trigger flagged and what that implies for the message wording, and limits (28 seasons; seven bad ones; GloFAS is simulated; ONI is basin-wide).
""")
b.code(r"""
assert (FIG / 'C25_early_warning.png').exists()
print('08_twist outputs written')
""")
b.write(Path(sys.argv[1]) / 'notebooks' / '08_twist.ipynb')
