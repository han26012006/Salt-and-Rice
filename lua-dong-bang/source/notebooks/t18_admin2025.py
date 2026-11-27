"""Run from Final Project. Outputs are retrospective screening scenarios, not forecasts."""
import os
from pathlib import Path
import numpy as np
import pandas as pd

base = Path(os.environ.get("P12_BASE", "."))
clean, out = base / "data/clean", base / "data/derived"
out.mkdir(parents=True, exist_ok=True)
rice = pd.read_csv(clean / "master_long.csv")
rice = rice.loc[(rice.season_code == "DONG_XUAN") & rice.year.between(2004, 2024) & ~rice.is_preliminary]
cross = pd.read_csv(clean / "crosswalk_2025.csv").set_index("province_old").province_new_2025
assert not rice.duplicated(["province_old", "year"]).any()
assert rice.province_old.map(cross).eq(rice.province_new_2025).all()
socio = pd.read_csv(clean / "socio_context.csv").query("year == 2024").set_index("unit_name")
dem = pd.read_csv(clean / "province_dim.csv").set_index("province_old")
annual, static = [], {}
for place, members in cross.groupby(cross):
    if place == "Tây Ninh":
        continue
    names = members.index
    social = socio.loc[names]
    income = social.income_pc_month_kvnd
    population = social.population_k
    assert social[["population_k","income_pc_month_kvnd","income_agri_pc_month_kvnd"]].notna().all().all()
    assert dem.loc[names,["n_pixels","share_le_1p0m"]].notna().all().all()
    static[place] = [np.average(dem.loc[names,"share_le_1p0m"],weights=dem.loc[names,"n_pixels"]),
                     -np.average(income,weights=population),
                     np.sum(social.income_agri_pc_month_kvnd*population)/np.sum(income*population)]
    for year, g in rice[rice.province_old.isin(names)].groupby("year"):
        g = g.set_index("province_old").reindex(names)
        cols = ["area_ha","production_t","spei3_min","ev_salinity_status"]
        if g[cols].isna().any().any() or g.area_ha.sum() <= 0:
            continue
        annual.append([place,year,g.production_t.sum()/g.area_ha.sum(),
                       np.average(g.spei3_min.le(-1),weights=g.area_ha),
                       np.average(g.ev_salinity_status.eq("documented"),weights=g.area_ha)])
panel = pd.DataFrame(annual,columns=["province","year","yield_t_ha","dry_share","documented_salinity_share"])
panel.to_csv(out/"t18_admin2025_inputs.csv",index=False)
results = []
for scenario, places in [("common_5",sorted(static)),("long_4",sorted(set(static)-{"Cà Mau"}))]:
    selected = panel[panel.province.isin(places)]
    years = sorted(selected.groupby("year").filter(lambda g:len(g)==len(places)).year.unique())
    subset = selected[selected.year.isin(years)]
    def matrix(column):
        return subset.pivot(index="year",columns="province",values=column).loc[years,places].to_numpy()
    yields = matrix("yield_t_ha")
    fit = np.column_stack([np.polyval(np.polyfit(years,v,1),years) for v in yields.T])
    downside = np.maximum(0,100*(1-yields/fit))
    drought, salt = matrix("dry_share"), matrix("documented_salinity_share")
    low, income_risk, dependence = np.array([static[p] for p in places]).T
    def normalize(v):
        return (v-v.min())/np.ptp(v) if np.ptp(v)>0 else np.zeros_like(v)
    def pillars(idx):
        hazard=(normalize(drought[idx].mean(0))+normalize(salt[idx].mean(0))+normalize(low))/3
        sensitivity=normalize(downside[idx].mean(0))
        capacity=(normalize(income_risk)+normalize(dependence))/2
        return np.array([hazard,sensitivity,capacity])
    baseline=pillars(np.arange(len(years)))
    rng=np.random.default_rng(20261120)
    ranks=[]
    for repeat in range(10000):
        idx=rng.integers(len(years),size=len(years))
        score=rng.dirichlet([2,2,2]) @ pillars(idx)
        ranks.append(1+(score[:,None]<score[None,:]).sum(axis=1))
    ranks=np.array(ranks)
    for j,p in enumerate(places):
        results.append(dict(scenario=scenario,province=p,years="|".join(map(str,years)),n_years=len(years),
                            hazard=baseline[0,j],sensitivity=baseline[1,j],capacity_risk=baseline[2,j],
                            score=baseline[:,j].mean(),p_top1=(ranks[:,j]==1).mean(),
                            p_top3=(ranks[:,j]<=3).mean(),rank_p05=np.percentile(ranks[:,j],5),
                            rank_p95=np.percentile(ranks[:,j],95)))
result=pd.DataFrame(results).sort_values(["scenario","score"],ascending=[True,False])
result.to_csv(out/"t18_risk_admin2025.csv",index=False)
print(result[["scenario","province","n_years","score","p_top1","p_top3"]].to_string(index=False))

