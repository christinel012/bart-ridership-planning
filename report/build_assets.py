"""Build report tables/figure from saved analysis outputs (no hand-entered scores)."""
from pathlib import Path
import os
os.environ.setdefault("MPLCONFIGDIR", str(Path(__file__).resolve().parents[1]/".mplconfig"))
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'report/generated'
OUT.mkdir(exist_ok=True)
labels = {'weekday_hour_mean':r'Weekday $\times$ hour mean', 'last_week':'Last week', 'linear_regression':'Linear regression', 'cart':'CART', 'random_forest':'Random Forest', 'gradient_boosting':'Gradient boosting'}
m = pd.read_csv(ROOT/'modeling_outputs/metrics.csv')
m = m[m.fold.eq('pooled')].set_index(['model','stage'])
rows=[]
for model,label in labels.items():
    v,t=m.loc[(model,'validation')],m.loc[(model,'test')]
    rows.append(f'{label} & {v.mae:.2f} & {v.rmse:.2f} & {t.mae:.2f} & {t.rmse:.2f} '+r'\\')
(OUT/'model_rows.tex').write_text(r'\newcommand{\modelrows}{'+'\n'.join(rows)+'}\n')
a=pd.read_csv(ROOT/'decision/results.csv');a=a[a.group.eq('All')].set_index('policy')
b=pd.read_csv(ROOT/'decision/sensitivity.csv');b=b[b.scenario.eq('Agent shifts = 4')].set_index('policy')
policies=['Even split','Fixed by block','Weekday / weekend','Weekday × hour mean','Random Forest','Last week','Linear regression','CART','Gradient boosting','Perfect foresight']
rows=[]
for p in policies:
    label=p.replace('×',r'$\times$')
    rows.append(f'{label} & {a.loc[p,"loss"]:.2f} & {b.loc[p,"loss"]:.2f} '+r'\\')
(OUT/'decision_rows.tex').write_text(r'\newcommand{\decisionrows}{'+'\n'.join(rows)+'}\n')
e=pd.read_csv(ROOT/'notes/eda_hourly.csv')
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
fig,ax=plt.subplots(figsize=(6.4,2.15),layout='constrained')
for w,label,color in [(0,'Weekday','#1765a5'),(1,'Weekend','#d07718')]:
    z=e[e.is_weekend.eq(w) & e.hour.between(8,19)]
    ax.plot(z.hour,z['mean'],marker='o',markersize=3,label=label,color=color)
ax.set(xlabel='Hour of day (source calendar labels)',ylabel='Mean passenger count',xticks=range(8,20),ylim=(0,750))
ax.legend(frameon=False);ax.grid(axis='y',alpha=.2)
fig.savefig(OUT/'hourly_pattern.pdf');plt.close(fig)
print('Built report tables and development-period figure.')
