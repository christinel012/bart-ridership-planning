"""Run from decision/. Use the team's exported predictions without refitting."""
import pandas as pd, numpy as np,json, pathlib
P=pathlib.Path
M=dict(weekday_hour_mean='Weekday × hour mean',random_forest='Random Forest',last_week='Last week',linear_regression='Linear regression',cart='CART',gradient_boosting='Gradient boosting')
p=pd.read_csv('../modeling_outputs/test_predictions_for_planning.csv')
assert 'actual_exits' not in p and set(p.model)==set(M)
K=['fold','timestamp','model']
assert not p.duplicated(K).any()
days=[]
for (fold,date),g in p[p.planning_day_ready].groupby(['fold','date']):
 x=g.pivot(index='timestamp',columns='model',values='predicted_exits')[list(M)]
 assert list(pd.to_datetime(x.index).hour)==list(range(8,20)) and np.isfinite(x).all().all() and (x>=0).all().all()
 days.append(dict(d=date,b=int(fold=='test_2'),w=int(pd.Timestamp(date).weekday()>=5),v=[None]+x.T.values.tolist()))
h=pd.read_csv('../data/hourly.csv',parse_dates=['timestamp'])
train=[]
for f in pd.read_csv('../data/folds.csv').query("evaluation_role=='test'").itertuples():
 t=h[(h.timestamp>=f.train_start)&(h.timestamp+pd.Timedelta(hours=25)<=f.fit_time)&h.hour.between(8,19)&(h.exits>0)]
 x=t.pivot(index='date',columns='hour',values='exits').dropna()
 train.append([x[(pd.to_datetime(x.index).weekday>=5)==w].values.tolist() for w in [False,True]])
# Only the replay layer uses outcomes. Save forecasts separately for the CLI plan stage.
data=dict(models=list(M.values()),test=days,train=train)
P('plans.json').write_text(json.dumps(data))
z=pd.read_csv('../modeling_outputs/test_predictions.csv')
j=p.merge(z[K+['actual_exits','eligible_staffing_day','predicted_exits']],on=K,validate='1:1')
assert len(j)==len(z)==len(p) and np.allclose(j.predicted_exits_x,j.predicted_exits_y,equal_nan=True)
assert j.groupby(['fold','timestamp']).actual_exits.nunique(dropna=False).max()==1
a=j[j.model=='cart'].set_index(['fold','timestamp'])
for d in days:
 rows=a.loc[[(f"test_{d['b']+1}",d['d']+f' {i:02}:00:00') for i in range(8,20)]]
 d['v'][0]=[None if pd.isna(v) else v for v in rows.actual_exits]
 assert rows.eligible_staffing_day.all()==(None not in d['v'][0])
assert len(days)==360 and sum(None not in d['v'][0] for d in days)==359
s=json.dumps(data,allow_nan=False)
P('data.json').write_text(s)
