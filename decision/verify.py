"""Independent exhaustive check and paired calendar-week cluster bootstrap."""
import itertools,json,numpy as np,pandas as pd
D=json.load(open('data.json'))
D['test']=[d for d in D['test'] if None not in d['v'][0]]
Y=np.array([d['v'] for d in D['test']])
dates=pd.DatetimeIndex(d['d'] for d in D['test'])
weeks=dates.to_period('W')
rng=np.random.default_rng(242)
daily=pd.read_csv('daily.csv')
outs=[]
for b in (3,4):
 A=np.array([a for a in itertools.product(range(b+1),repeat=3) if sum(a)==b])
 A=np.array(sorted(A.tolist(),key=lambda a:(sum(x*x for x in a),-a[0],-a[1])))
 def loss(y):return np.maximum(y[...,None,:]*.02-np.repeat(A,4,axis=1)*6,0).sum(-1)
 L=loss(Y); opt=np.round(L,8).argmin(-1)
 fixed=[]
 for g in D['train']:
    fixed.append([loss(np.array(v)).sum(0).round(8).argmin() for v in [g[0]+g[1],*g]])
 cal=np.array([fixed[d['b']][1+d['w']] for d in D['test']])
 ix=np.column_stack([np.zeros(len(Y),int),[fixed[d['b']][0] for d in D['test']],cal,opt[:,1:],opt[:,0]])
 scores=np.take_along_axis(L[:,0],ix,axis=1)
 if b==3:
    assert np.allclose(scores.ravel(),daily.shortfall)
    assert ['/'.join(map(str,a)) for a in A[ix.ravel()]]==daily.plan.tolist()
 assert np.all(scores>=scores[:,[-1]]-1e-7)
 print(b,A[fixed],dates[4],A[ix[4]],scores[4])
 for j,name in enumerate(D['models'],3):
    gap=scores[:,2]-scores[:,j]
    g=pd.Series(gap).groupby(weeks).agg(['sum','size']).values
    z=g[rng.integers(len(g),size=(10000,len(g)))].sum(1)
    lo,hi=np.quantile(z[:,0]/z[:,1],[.025,.975])
    outs.append([b,name,gap.mean(),lo,hi])
pd.DataFrame(outs,columns=['shifts','model','calendar_minus_model','low','high']).to_csv('weekly_intervals.csv',index=False)
