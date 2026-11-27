"""Builds notebooks/06_story.ipynb (M9, T22). Run: python build_06_story.py <Final Project folder>"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from nbcommon import Book, SETUP

b = Book()
b.md(r"""
# P12 Salt and Rice · 06_story (M9, T22)

| Item | Content |
|---|---|
| Module | M9 Interaction, animation and story: C19 explorer (≥ 3 controls, linked views), C20 animated map of the ĐX anomaly vs small multiples |
| Owner | Thư (T22 lead), Đ.Minh, Hân (support) |
| Inputs | `data/clean/master_long.csv`, `event_panel.csv`, `province_dim.csv`, `P12_Admin_Pre2025.geojson`, `P12_Admin2025.geojson`; `data/derived/risk_rank.csv` (T18, written by `03_structure`) |
| Outputs | `report/P12_Explorer.html` (C19), `report/figures/C20_anomaly_animation.html`, `C20_small_multiples` (PNG + PDF) |
| Revised 23/11/2026 | By Đ.Minh with an AI assistant (log it). The 19/11 notebook repeated the T20 code from `04_multivariate` and had the explorer only. Kept: the explorer idea, its controls and the weight sliders tied to the T18 Monte Carlo. Added: a boundary toggle (13 old provinces / 2025 provinces) as the brief asks, event-year marks, a linked view (click a ranked province to open its series), the house typeface and colours, and C20 (animation + small multiples) so T24 can test which works better. |
| Story | storyboard and Big Idea v1: `evidence/sketches_storyboard/`, `Big_Idea_v1.md` (team) |
""")
b.code(SETUP)
b.code(r"""
# ---- data for the explorer (C19). Same robust LOESS trend as 01_data for every series, both boundaries (24/11).
from statsmodels.nonparametric.smoothers_lowess import lowess
from shapely.geometry import shape, mapping
m = pd.read_csv(CLEAN / 'master_long.csv'); m['is_preliminary'] = m.is_preliminary.astype(bool)
evp = pd.read_csv(CLEAN / 'event_panel.csv')
rr = pd.read_csv(DER / 'risk_rank.csv')
pdim = pd.read_csv(CLEAN / 'province_dim.csv').set_index('province_old')
SEASONS = {'DONG_XUAN': 'Đông Xuân', 'HE_THU_THU_DONG': 'Hè Thu + Thu Đông', 'MUA': 'Mùa', 'CA_NAM': 'Cả năm (3 vụ cộng lại)'}

def robust_trend(years, y, frac=0.5):
    # identical to 01_data: robust LOESS (3 bisquare iterations) on official years 1995–2024, extended with the last slope
    ok = np.isfinite(y) & (years <= 2024)
    if ok.sum() < 10: return np.full(len(y), np.nan)
    f = lowess(y[ok], years[ok], frac=frac, it=3, return_sorted=True)
    xs, ix = np.unique(f[:, 0], return_index=True); ys = f[ix, 1]
    out = np.interp(years, xs, ys)
    hi = years > xs[-1]; out[hi] = ys[-1] + (ys[-1] - ys[-4]) / (xs[-1] - xs[-4]) * (years[hi] - xs[-1])
    return out

base = m[m.has_data & m.area_ha.gt(0)][['province_old', 'province_new_2025', 'season_code', 'year', 'is_preliminary', 'area_ha',
                                         'production_t', 'yield_t_ha', 'yield_trend_t_ha', 'yield_anom_pct', 'flag_small_area']].copy()
base = base[~(base.province_old.isin(['Cần Thơ', 'Hậu Giang']) & (base.year < 2004))]   # before 2004 Cần Thơ included Hậu Giang (L03)
ca = base.groupby(['province_old', 'province_new_2025', 'year'], as_index=False).agg(
    area_ha=('area_ha', 'sum'), production_t=('production_t', 'sum'), is_preliminary=('is_preliminary', 'max'))
ca['season_code'] = 'CA_NAM'; ca['yield_t_ha'] = ca.production_t / ca.area_ha; ca['flag_small_area'] = ca.area_ha < 5000
for p, g_ in ca.groupby('province_old'):
    g_ = g_.sort_values('year'); tr = robust_trend(g_.year.to_numpy(float), g_.yield_t_ha.to_numpy(float))
    ca.loc[g_.index, 'yield_trend_t_ha'] = tr
ca['yield_anom_pct'] = 100 * (ca.yield_t_ha / ca.yield_trend_t_ha - 1)
old = pd.concat([base, ca], ignore_index=True)
old = old.merge(evp[['province_old', 'year', 'ev_documented']], on=['province_old', 'year'], how='left')

# 2025 provinces: sums of the old provinces they contain, only in years where every member reports (no partial sums)
members = pdim.groupby('province_new_2025').size()
agg = base.groupby(['province_new_2025', 'season_code', 'year'], as_index=False).agg(
    area_ha=('area_ha', 'sum'), production_t=('production_t', 'sum'), n=('province_old', 'nunique'), is_preliminary=('is_preliminary', 'max'))
need = base.groupby(['province_new_2025', 'season_code']).province_old.nunique().rename('need')   # members that grow this season at all
agg = agg.join(need, on=['province_new_2025', 'season_code'])
agg = agg[(agg.n == agg.need) | ((agg.province_new_2025 == 'Cần Thơ') & (agg.year < 2004) & (agg.n == agg.need - 1))]
agg_ca = agg.groupby(['province_new_2025', 'year'], as_index=False).agg(area_ha=('area_ha', 'sum'), production_t=('production_t', 'sum'),
                                                                       is_preliminary=('is_preliminary', 'max'))
agg_ca['season_code'] = 'CA_NAM'
new = pd.concat([agg.drop(columns=['n', 'need']), agg_ca], ignore_index=True)
new['yield_t_ha'] = new.production_t / new.area_ha
for (p, s), g_ in new.groupby(['province_new_2025', 'season_code']):
    g_ = g_.sort_values('year'); new.loc[g_.index, 'yield_trend_t_ha'] = robust_trend(g_.year.to_numpy(float), g_.yield_t_ha.to_numpy(float))
new['yield_anom_pct'] = 100 * (new.yield_t_ha / new.yield_trend_t_ha - 1)
new['flag_small_area'] = new.area_ha < 5000

def pack(d, key):
    d = d.rename(columns={key: 'p', 'season_code': 's', 'year': 'y', 'yield_t_ha': 'v', 'yield_trend_t_ha': 'tr', 'yield_anom_pct': 'a',
                          'production_t': 't', 'area_ha': 'ar', 'is_preliminary': 'pre', 'flag_small_area': 'sm'})
    d['e'] = d.get('ev_documented', np.nan)
    d = d[['p', 's', 'y', 'v', 'tr', 'a', 't', 'ar', 'pre', 'sm', 'e']].copy()
    for c, k in [('v', 3), ('tr', 3), ('a', 1), ('t', 0), ('ar', 0)]: d[c] = d[c].round(k)
    d['pre'] = d.pre.astype(int); d['sm'] = d.sm.fillna(False).astype(int)
    return d.sort_values(['p', 's', 'y'])
D_old, D_new = pack(old, 'province_old'), pack(new, 'province_new_2025')
print('old rows:', len(D_old), '| 2025 rows:', len(D_new), '| 2025 provinces:', sorted(D_new.p.unique()))

def slim(path, key):
    g = json.load(open(path, encoding='utf-8'))
    rnd = lambda c: [rnd(x) for x in c] if isinstance(c[0], (list, tuple)) else [round(c[0], 3), round(c[1], 3)]
    return {'type': 'FeatureCollection', 'features': [
        {'type': 'Feature', 'id': f['properties'][key], 'properties': {'name': f['properties'][key]},
         'geometry': (lambda gg: {'type': gg['type'], 'coordinates': rnd(gg['coordinates'])})(mapping(shape(f['geometry']).simplify(0.003, preserve_topology=True)))}
        for f in g['features']]}
GEO = {'old': slim(CLEAN / 'P12_Admin_Pre2025.geojson', 'province_old'), 'new': slim(CLEAN / 'P12_Admin2025.geojson', 'province_new_2025')}
RISK = rr[['province_old', 'pillar_hazard', 'pillar_sensitivity', 'pillar_capacity', 'p_top3', 'rank_median', 'rank_p05', 'rank_p95']].copy()
RISK['new'] = RISK.province_old.map(pdim.province_new_2025)
""")
b.md(r"""
## C19 · Explorer (Plotly, one HTML file)

Rebuilt on 24/11 with **Plotly** (the brief: "ipywidgets or plotly"); the 23/11 version drew SVG by hand. Controls (each answers a client question): **boundary** (13 old provinces / 2025 provinces), **season**, **measure** (yield, % vs trend, production, planted area), **years from–to** (the second list never allows an end before the start), **province** (or click the map), and three **weight sliders** for the pilot ranking. Linked views: map ↔ series ↔ ranking (clicking a bar or a map area selects the province everywhere). The % vs trend uses the same robust LOESS trend for both boundaries, stated beside the selector. The ranking stays on the 13 old provinces (L29) and shows, next to the score for the chosen weights, the Monte Carlo P(top 3) from T18, so a user can see when a preferred weighting is not robust.
""")
b.code(r"""
EXPLORER = r'''<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">__FONT__
<script src="https://cdn.plot.ly/plotly-2.35.2.min.js" charset="utf-8"></script>
<title>P12 · Lúa và hạn mặn ĐBSCL · Explorer</title><style>
:root{--ink:#1B2A17;--mute:#55634F;--line:#E3E5E3;--bg:#F4F5F4;--card:#FFFFFF;--accent:#D2452B;--loss:#813C0F;--gain:#1F6954}
*{box-sizing:border-box} body{margin:0;font:15px/1.45 'Be Vietnam Pro',Arial,sans-serif;color:var(--ink);background:var(--bg)}
header{padding:22px 28px 6px;max-width:1280px;margin:auto} h1{font-size:24px;margin:0} header p{margin:4px 0 0;color:var(--mute);font-size:13.5px}
.bar{position:sticky;top:0;z-index:5;background:rgba(247,247,245,.96);backdrop-filter:blur(4px);border-bottom:1px solid var(--line)}
.controls{max-width:1280px;margin:auto;padding:10px 28px;display:flex;flex-wrap:wrap;gap:10px 18px;align-items:end}
.controls label{display:flex;flex-direction:column;font-size:12px;color:var(--mute);gap:3px}
select{font:inherit;font-size:14px;padding:6px 8px;border:1px solid #CFCFCF;border-radius:6px;background:#fff;color:var(--ink);min-width:110px}
.method{font-size:12px;color:var(--mute);max-width:330px}
main{max-width:1280px;margin:auto;padding:14px 28px 28px;display:grid;grid-template-columns:1fr 1.35fr;gap:16px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px}
.card h2{font-size:16px;margin:0 0 2px} .card .sub{font-size:12.5px;color:var(--mute);margin:0 0 6px}
.wide{grid-column:1/-1} .kpis{display:flex;gap:22px;flex-wrap:wrap;margin:4px 0 2px} .kpi b{display:block;font-size:22px}
.kpi span{font-size:12px;color:var(--mute)} .sliders{display:flex;gap:22px;flex-wrap:wrap;margin:6px 0}
.sliders label{font-size:13px} input[type=range]{width:150px;accent-color:var(--accent)} .note{font-size:12.5px;color:var(--mute)}
.warn{color:#813C0F;font-size:12.5px;min-height:1em} footer{max-width:1280px;margin:auto;padding:0 28px 30px;font-size:12px;color:var(--mute)}
@media(max-width:900px){main{grid-template-columns:1fr}.controls,header,main,footer{padding-left:14px;padding-right:14px}}
</style></head><body>
<header><h1>Lúa Đông Xuân và hạn mặn ở Đồng bằng sông Cửu Long</h1>
<p>Explorer cho Liên minh Lúa gạo Mekong (P12). Chọn địa giới, vụ, chỉ số, khoảng năm; bấm một tỉnh trên bản đồ hoặc trong bảng xếp hạng. Số liệu quá khứ, không phải dự báo.</p></header>
<div class="bar"><div class="controls">
<label>Địa giới<select id="bnd"><option value="old">13 tỉnh cũ (trước 07/2025)</option><option value="new">6 tỉnh mới (từ 07/2025)</option></select></label>
<label>Vụ<select id="season"></select></label>
<label>Chỉ số<select id="metric"><option value="a">% so với xu hướng</option><option value="v">Năng suất (t/ha)</option><option value="t">Sản lượng (nghìn tấn)</option><option value="ar">Diện tích (nghìn ha)</option></select></label>
<label>Từ năm<select id="y0"></select></label><label>Đến năm<select id="y1"></select></label>
<label>Tỉnh<select id="prov"></select></label>
<div class="method" id="method"></div></div></div>
<main>
<section class="card"><h2 id="mapTitle"></h2><p class="sub" id="mapSub"></p><div id="map" style="height:400px"></div><div id="legend" style="font-size:11.5px;color:#4a4c56"></div></section>
<section class="card"><h2 id="serTitle"></h2><p class="sub" id="serSub"></p><div class="kpis" id="kpis"></div><div id="series" style="height:330px"></div><p class="warn" id="warn"></p></section>
<section class="card wide"><h2>Chọn tỉnh thí điểm: thay trọng số, xem thứ hạng có còn đứng vững</h2>
<p class="sub">Điểm = trung bình có trọng số của ba trụ (đã chuẩn hóa 0–1, 13 tỉnh cũ, T18). Cột phải: tỷ lệ 10.000 lần chạy Monte Carlo mà tỉnh vào nhóm 3 cao nhất; tỷ lệ này không đổi theo thanh trượt, nên khi một tỉnh lên cao chỉ nhờ trọng số bạn chọn thì hai cột sẽ lệch nhau.</p>
<div class="sliders"><label>Nguy cơ (hạn mặn, đất thấp) <input type="range" id="wh" min="0" max="100" value="33"> <b id="wh_o"></b></label>
<label>Độ nhạy (sụt năng suất năm có sự kiện) <input type="range" id="ws" min="0" max="100" value="33"> <b id="ws_o"></b></label>
<label>Năng lực ứng phó thấp (thu nhập, nghèo, phụ thuộc nông nghiệp) <input type="range" id="wc" min="0" max="100" value="34"> <b id="wc_o"></b></label></div>
<div id="rank" style="height:470px"></div><p class="note">Xếp hạng chỉ tính cho 13 tỉnh cũ: tỉnh mới gộp 2–3 tỉnh cũ (Vĩnh Long = Vĩnh Long + Bến Tre + Trà Vinh) nên một giá trị chung sẽ che các tỉnh mất mùa nặng; tên tỉnh mới ghi trong ngoặc (L29).</p></section>
</main>
<footer>Nguồn: Tổng cục Thống kê (NSO) diện tích, sản lượng, năng suất theo tỉnh và vụ; bảng sự kiện hạn mặn T05 (≥1 nguồn độc lập); xếp hạng T18 (Monte Carlo 10.000 lần); địa giới theo Nghị quyết 202/2025/QH15. Năm 2025 là số sơ bộ (điểm rỗng). Diện tích dưới 5.000 ha cho số nhiễu (L06). Nhóm P12, UEH.</footer>
<script>
const DATA={old:__OLD__,new:__NEW__},GEO=__GEO__,RISK=__RISK__,S=__SEASONS__,BINS=__BINS__,COLS=__COLS__;
const el=id=>document.getElementById(id),fmt=(x,d=1)=>x==null||isNaN(x)?'–':x.toLocaleString('vi-VN',{maximumFractionDigits:d,minimumFractionDigits:d});
const MET={a:{n:'% so với xu hướng',u:'%',d:1},v:{n:'Năng suất',u:'t/ha',d:2},t:{n:'Sản lượng',u:'nghìn tấn',d:0},ar:{n:'Diện tích',u:'nghìn ha',d:1}};
const val=(r,m)=>m==='t'?(r.t==null?null:r.t/1000):m==='ar'?(r.ar==null?null:r.ar/1000):r[m];
const FONT={family:"'Be Vietnam Pro',Arial,sans-serif",color:'#1B2A17',size:12},CFG={displaylogo:false,responsive:true,modeBarButtonsToRemove:['lasso2d','select2d']};
function binColor(v){if(v==null||isNaN(v))return '#D9D9D9';let i=BINS.findIndex((b,k)=>k<BINS.length-1&&v>=b&&v<BINS[k+1]);if(i<0)i=v<BINS[0]?0:COLS.length-1;return COLS[i]}
function stepScale(lo,hi){const e=[lo,...BINS.slice(1,-1),hi],f=e.map(x=>(x-lo)/(hi-lo)),s=[];COLS.forEach((c,i)=>{s.push([f[i],c],[f[i+1],c])});return s}
const opt=(id,a,keep)=>{const s=el(id),v=keep??s.value;s.replaceChildren(...a.map(([k,l])=>new Option(l,k)));if([...s.options].some(o=>o.value==v))s.value=v};
opt('season',Object.entries(S),'DONG_XUAN');
function years(){const D=DATA[el('bnd').value].filter(r=>r.s===el('season').value);return [...new Set(D.map(r=>r.y))].sort((a,b)=>a-b)}
function fillYears(){const ys=years();opt('y0',ys.map(y=>[y,y+(y>2024?'*':'')]),el('y0').value||Math.max(ys[0],2004));
  const y0=+el('y0').value;opt('y1',ys.filter(y=>y>=y0).map(y=>[y,y+(y>2024?'* sơ bộ':'')]),el('y1').value||2024);if(+el('y1').value<y0)el('y1').value=y0}
function fillProv(){const ps=[...new Set(DATA[el('bnd').value].map(r=>r.p))].sort((a,b)=>a.localeCompare(b,'vi'));opt('prov',ps.map(p=>[p,p]),el('prov').value||(el('bnd').value==='old'?'Trà Vinh':'Vĩnh Long'))}
function method(){el('method').textContent=el('metric').value==='a'?'% so với xu hướng = lệch khỏi đường xu hướng của chính tỉnh đó (LOESS chịu ngoại lai, 1995–2024), cùng một cách tính cho cả hai địa giới.':'Tỉnh mới = cộng các tỉnh cũ, chỉ những năm mọi tỉnh thành phần đều có số.'}
function binIdx(v){if(v==null||isNaN(v))return null;let i=BINS.findIndex((b,k)=>k<BINS.length-1&&v>=b&&v<BINS[k+1]);return i<0?(v<BINS[0]?0:COLS.length-1):i}
const CLS=['< −50','−50…−20','−20…−10','−10…−5','−5…−2','±2','+2…+5','+5…+10','+10…+20','> +20'];
function seqColor(v,lo,hi){if(v==null||isNaN(v))return '#D9D9D9';const t=Math.max(0,Math.min(1,(v-lo)/((hi-lo)||1))),c=[[241,248,236],[197,225,187],[152,199,136],[104,169,80],[66,136,36],[43,101,14],[25,67,5]];
  const n=c.length-1,k=Math.min(n-1,Math.floor(t*n)),u=t*n-k,m=c[k].map((x,i)=>Math.round(x+(c[k+1][i]-x)*u));return 'rgb('+m.join(',')+')'}
function rings(g){const P=g.type==='MultiPolygon'?g.coordinates:[g.coordinates];const X=[],Y=[];P.forEach(poly=>{poly[0].forEach(([x,y])=>{X.push(x);Y.push(y)});X.push(null);Y.push(null)});return [X,Y]}
function drawMap(){const b=el('bnd').value,s=el('season').value,m=el('metric').value,y1=+el('y1').value,D=DATA[b].filter(r=>r.s===s&&r.y===y1);
  const byP=Object.fromEntries(D.map(r=>[r.p,r])),sel=el('prov').value,vals=D.map(r=>val(r,m)).filter(v=>v!=null),lo=Math.min(...vals),hi=Math.max(...vals);
  const tr=GEO[b].features.map(f=>{const p=f.id,r=byP[p],v=r?val(r,m):null,[X,Y]=rings(f.geometry);
    const name=(b==='new'&&p==='Tây Ninh'?'Tây Ninh (chỉ phần Long An cũ)':p)+(r&&r.pre?' (sơ bộ)':'')+(r&&r.sm?' · diện tích <5.000 ha':'');
    return {type:'scatter',mode:'lines',x:X,y:Y,fill:'toself',fillcolor:m==='a'?binColor(v):seqColor(v,lo,hi),line:{color:p===sel?'#1B2A17':'#A8A8A8',width:p===sel?3:.8},
      name:p,hoveron:'fills',text:name+'<br>'+MET[m].n+': '+(v==null?'không có số':fmt(v,MET[m].d)+' '+MET[m].u),hoverinfo:'text',showlegend:false}});
  Plotly.react('map',tr,{font:FONT,margin:{l:0,r:0,t:0,b:0},xaxis:{visible:false,fixedrange:true},yaxis:{visible:false,scaleanchor:'x',fixedrange:true},
    plot_bgcolor:'#FFFFFF',paper_bgcolor:'#FFFFFF',hovermode:'closest'},CFG);
  el('legend').innerHTML=m==='a'?CLS.map((l,i)=>'<span style="display:inline-flex;align-items:center;gap:4px;margin:2px 8px 2px 0"><i style="width:14px;height:10px;background:'+COLS[i]+';border:1px solid #bbb;display:inline-block"></i>'+l+'</span>').join('')+' %':
    '<span>thấp '+fmt(lo,MET[m].d)+'</span> <i style="display:inline-block;width:120px;height:10px;background:linear-gradient(90deg,#F1F8EC,#98C788,#428824,#194305);border:1px solid #bbb;vertical-align:middle"></i> <span>cao '+fmt(hi,MET[m].d)+' '+MET[m].u+'</span>';
  el('mapTitle').textContent=MET[m].n+' · '+S[s]+' '+y1+(y1>2024?' (sơ bộ)':'');el('mapSub').textContent=(b==='old'?'13 tỉnh cũ':'6 tỉnh mới')+'. Bấm vào một tỉnh để xem chuỗi năm; xám = không có số.'+(m==='a'?' Nâu = thấp hơn xu hướng, nâu đậm nhất = mất trên 50%.':'')}
function drawSeries(){const b=el('bnd').value,s=el('season').value,m=el('metric').value,y0=+el('y0').value,y1=+el('y1').value,p=el('prov').value;
  const R=DATA[b].filter(r=>r.p===p&&r.s===s&&r.y>=y0&&r.y<=y1).sort((a,c)=>a.y-c.y);el('warn').textContent='';
  el('serTitle').textContent=(p==='Tây Ninh'&&b==='new'?'Tây Ninh (chỉ phần Long An cũ)':p)+' · '+S[s];el('serSub').textContent=MET[m].n+', '+y0+'–'+y1+(b==='new'?' · tỉnh mới':'');
  if(!R.length){Plotly.purge('series');el('kpis').innerHTML='';el('warn').textContent='Tỉnh này không trồng vụ '+S[s]+' trong khoảng năm đã chọn (hoặc thiếu số liệu của một tỉnh thành phần).';return}
  const x=R.map(r=>r.y),y=R.map(r=>val(r,m)),tr=[];
  if(m==='a'){tr.push({type:'bar',x:x,y:y,marker:{color:y.map(binColor),line:{color:'#8A8A8A',width:.5},pattern:{shape:y.map(v=>v<0?'/':''),fgcolor:'#5A5A5A',size:5}},
     hovertemplate:'%{x}: %{y:+.1f}%<extra></extra>',name:'% so với xu hướng'})}
  else{tr.push({type:'scatter',mode:'lines+markers',x:x,y:y,line:{color:'#1B2A17',width:2},marker:{size:6,color:R.map(r=>r.pre?'#fff':'#1B2A17'),line:{color:'#1B2A17',width:1.5}},
     name:MET[m].n,hovertemplate:'%{x}: %{y:,.'+MET[m].d+'f} '+MET[m].u+'<extra></extra>'});
   if(m==='v')tr.push({type:'scatter',mode:'lines',x:x,y:R.map(r=>r.tr),line:{color:'#8A8A8A',dash:'dash',width:1.5},name:'xu hướng (LOESS)',hoverinfo:'skip'})}
  const ev=R.filter(r=>r.e===1);if(ev.length)tr.push({type:'scatter',mode:'markers',x:ev.map(r=>r.y),y:ev.map(r=>m==='a'?Math.max(val(r,m),0)+3:val(r,m)),
     marker:{symbol:'triangle-down',size:10,color:'#8E2A1E',line:{color:'#1B2A17',width:1}},name:'năm có ghi nhận hạn/mặn',hovertemplate:'%{x}: có ghi nhận hạn/mặn<extra></extra>'});
  const sm=R.filter(r=>r.sm);if(sm.length)el('warn').textContent='Diện tích dưới 5.000 ha (số liệu nhiễu): '+sm.map(r=>r.y).join(', ')+'.';
  Plotly.react('series',tr,{font:FONT,margin:{l:48,r:8,t:6,b:36},showlegend:tr.length>1,legend:{orientation:'h',y:-.18},bargap:.2,
     xaxis:{dtick:x.length>16?5:2,gridcolor:'#F0F0F0'},yaxis:{zeroline:true,zerolinecolor:'#1B2A17',gridcolor:'#EEEEEE',ticksuffix:m==='a'?'%':''}},CFG);
  const a=R.filter(r=>r.a!=null&&!r.pre),worst=a.reduce((w,r)=>w==null||r.a<w.a?r:w,null),last=R[R.length-1];
  el('kpis').innerHTML='<div class="kpi"><b>'+fmt(val(last,m),MET[m].d)+(m==='a'?'%':'')+'</b><span>'+MET[m].n+' '+last.y+(last.pre?' (sơ bộ)':'')+'</span></div>'+
    (worst?'<div class="kpi"><b>'+fmt(worst.a,1)+'%</b><span>năm thấp nhất so với xu hướng: '+worst.y+'</span></div>':'')+
    '<div class="kpi"><b>'+a.filter(r=>r.a<=-10).length+'</b><span>năm thấp hơn xu hướng ≥10%</span></div>'}
function drawRank(){const w=['wh','ws','wc'].map(k=>+el(k).value),sum=w.reduce((a,c)=>a+c,0)||1;['wh','ws','wc'].forEach((k,i)=>el(k+'_o').textContent=Math.round(100*w[i]/sum)+'%');
  const R=RISK.map(r=>({...r,z:(w[0]*r.pillar_hazard+w[1]*r.pillar_sensitivity+w[2]*r.pillar_capacity)/sum})).sort((a,c)=>a.z-c.z);
  const sel=el('bnd').value==='old'?el('prov').value:null,lab=R.map(r=>r.province_old+' ('+r.new+')');
  Plotly.react('rank',[{type:'bar',orientation:'h',y:lab,x:R.map(r=>r.z),marker:{color:R.map(r=>r.province_old===sel?'#1B2A17':(r.p_top3>=.8?'#D2452B':'#C9C9C9'))},
      customdata:R.map(r=>[r.province_old,r.p_top3,r.rank_median,r.rank_p05,r.rank_p95]),xaxis:'x',
      hovertemplate:'<b>%{customdata[0]}</b><br>điểm với trọng số đã chọn: %{x:.2f}<br>Monte Carlo: vào top 3 trong %{customdata[1]:.0%} lần chạy, trung vị hạng %{customdata[2]}, khoảng 5–95%: %{customdata[3]}–%{customdata[4]}<extra></extra>',name:'điểm'},
     {type:'scatter',mode:'markers+text',y:lab,x:R.map(r=>r.p_top3),xaxis:'x2',marker:{size:9,color:R.map(r=>r.p_top3>=.8?'#D2452B':'#8A8A8A')},
      text:R.map(r=>Math.round(100*r.p_top3)+'%'),textposition:'middle right',textfont:{size:11},hoverinfo:'skip',name:'P(top 3)'}],
    {font:FONT,margin:{l:200,r:20,t:30,b:40},showlegend:false,xaxis:{domain:[0,.64],title:{text:'điểm rủi ro với trọng số đã chọn (0–1)'},gridcolor:'#EEEEEE',range:[0,1]},
     xaxis2:{domain:[.7,1],range:[0,1.18],tickformat:'.0%',title:{text:'P(top 3), Monte Carlo T18'},gridcolor:'#EEEEEE'},
     shapes:[{type:'line',xref:'x2',yref:'paper',x0:.8,x1:.8,y0:0,y1:1,line:{dash:'dot',color:'#D2452B',width:1}}],
     annotations:[{xref:'x2',yref:'paper',x:.8,y:1.04,text:'ngưỡng 80%',showarrow:false,font:{size:11,color:'#813C0F'}}]},CFG)}
function all(){fillYears();method();drawMap();drawSeries();drawRank()}
el('bnd').onchange=()=>{fillProv();all()};['season','metric'].forEach(k=>el(k).onchange=all);
el('y0').onchange=all;el('y1').onchange=()=>{drawMap();drawSeries()};el('prov').onchange=()=>{drawMap();drawSeries();drawRank()};
['wh','ws','wc'].forEach(k=>el(k).oninput=drawRank);
fillProv();all();
el('map').on('plotly_click',e=>{el('prov').value=e.points[0].data.name;drawMap();drawSeries();drawRank()});
el('rank').on('plotly_click',e=>{const p=e.points[0].customdata?e.points[0].customdata[0]:e.points[0].y.split(' (')[0];el('bnd').value='old';fillProv();el('prov').value=p;all();el('series').scrollIntoView({behavior:'smooth',block:'center'})});
</script></body></html>'''
j = lambda d: d.replace({np.nan: None}).to_json(orient='records', force_ascii=False)
html = (EXPLORER.replace('__FONT__', hs.FONT_LINK).replace('__OLD__', j(D_old)).replace('__NEW__', j(D_new))
        .replace('__GEO__', json.dumps(GEO, ensure_ascii=False, separators=(',', ':'))).replace('__RISK__', j(RISK))
        .replace('__SEASONS__', json.dumps(SEASONS, ensure_ascii=False)).replace('__BINS__', json.dumps(hs.ANOM_BINS)).replace('__COLS__', json.dumps(hs.ANOM_COLORS)))
(BASE / 'report' / 'P12_Explorer.html').write_text(html, encoding='utf-8')
print('explorer:', BASE / 'report' / 'P12_Explorer.html', f'{len(html) / 1024:.0f} KB')
""")
b.md(r"""
## C20 · ĐX anomaly across the delta, year by year: animation vs small multiples

**Task (T02):** show how yield anomalies move across the delta year by year. Two designs of the same data (13 old provinces, ĐX anomaly, house anomaly classes (brown = below trend, darkest = below −50%; same bins as C07), true value on hover): an animated choropleth and a static small-multiple grid. T24 tests which one users read better (task T6 in `T24_test_protocol.md`); keep the winner in the story. **Why / action title:** team (Thư).
""")
b.code(r"""
import plotly.express as px
geo = json.load(open(CLEAN / 'P12_Admin_Pre2025.geojson', encoding='utf-8'))
# display copy only: simplify outlines (~100 m tolerance) and round coordinates, so the animation stays small; analysis files are untouched
from shapely.geometry import shape, mapping
def _round(c):
    return [_round(x) for x in c] if isinstance(c[0], (list, tuple)) else [round(c[0], 4), round(c[1], 4)]
geo = {'type': 'FeatureCollection', 'features': [
    {'type': 'Feature', 'properties': {'province_old': f['properties']['province_old']},
     'geometry': (lambda g: {'type': g['type'], 'coordinates': _round(g['coordinates'])})(mapping(shape(f['geometry']).simplify(0.001, preserve_topology=True)))}
    for f in geo['features']]}
dx = m[(m.season_short == 'ĐX') & ~m.is_preliminary & m.year.between(2004, 2024)][['province_old', 'year', 'yield_anom_pct', 'flag_small_area']].copy()
dx['flag_small_area'] = dx.flag_small_area.astype(bool)
full = pd.MultiIndex.from_product([sorted(dx.province_old.unique()), range(2004, 2025)], names=['province_old', 'year'])
dx = dx.set_index(['province_old', 'year']).reindex(full).reset_index()
dx['capped'] = dx.yield_anom_pct.where(~dx.flag_small_area.fillna(False).astype(bool)).clip(-100, 40); dx['giá trị'] = dx.yield_anom_pct.round(1)
fa = px.choropleth(dx, geojson=geo, locations='province_old', featureidkey='properties.province_old', color='capped', animation_frame='year',
                   range_color=(-100, 40), color_continuous_scale=hs.anomaly_plotly()['colorscale'],
                   hover_name='province_old', hover_data={'giá trị': True, 'capped': False, 'year': False},
                   labels={'capped': '% so với xu hướng'}, title='C20 · Năng suất lúa Đông Xuân so với xu hướng, 2004–2024 (13 tỉnh cũ)')
fa.update_geos(fitbounds='locations', visible=False); fa.update_layout(margin=dict(t=60, b=10, l=10, r=10))
for fr in fa.frames:          # frames only need the new colours; the outlines stay in the first trace
    for tr in fr.data: tr.geojson = None
hs.write_plotly_html(fa, FIG / 'C20_anomaly_animation.html')

YRS = list(range(2014, 2025))
fig, axs = plt.subplots(3, 4, figsize=(12.5, 8.6), layout='constrained')
for ax, y in zip(axs.flat, YRS):
    yr = dx[dx.year == y].set_index('province_old')
    vals = yr.yield_anom_pct.where(~yr.flag_small_area.fillna(False).astype(bool))   # small-area seasons drawn as no data (L06)
    for f in geo['features']:
        p = f['properties']['province_old']; g_ = f['geometry']; v = vals.get(p, np.nan)
        for poly in (g_['coordinates'] if g_['type'] == 'MultiPolygon' else [g_['coordinates']]):
            ax.add_patch(Polygon(np.array(poly[0]), closed=True, lw=.4, edgecolor='white',
                                 facecolor=hs.anomaly_color(v),
                                 hatch='////' if np.isfinite(v) and v < 0 else None))
    ax.autoscale_view(); ax.set_aspect('equal'); ax.axis('off')
    worst = vals.idxmin(); ax.set_title(f'{y} · lowest: {worst} {vals.min():+.0f}%', fontsize=9.5, loc='left')
axs.flat[-1].axis('off')
hs.anomaly_legend(axs.flat[-1], loc='center', ncol=2, fontsize=8, title='ĐX yield vs trend, %\n(hatched = below trend)', title_fontsize=9)
fig.suptitle('C20 · Đông xuân yield vs trend by old province, 2014–2024 (small multiples; action title: team)', x=.01, ha='left', fontsize=13, fontweight='bold')
fig.text(.01, -.01, 'Grey = no GSO value or planted area < 5,000 ha (L06: Cà Mau ĐX 2014–2018, Bến Tre ĐX 2022–2024). "lowest" ignores grey provinces. Source: GSO via 01_data; anomaly vs province trend (T16). Interactive animation: C20_anomaly_animation.html.',
         fontsize=8, va='top')
hs.export_figure(fig, FIG / 'C20_small_multiples'); plt.show()
""")
b.code(r"""
for f in ['C20_small_multiples']:
    assert (FIG / f'{f}.png').exists() and (FIG / f'{f}.pdf').exists(), f
assert (FIG / 'C20_anomaly_animation.html').exists() and (BASE / 'report' / 'P12_Explorer.html').exists()
print('06_story outputs written')
""")
b.write(Path(sys.argv[1]) / 'notebooks' / '06_story.ipynb')
