from pathlib import Path
import os
import pandas as pd
import numpy as np
from xgboost import XGBRegressor
root=Path(os.environ.get('P12_BASE','.'))
m=pd.read_csv(root/'data/clean/master_long.csv')
dim=pd.read_csv(root/'data/clean/province_dim.csv').set_index('province_old')
fx=['precip_anom_pct','tmean_anom_c','tmax_anom_c','hot_days_anom','spei3_min','oni_mean','q_kratie_dry_anom_pct','coastal','elev_median_m','share_le_1p0m']
d=m[(m.season_code=='DONG_XUAN') & ~m.is_preliminary & ~m.flag_small_area & m.year.between(1997,2024)]
d=d[~(d.province_old.isin(['Cần Thơ','Hậu Giang']) & (d.year<2004))].join(dim[fx[-2:]],on='province_old').dropna(subset=fx+['yield_anom_pct'])
assert len(d)==330
rs=[]
for group in ['year','province_old']:
    preds=[]
    for h in d[group].unique():
        tr=d[d[group]!=h];te=d[d[group]==h]
        model=XGBRegressor(max_depth=3,n_estimators=200,learning_rate=.05,objective='reg:squarederror',random_state=2026,n_jobs=1)
        model.fit(tr[fx],tr.yield_anom_pct)
        preds.append(te[['year','province_old','yield_anom_pct']].assign(pred=model.predict(te[fx]),scheme=group))
    z=pd.concat(preds)
    e=z.pred-z.yield_anom_pct
    print(group,len(z),e.abs().mean(),1-(e**2).sum()/(z.yield_anom_pct**2).sum())
    rs.append(z)
pd.concat(rs).to_csv(root/'data/derived/t19_xgb_audit.csv',index=False)
