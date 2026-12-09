const base={k:0,r:2,c:6,b:3,f:1,q:1}
const sum=x=>x.reduce((a,b)=>a+b,0),avg=x=>sum(x)/x.length
function plans(b){
 const a=[]
 for(let i=0;i<=b;i++)for(let j=0;j<=b-i;j++)a.push([i,j,b-i-j])
 return a.sort((u,v)=>sum(u.map(n=>n*n))-sum(v.map(n=>n*n))||v[0]-u[0]||v[1]-u[1])
}
function loss(y,a,s,m=1){
 let l=0
 for(let h=0;h<12;h++)l+=Math.max(0,y[h]*s.r*m/100-s.k-s.c*a[h>>2])
 return l
}
function best(A,score){
 let p=A[0],l=score(p)
 for(const a of A.slice(1)){const v=score(a);if(v<l-1e-8){p=a;l=v}}
 return p
}
function rules(D,s){
 const A=plans(s.b)
 const fixed=D.train.map(groups=>[groups.flat(),...groups].map(g=>best(A,a=>sum(g.map(y=>loss(y,a,s))))))
 return {A,fixed}
}
function plan(d,s,R){
 return [R.A[0],R.fixed[d.b][0],R.fixed[d.b][1+d.w],...d.v.slice(1).map(y=>best(R.A,a=>loss(y,a,s,s.f)))]
}
function evaluate(D,s){
 const R=rules(D,s)
 return D.test.filter(d=>!d.v[0].includes(null)).map(d=>{
   const a=plan(d,s,R),y=d.v[0],score=p=>loss(y,p,s,s.q)
   a.push(best(R.A,score))
   return {d:d.d,b:d.b,w:d.w,a,l:a.map(score),demand:sum(y)*s.r*s.q/100}
 })
}
const names=D=>['Even split','Fixed by block','Weekday / weekend',...D.models,'Perfect foresight']
function summary(D,E){
 return names(D).map((policy,i)=>{
 const L=E.map(e=>e.l[i]),gap=E.map(e=>e.l[2]-e.l[i]),err=i>=3&&i<3+D.models.length?E.flatMap(e=>byDate.get(e.d).v[i-2].map((v,h)=>v-byDate.get(e.d).v[0][h])):[]
 return {policy,days:E.length,MAE:err.length?avg(err.map(Math.abs)):null,RMSE:err.length?Math.sqrt(avg(err.map(x=>x*x))):null,loss:avg(L),coverage:100*(1-sum(L)/sum(E.map(e=>e.demand))),gain_vs_even:avg(E.map(e=>e.l[0]-e.l[i])),gain_vs_calendar:avg(gap),regret:avg(E.map(e=>e.l[i]-e.l.at(-1))),changed:E.filter(e=>String(e.a[i])!==String(e.a[2])).length,wins:gap.filter(x=>x>1e-8).length,losses:gap.filter(x=>x< -1e-8).length,p90:[...L].sort((a,b)=>a-b)[Math.ceil(.9*L.length)-1]}
 })
}
const scenarios=s=>[['Current',s],...['r','c','b','f','q','k'].flatMap((k,i)=>[[1,3],[4,8],[2,4],[.8,1.2],[.5,1.5],[2,4]][i].map(v=>[['Request rate (%)','Capacity / hour','Agent shifts','Forecast multiplier','Outcome rate multiplier','Existing capacity'][i]+' = '+v,{...s,[k]:v}]))]
if(typeof module!=='undefined'&&require.main===module){
 const fs=require('fs'),F=require('./plans.json'),R=rules(F,base)
 fs.writeFileSync('locked_plans.json',JSON.stringify({scenario:base,policies:names(F).slice(0,-1),days:F.test.map(d=>({date:d.d,plans:plan(d,base,R)}))}))
 const D=require('./data.json')
 global.byDate=new Map(D.test.map(d=>[d.d,d]))
 const csv=(file,rows)=>fs.writeFileSync(file,[Object.keys(rows[0]).join(','),...rows.map(r=>Object.values(r).map(v=>'"'+String(v??'').replaceAll('"','""')+'"').join(','))].join('\n'))
 const E=evaluate(D,base)
 csv('results.csv',[['All',E],...[0,1].flatMap(i=>[['Block '+(i+1),E.filter(e=>e.b===i)],[i?'Weekend':'Weekday',E.filter(e=>e.w===i)]])].filter(([,g])=>g.length).flatMap(([group,g])=>summary(D,g).map(r=>({group,...r}))))
 csv('sensitivity.csv',scenarios(base).flatMap(([scenario,s])=>summary(D,evaluate(D,s)).map(r=>({scenario,...r}))))
 csv('daily.csv',E.flatMap(e=>names(D).map((policy,i)=>({date:e.d,policy,plan:e.a[i].join('/'),shortfall:e.l[i],demand:e.demand}))))
 console.table(summary(D,E))
}
