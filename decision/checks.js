const assert=require('node:assert/strict')
const D=require('./data.json')
const source=require('fs').readFileSync('engine.js','utf8').split("if(typeof module")[0]
const {base,plans,loss,rules,plan,evaluate}=new Function(source+';return {base,plans,loss,rules,plan,evaluate}')()
for(let b=1;b<=8;b++){
 const A=plans(b)
 assert.equal(new Set(A.map(String)).size,(b+1)*(b+2)/2)
 assert(A.every(a=>a.reduce((x,y)=>x+y)===b))
}
assert.equal(loss([400,...Array(11).fill(0)],[1,1,1],base),2)
const R=rules(D,base)
for(const d of D.test){
 const altered={...d,v:[Array(12).fill(99999),...d.v.slice(1)]}
 assert.deepEqual(plan(d,base,R),plan(altered,base,R))
}
for(const b of [2,3,4]){
 const E=evaluate(D,{...base,b})
 assert(E.every(e=>e.l.every(v=>v>=e.l.at(-1)-1e-8)))
}
assert.equal(D.test.length,360)
console.log('Allocation, hourly loss, outcome isolation and oracle checks passed.')
