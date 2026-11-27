"""P12 audit: run in Final Project, or set P12_BASE. Expanding-origin pre-season sensitivity."""
import os
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from threadpoolctl import threadpool_limits

root=Path(os.environ.get('P12_BASE','.'))
m=pd.read_csv(root/'data/clean/master_long.csv')
assert len(m)==1209 and not m.duplicated(['province_old','season_code','year']).any()
d=m[(m.season_code=='DONG_XUAN') & ~m.is_preliminary & ~m.flag_small_area & m.yield_t_ha.notna()].copy()
d=d[~(d.province_old.isin(['Cần Thơ','Hậu Giang']) & (d.year<2004))]
# Previous harvest's raw weather avoids full-period anomaly normalisation and current-season information.
fx=['precip_mm','tmean_c','hot_days_35','q_kratie_dry_mean_m3s']
lag=m.loc[m.season_code=='DONG_XUAN',['province_old','year',*fx]].copy()
lag.year+=1
d=d.drop(columns=fx).merge(lag,on=['province_old','year'],validate='one_to_one').dropna(subset=fx)
records=[]
with threadpool_limits(1):
    for year in range(2012,2025):
        train=[]; test=[]
        for p,v in d.groupby('province_old'):
            history=v[v.year<year].copy()
            target=v[v.year==year].copy()
            if len(history)<8 or target.empty:
                continue
            fit=LinearRegression().fit(history[['year']],history.yield_t_ha)
            for frame in [history,target]:
                frame['trend']=fit.predict(frame[['year']])
                frame['anomaly']=100*(frame.yield_t_ha/frame.trend-1)
            train.append(history);test.append(target)
        tr=pd.concat(train);te=pd.concat(test)
        te['zero']=0.
        means=tr.groupby('province_old')[fx+['anomaly']].transform('mean')
        fe=LinearRegression(fit_intercept=False).fit(tr[fx]-means[fx],tr.anomaly-means.anomaly)
        intercept=(tr.anomaly-fe.predict(tr[fx])).groupby(tr.province_old).mean()
        te['FE']=fe.predict(te[fx])+te.province_old.map(intercept)
        for name,est in [('ridge',make_pipeline(StandardScaler(),Ridge(alpha=10))),('boost',HistGradientBoostingRegressor(max_depth=3,max_iter=200,learning_rate=.05,random_state=2026))]:
            te[name]=est.fit(tr[fx],tr.anomaly).predict(te[fx])
        records.append(te)
z=pd.concat(records)
out=root/'data/derived'
z[['province_old','year','yield_t_ha','trend','anomaly','zero','FE','ridge','boost']].to_csv(out/'t19_forward_audit.csv',index=False)
for label,v in [('all',z),('without_BT',z[z.province_old!='Bến Tre']),('without_2016_2020',z[~z.year.isin([2016,2020])])]:
    print(label,len(v),v.province_old.nunique(),[(k,round((v[k]-v.anomaly).abs().mean(),3),round(1-((v[k]-v.anomaly)**2).sum()/(v.anomaly**2).sum(),3)) for k in ['zero','FE','ridge','boost']])
