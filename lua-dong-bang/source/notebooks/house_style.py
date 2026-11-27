"""P12 house style v4 "Ruộng bậc thang" / terraced paddy (25/11/2026). Use semantic keys, never colours inferred from rank.
Requirements: numpy, matplotlib. CVD is a simulation, not a user test.

Design idea: the colours of a rice landscape at harvest. Charts sit on plain white (no tinted background), ink is a
forest black, key findings get a sunlit-yellow label box (like a map tag). Deep paddy green, ripe gold, river blue
and headscarf magenta name the four crops (fixed order ĐX, HT, TĐ, Mùa) and are the categorical palette for any other
series (fixed order River, Gold, Lotus, Paddy). Validated (dataviz validator, surfaces #FFFFFF and #FBF7EA): OKLCH L 0.43–0.77,
chroma ≥ 0.10, ≥ 3:1 on paper, all-pairs ΔE normal ≥ 22.4, deutan/protan ≥ 12.2 (Machado 2009, OKLab ×100).
Vermilion is the single accent (finding / shortlist); dark brick marks documented drought–salinity events.
Magnitude uses ONE hue per meaning: paddy green (neutral quantities), vermilion (risk / probability),
river blue (water: low-lying land, elevation). Yield anomalies use a binned two-arm scale: parched umber → straw
= below trend (loss, hatched), neutral grey = within ±2 %, paddy-water jade = above trend. Lightness is monotone on
each arm (greyscale-safe); equal-magnitude pairs stay ≥ 8 ΔE apart for deutans from the ±5 % classes outward.
Evidence: report/figures/C00_house_style_cvd.png (written by 02_core_charts).
"""
from pathlib import Path
import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, ListedColormap, BoundaryNorm, TwoSlopeNorm, to_rgb
from matplotlib.ticker import FuncFormatter
from matplotlib import font_manager
import logging
logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)

# One typeface for every chart (team decision 23/11/2026): Be Vietnam Pro (SIL OFL 1.1, files in notebooks/fonts).
# Symbols missing from it (▲ ▼ ◦ →) fall back to DejaVu Sans, which ships with matplotlib.
FONT_DIR = Path(__file__).resolve().parent / 'fonts'
FONT_FAMILY = 'Be Vietnam Pro'
def _register_fonts():
    found = sorted(FONT_DIR.glob('BeVietnamPro-*.ttf')) if FONT_DIR.exists() else []
    for f in found:
        font_manager.fontManager.addfont(str(f))
    return bool(found)
FONT_OK = _register_fonts()
PLOTLY_FONT = "'Be Vietnam Pro', Arial, sans-serif"
FONT_LINK = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
             '<link href="https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700&display=swap" rel="stylesheet">')

SEASON_ORDER = ('ĐX', 'HT', 'TĐ', 'Mùa')
SEASON_LABELS = {'ĐX':'Winter-spring', 'HT':'Summer-autumn', 'TĐ':'Autumn-winter', 'Mùa':'Main season'}
PALETTE = {'Paddy': '#2B6810', 'Gold': '#B68300', 'River': '#2B6EC8', 'Lotus': '#B72B79',
           'Ember': '#D2452B', 'Brick': '#8E2A1E', 'Straw': '#E9CF7A', 'Sun': '#F6D24A', 'Jade': '#1F6954', 'Silt': '#813C0F'}
# Legacy keys (v1 pastel names) kept as aliases so older cells still run; they now point to the v4 roles.
PALETTE.update({'Sky': PALETTE['River'], 'Tangerine': PALETTE['Ember'], 'Butter': PALETTE['Straw'],
                'Lavender': PALETTE['Lotus'], 'Matcha': PALETTE['Paddy'], 'Pink': PALETTE['Brick']})
CATEGORICAL = [PALETTE[k] for k in ('River', 'Gold', 'Lotus', 'Paddy')]   # fixed order for non-season series
SEASON_COLORS = {'ĐX': PALETTE['Paddy'], 'HT': PALETTE['Gold'],
                 'TĐ': PALETTE['River'], 'Mùa': PALETTE['Lotus']}
SEASON_MARKERS = {'ĐX': 'o', 'HT': 's', 'TĐ': '^', 'Mùa': 'D'}
SEASON_LINESTYLES = {'ĐX': '-', 'HT': '--', 'TĐ': '-.', 'Mùa': ':'}
SEASON_HATCHES = {'ĐX': '', 'HT': '///', 'TĐ': 'xx', 'Mùa': '..'}
# GSO publishes Hè thu and Thu đông as one crop ('HT+TĐ', master_long season_code HE_THU_THU_DONG).
# It reuses the HT colour, marker and hatch because HT dominates that area (added 19/11 for T12/T16-T18).
GSO_SEASON_ORDER = ('ĐX', 'HT+TĐ', 'Mùa')
SEASON_LABELS['HT+TĐ'] = 'Summer-autumn + autumn-winter'
SEASON_COLORS['HT+TĐ'] = SEASON_COLORS['HT']
SEASON_MARKERS['HT+TĐ'] = SEASON_MARKERS['HT']
SEASON_LINESTYLES['HT+TĐ'] = SEASON_LINESTYLES['HT']
SEASON_HATCHES['HT+TĐ'] = SEASON_HATCHES['HT']
SEASON_ALIASES = {'ĐX':'ĐX','DX':'ĐX','WS':'ĐX','Đông Xuân':'ĐX',
                  'DONG_XUAN':'ĐX','HE_THU_THU_DONG':'HT+TĐ','HT+TĐ':'HT+TĐ','MUA':'Mùa',
                  'HT':'HT','SA':'HT','Hè Thu':'HT','TĐ':'TĐ','TD':'TĐ',
                  'AW':'TĐ','Thu Đông':'TĐ','Mùa':'Mùa','Mua':'Mùa', 'Winter-spring':'ĐX', 'Summer-autumn':'HT', 'Autumn-winter':'TĐ', 'Main season':'Mùa'}
HOUSE = {'text':'#1B2A17', 'muted':'#55634F', 'context':'#A3A8A5', 'grid':'#E6E6E6',
         'missing':'#D9D9D9', 'highlight':PALETTE['Ember'], 'event':PALETTE['Brick'],
         'background':'#FFFFFF', 'paper':'#FFFFFF', 'label_bg':PALETTE['Sun']}
RAMP_PADDY = ['#F1F8EC', '#C5E1BB', '#98C788', '#68A950', '#428824', '#2B650E', '#194305']
RAMP_EMBER = ['#FCF0EC', '#FACBC1', '#F0A08F', '#E26D58', '#C4422C', '#972815', '#651A0D']
RAMP_RIVER = ['#EDF4FE', '#C2DAF9', '#90BAF1', '#5B97E3', '#2D74CA', '#0C54A0', '#0B376A']
SEQUENTIAL = LinearSegmentedColormap.from_list('P12_paddy_sequential', RAMP_PADDY)
SEQUENTIAL_RISK = LinearSegmentedColormap.from_list('P12_vermilion_risk', RAMP_EMBER)
SEQUENTIAL_WATER = LinearSegmentedColormap.from_list('P12_river_water', RAMP_RIVER)
def plotly_ramp(ramp):
    """Plotly colorscale from one of the RAMP_* lists."""
    n = len(ramp) - 1
    return [[i / n, c] for i, c in enumerate(ramp)]
# Anomaly scale v4 (25/11): two arms built in OKLCH, monotone lightness per arm; umber→straw = below trend,
# jade = above, neutral grey = ±2 %. Same class breaks as the BrBG version of 24/11 (only colours changed).
ANOM_BINS = [-100, -50, -20, -10, -5, -2, 2, 5, 10, 20, 1000]
ANOM_COLORS = ['#4A2010', '#813C0F', '#B66C18', '#D9A850', '#EBD9AE', '#EEEEEE',
               '#C1EDDC', '#80D1B5', '#31A080', '#1F6954']
ANOM_LABELS = ['< −50 (near-total loss)', '−50 to −20', '−20 to −10', '−10 to −5', '−5 to −2', '−2 to +2',
               '+2 to +5', '+5 to +10', '+10 to +20', '> +20']
ANOM_LABELS_VI = ['dưới −50 (gần mất trắng)', '−50 đến −20', '−20 đến −10', '−10 đến −5', '−5 đến −2', '−2 đến +2',
                  '+2 đến +5', '+5 đến +10', '+10 đến +20', 'trên +20']
ANOM_CMAP = ListedColormap(ANOM_COLORS, 'P12_anomaly_binned'); ANOM_CMAP.set_bad(HOUSE['missing'])
ANOM_NORM = BoundaryNorm(ANOM_BINS, len(ANOM_COLORS))
DIVERGING = LinearSegmentedColormap.from_list('P12_umber_jade_diverging', ['#813C0F', '#D9A850', '#EEEEEE', '#80D1B5', '#1F6954'])
for _c in (SEQUENTIAL, SEQUENTIAL_RISK, SEQUENTIAL_WATER, DIVERGING): _c.set_bad(HOUSE['missing'])

def anomaly_bin(value):
    """Index 0–9 of the anomaly class for a % value (NaN → -1)."""
    if value is None or not np.isfinite(value): return -1
    return int(np.clip(np.searchsorted(ANOM_BINS, value, side='right') - 1, 0, len(ANOM_COLORS) - 1))

def anomaly_color(value):
    i = anomaly_bin(value)
    return HOUSE['missing'] if i < 0 else ANOM_COLORS[i]

def anomaly_plotly(range_=(-100, 40), title='% vs trend'):
    """Stepped Plotly colour scale identical to ANOM_BINS / ANOM_COLORS (values outside range_ fall in the end classes).
    Use as go.Heatmap(..., **hs.anomaly_plotly()) or px(..., color_continuous_scale=d['colorscale'], range_color=(d['cmin'], d['cmax']))."""
    lo, hi = range_
    edges = [lo] + [b for b in ANOM_BINS[1:-1]] + [hi]
    f = [(e - lo) / (hi - lo) for e in edges]
    scale = []
    for i, c in enumerate(ANOM_COLORS):
        scale += [[f[i], c], [f[i + 1], c]]
    ticks = ANOM_BINS[1:-1]
    return dict(colorscale=scale, cmin=lo, cmax=hi,
                colorbar=dict(title=title, tickvals=ticks, ticktext=[f'{t:+d}' for t in ticks], len=.8))


def label_box(ax, x, y, text, **kw):
    """Sunlit-yellow tag for a key finding (house annotation style); ink text, never colour alone."""
    kw.setdefault('fontsize', 9); kw.setdefault('fontweight', 'semibold'); kw.setdefault('color', HOUSE['text'])
    return ax.annotate(text, (x, y), bbox=dict(boxstyle='round,pad=.3', fc=HOUSE['label_bg'], ec=HOUSE['text'], lw=.6), **kw)


def anomaly_legend(ax, loc='lower center', ncol=5, vi=False, **kw):
    """Class legend for binned anomaly maps (patches; below-trend classes hatched)."""
    from matplotlib.patches import Patch
    labs = ANOM_LABELS_VI if vi else ANOM_LABELS
    h = [Patch(facecolor=c, edgecolor='#9A9A9A', lw=.4, hatch='///' if i < 5 else None, label=l)
         for i, (c, l) in enumerate(zip(ANOM_COLORS, labs))]
    kw.setdefault('fontsize', 7.5); kw.setdefault('handlelength', 1.4); kw.setdefault('columnspacing', .9)
    return ax.legend(handles=h, loc=loc, ncol=ncol, frameon=False, **kw)
CVD_MATRICES = {
 'deutan':np.array([[.367322,.860646,-.227968],[.280085,.672501,.047413],[-.011820,.042940,.968881]]),
 'protan':np.array([[.152286,1.052583,-.204868],[.114503,.786281,.099216],[-.003882,-.048116,1.051998]]),
 'tritan':np.array([[1.255528,-.076749,-.178779],[-.078411,.930809,.147602],[.004733,.691367,.303900]])}

def use_house_style():
    """Apply defaults; use mpl.rc_context() if isolation is needed."""
    if not FONT_OK:
        print('house_style: Be Vietnam Pro not found in', FONT_DIR, '- falling back to DejaVu Sans')
    mpl.rcParams.update({'font.family':[FONT_FAMILY,'DejaVu Sans'] if FONT_OK else ['DejaVu Sans'],'font.size':10.5,
      'figure.figsize':(10,5.8),'figure.dpi':110,'savefig.dpi':200,'savefig.pad_inches':0.15,
      'savefig.bbox':'tight','axes.titlesize':12.5,'axes.titleweight':'semibold','axes.titlepad':10,
      'figure.titlesize':15,'figure.titleweight':'bold','axes.labelsize':10.5,'xtick.labelsize':9.5,'ytick.labelsize':9.5,
      'legend.fontsize':9,'legend.title_fontsize':9.5,
      'axes.titlelocation':'left','axes.spines.top':False,'axes.spines.right':False,
      'axes.labelcolor':HOUSE['text'],'text.color':HOUSE['text'],
      'xtick.color':HOUSE['text'],'ytick.color':HOUSE['text'],
      'legend.frameon':False,'lines.linewidth':2,
      'axes.prop_cycle':mpl.cycler(color=[SEASON_COLORS[s] for s in SEASON_ORDER]),
      'figure.facecolor':HOUSE['paper'],'axes.facecolor':HOUSE['paper'],'savefig.facecolor':HOUSE['paper'],
      'axes.edgecolor':HOUSE['muted'],'grid.color':HOUSE['grid'],
      'pdf.fonttype':42,'ps.fonttype':42})

def season_style(season):
    """Return fixed colour, marker and linestyle; unknown seasons raise KeyError."""
    key=SEASON_ALIASES[season]
    return dict(color=SEASON_COLORS[key],marker=SEASON_MARKERS[key],linestyle=SEASON_LINESTYLES[key])

def format_number(value, decimals=1, locale='en'):
    if not np.isfinite(value): return 'NA'
    s=f'{value:,.{decimals}f}'
    return s.replace(',','X').replace('.',',').replace('X','.') if locale=='vi' else s

def format_yield(value, locale='en'): return format_number(value,1,locale)
def format_percent(value, locale='en'): return format_number(value,1,locale)+'%'
def format_price(value_vnd_per_kg, locale='en'):
    """Input VND/kg -> output thousands VND/kg (axis must state the unit)."""
    return format_number(value_vnd_per_kg/1000,1,locale)
def number_formatter(kind='yield', locale='en'):
    f={'yield':format_yield,'percent':format_percent,'price':format_price}[kind]
    return FuncFormatter(lambda x,pos:f(x,locale))

def action_title(ax, finding, subtitle='', source='', note=''):
    """Set a finding-led title with explicit scope. Caller must validate the claim."""
    if not finding.strip(): raise ValueError('A data-supported finding is required')
    ax.set_title(finding+'\n'+subtitle if subtitle else finding,loc='left',pad=18)
    if source or note:
        ax.figure.text(.02,.025,'Source: '+source+('\n'+note if note else ''),fontsize=9,va='bottom')
    return ax

def anomaly_norm(limit):
    """Symmetric, zero-centred diverging normalization, input in declared units."""
    if not np.isfinite(limit) or limit<=0: raise ValueError('limit must be positive')
    return TwoSlopeNorm(vmin=-limit,vcenter=0,vmax=limit)

def finish_axes(ax, grid_axis='x'):
    ax.spines[['top','right','left']].set_visible(False)
    ax.tick_params(axis='y',length=0)
    if grid_axis: ax.grid(axis=grid_axis,color=HOUSE['grid'],linewidth=.7)
    ax.set_axisbelow(True)
    return ax

def srgb_to_linear(rgb):
    rgb=np.asarray(rgb,dtype=float)
    return np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)

def linear_to_srgb(rgb):
    rgb=np.clip(rgb,0,1)
    return np.where(rgb<=.0031308,12.92*rgb,1.055*rgb**(1/2.4)-.055)

def simulate_cvd(rgb,kind='deutan'):
    """Machado et al. 2009 matrices at severity 1.0, in linear-light RGB.
    Input floating sRGB [0,1] or uint8 RGB; output floating RGB [0,1].
    Tutorial 3 pp.27-28 supplies deutan/protan; author matrices supply tritan.
    """
    a=np.asarray(rgb)
    a=a.astype(float)/255 if a.dtype==np.uint8 else a.astype(float)
    if np.any((a<0)|(a>1)): raise ValueError('RGB must be in [0,1] or uint8')
    return linear_to_srgb(srgb_to_linear(a[...,:3])@CVD_MATRICES[kind].T)

def greyscale(rgb):
    """Linear-light relative luminance with sRGB encoding (not simple RGB mean)."""
    a=np.asarray(rgb);a=a.astype(float)/255 if a.dtype==np.uint8 else a.astype(float)
    y=srgb_to_linear(a[...,:3])@np.array([.2126,.7152,.0722])
    return linear_to_srgb(np.repeat(y[...,None],3,axis=-1))

def fig_to_rgb(fig):
    fig.canvas.draw()
    return np.asarray(fig.canvas.buffer_rgba())[...,:3].copy()

def spread_labels(values, gap):
    """Positions for end-of-line labels: as close as possible to their values, at least `gap` apart (order kept)."""
    v = np.asarray(values, float); order = np.argsort(v); pos = v[order].copy()
    for _ in range(200):
        moved = False
        for i in range(1, len(pos)):
            d = pos[i] - pos[i - 1]
            if d < gap - 1e-9:
                shift = (gap - d) / 2; pos[i - 1] -= shift; pos[i] += shift; moved = True
        if not moved: break
    out = np.empty_like(pos); out[order] = pos
    return out

def write_plotly_html(fig, path, **kw):
    """Plotly figure → HTML in the house typeface (Be Vietnam Pro from Google Fonts).
    plotly.js is loaded from the official CDN by default, which keeps each file small enough for Drive previews
    and uploads (an embedded copy adds ~4.6 MB per file); pass include_plotlyjs=True for a fully offline file."""
    fig.update_layout(font=dict(family=PLOTLY_FONT, color=HOUSE['text']), title_font=dict(family=PLOTLY_FONT, size=17),
                      paper_bgcolor=HOUSE['paper'], plot_bgcolor=HOUSE['paper'])
    html = fig.to_html(include_plotlyjs=kw.pop('include_plotlyjs', 'cdn'), full_html=True, **kw)
    html = html.replace('<head>', '<head><meta charset="utf-8">' + FONT_LINK, 1)
    Path(path).parent.mkdir(parents=True, exist_ok=True); Path(path).write_text(html, encoding='utf-8')

def export_figure(fig,stem):
    stem=Path(stem);stem.parent.mkdir(parents=True,exist_ok=True)
    for ext in ['png','pdf']: fig.savefig(stem.with_suffix('.'+ext),facecolor=HOUSE['paper'])

def plot_signed_bars(ax, labels, values, limit=None):
    """Anomaly bars: side of zero + signs + hatch, not colour alone.
    Missing stays masked and is explicitly labelled NA. Values are not fabricated.
    """
    v=np.asarray(values,dtype=float);finite=v[np.isfinite(v)]
    lim=limit or (max(abs(finite).max(),1e-9) if len(finite) else 1)
    norm=anomaly_norm(lim)
    for i,val in enumerate(v):
        if np.isfinite(val):
            ax.barh(i,val,color=DIVERGING(norm(val)),edgecolor=HOUSE['text'],
                    hatch='///' if val<0 else '',linewidth=.5)
            ax.annotate(f'{val:+.1f}',(val,i),xytext=(4 if val>=0 else -4,0),
                        textcoords='offset points',ha='left' if val>=0 else 'right',va='center')
        else: ax.text(0,i,'NA',va='center',color=HOUSE['context'])
    ax.axvline(0,color=HOUSE['text'],lw=1);ax.set_yticks(range(len(v)),labels)
    ax.set_xlim(-lim*1.2,lim*1.2);return ax


def palette_evidence(stem=None):
    """M3 evidence: every house colour set under normal vision, deutan, protan, tritan (Machado 2009, severity 1.0)
    and greyscale (relative luminance). Returns the figure; with `stem` also writes PNG + PDF."""
    from matplotlib.patches import Rectangle
    rows = [('Seasons ĐX · HT · TĐ · Mùa', [SEASON_COLORS[s] for s in SEASON_ORDER]),
            ('Categorical order (other series)', CATEGORICAL),
            ('Accent · event · label · context · ink', [HOUSE['highlight'], HOUSE['event'], HOUSE['label_bg'], HOUSE['context'], HOUSE['text']]),
            ('Yield anomaly, 10 classes (% vs trend)', ANOM_COLORS),
            ('Sequential: paddy (quantity)', RAMP_PADDY), ('Sequential: ember (risk)', RAMP_EMBER),
            ('Sequential: river (water, elevation)', RAMP_RIVER)]
    views = [('Normal vision', None), ('Deuteranopia', 'deutan'), ('Protanopia', 'protan'), ('Tritanopia', 'tritan'), ('Greyscale', 'grey')]
    fig, axs = plt.subplots(len(rows), len(views), figsize=(15, 1.05 * len(rows) + 1.2))
    for i, (name, cols) in enumerate(rows):
        rgb = np.array([to_rgb(c) for c in cols])
        for j, (vname, kind) in enumerate(views):
            a = axs[i, j]
            sim = rgb if kind is None else (greyscale(rgb) if kind == 'grey' else simulate_cvd(rgb, kind))
            for k, c in enumerate(sim):
                a.add_patch(Rectangle((k, 0), .94, 1, color=np.clip(c, 0, 1)))
            a.set_xlim(0, len(cols)); a.set_ylim(0, 1); a.set_xticks([]); a.set_yticks([])
            for sp in a.spines.values(): sp.set_visible(False)
            if i == 0: a.set_title(vname, fontsize=10.5, loc='center')
            if j == 0: a.set_ylabel(name, rotation=0, ha='right', va='center', fontsize=9.5, labelpad=8)
    fig.suptitle('House style v4 "Ruộng bậc thang": colour-vision and greyscale check', x=.01, ha='left', fontsize=14, fontweight='bold')
    fig.text(.01, .005, 'Simulation, not a user test. Seasons/categorical pass the all-pairs check on white (normal ΔE ≥ 22.4; deutan/protan ΔE ≥ 12.2, OKLab ×100). '
             'Anomaly and ramps: lightness is monotone on each arm, so order survives greyscale; below-trend classes are also hatched in charts.',
             fontsize=8.5, color=HOUSE['muted'])
    fig.subplots_adjust(left=.2, right=.99, top=.88, bottom=.06, hspace=.35, wspace=.06)
    if stem: export_figure(fig, stem)
    return fig
