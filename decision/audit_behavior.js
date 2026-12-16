// Presentation follow-up: executable evidence for feasible choices and determinism.
// Run after prepare_decision.py, from decision/.
const fs = require('node:fs');
const assert = require('node:assert/strict');
const D = JSON.parse(fs.readFileSync('data.json', 'utf8'));
const source = fs.readFileSync('engine.js', 'utf8').split("if(typeof module")[0];
const {base, plans, rules, plan, loss} = new Function(source + ';return {base,plans,rules,plan,loss}')();
const before = JSON.stringify(D);
const rows = [];
for (const b of [3, 4]) {
  const s = {...base, b}, R = rules(D, s);
  assert.equal(R.A.length, (b + 1) * (b + 2) / 2);
  for (const d of D.test) {
    const a = plan(d, s, R);
    assert.deepEqual(a, plan(d, s, rules(D, s)), 'Identical inputs must repeat');
    assert.deepEqual(a, plan({...d, v:[Array(12).fill(1e6), ...d.v.slice(1)]}, s, R), 'Outcomes must not enter planning');
    assert.deepEqual(a, plan(d, {...s, q:1.5}, rules(D, {...s, q:1.5})), 'Outcome multiplier is scoring only');
    assert(a.every(p => p.every(n => Number.isInteger(n) && n >= 0) && p.reduce((x,y)=>x+y,0)===b));
  }
  const d = D.test.find(d => d.d === '2024-10-05');
  const a = plan(d, s, R);
  const N = ['Even split','Fixed by block','Weekday / weekend', ...D.models];
  for (let i=0;i<N.length;i++) rows.push({date:d.d, staff_hours:4*b, feasible_allocations:R.A.length, policy:N[i], allocation:a[i].join('/'), modeled_shortfall:loss(d.v[0],a[i],s)});
}
assert.equal(JSON.stringify(D), before, 'Scenario changes must not mutate forecasts');
// An explicit counterexample: different forecasts need not change the discrete plan.
const d = D.test.find(d => d.d === '2024-10-05');
assert.notDeepEqual(d.v[1], d.v[2]);
assert.deepEqual(plan(d,base,rules(D,base))[3],plan(d,base,rules(D,base))[4]);
// Illustrative test-day comparison selected after evaluation.
const example = D.test.find(day => day.d === '2024-11-23');
const scenario = {...base,b:4};
const [, ,calendar,mean,forest] = plan(example,scenario,rules(D,scenario));
assert.deepEqual(calendar,mean);
assert.notDeepEqual(calendar,forest);
const comparison = {date:example.d,staff_hours:16,calendar,mean,forest,
  shortfall_by_plan:[calendar,forest].map(allocation => ({
    allocation, mean_projection:loss(example.v[1],allocation,scenario),
    forest_projection:loss(example.v[2],allocation,scenario),
    replay:loss(example.v[0],allocation,scenario)
  }))};
fs.writeFileSync('behavior_audit.json', JSON.stringify({
  comparison,
  checks: ['Repeated inputs give identical allocations','Recorded outcomes do not enter planning','Outcome multiplier changes scoring only','Allocations satisfy integer budget constraints','Scenario calculations leave stored forecasts unchanged','Different forecasts can select the same allocation'],
  planning_days_checked:D.test.length, budgets_checked:[12,16],
  allocations_12_hours:plans(3), allocations_16_hours:plans(4), demo:rows
}, null, 2)+'\n');
console.log('Behavior audit passed: 360 dates, two budgets; saved behavior_audit.json.');
