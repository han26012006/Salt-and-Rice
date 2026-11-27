"""Independent equal-weight reconstruction and specification checks. Run at project root."""
from pathlib import Path
import numpy as np
import pandas as pd
root=Path.cwd()
clean=root/'data/clean'
out=root/'data/derived'
panel=pd.read_csv(out/'t18_admin2025_inputs.csv')
rank=pd.read_csv(out/'t18_risk_admin2025.csv')
cw=pd.read_csv(clean/'crosswalk_2025.csv').set_index('province_old').province_new_2025
dem=pd.read_csv(clean/'province_dim.csv').set_index('province_old')
soc=pd.read_csv(clean/'socio_context.csv').query('year==2024').set_index('unit_name')
static={}
for name,v in cw.groupby(cw):
    dd=dem.loc[v.index];s=soc.loc[v.index];pop=s.population_k
    static[name]=[np.average(dd.share_le_1p0m,weights=dd.n_pixels),
                  -np.average(s.income_pc_month_kvnd,weights=pop),
                  (s.income_agri_pc_month_kvnd*pop).sum()/(s.income_pc_month_kvnd*pop).sum()]
def score(data,exclude=None):
    rows={}
    for name,g in data.groupby('province'):
        y=g.yield_t_ha.to_numpy();x=g.year.to_numpy()
        fitted=np.polyval(np.polyfit(x,y,1),x)
        rows[name]=[g.dry_share.mean(),g.documented_salinity_share.mean(),np.maximum(0,1-y/fitted).mean(),*static[name]]
    v=pd.DataFrame.from_dict(rows,orient='index',columns=['dry','salt','loss','dem','income','agri'])
    z=(v-v.min())/(v.max()-v.min()).replace(0,1)
    return (z[[k for k in ['dry','salt','dem'] if k!=exclude]].mean(axis=1)+z.loss+z[['income','agri']].mean(axis=1))/3
tests=[]
for scenario,g in rank.groupby('scenario'):
    years=list(map(int,g.years.iloc[0].split('|')))
    d=panel[panel.year.isin(years)&panel.province.isin(g.province)]
    baseline=score(d)
    assert np.allclose(baseline,g.set_index('province').loc[baseline.index,'score'])
    for spec,s in [('base',baseline),('no_lowland',score(d,'dem')),('no_salt_documentation',score(d,'salt'))]+[(f'omit_{y}',score(d[d.year!=y])) for y in years]:
        for p,val in s.items():tests.append([scenario,spec,p,val,s.rank(ascending=False)[p]])
    if scenario=='common_5':
        s=score(d[d.province!='Cà Mau'])
        for p,val in s.items(): tests.append(['same_10_years_4','base',p,val,s.rank(ascending=False)[p]])
result=pd.DataFrame(tests,columns=['sample','spec','province','score','rank'])
result.to_csv(out/'audit_rank_sensitivity.csv',index=False)
print(result[result['rank']==1].groupby(['sample','province']).size())
print(result[result.spec.isin(['no_lowland','no_salt_documentation']) & result['rank'].eq(1)].to_string(index=False))
