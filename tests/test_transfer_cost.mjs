import test from 'node:test';
import assert from 'node:assert/strict';
import { compareTransfers as calc } from '../assets/transfer-cost.js';
const sample = {attempts:10, missed:4, baseA:180, rateA:3, baseB:190, rateB:2.5};
test('six connected calls and four misses',()=>assert.deepEqual(calc(sample),{a:21000,b:20500,connected:6,difference:500}));
test('a tie at two misses',()=>assert.equal(calc({...sample,missed:2}).difference,0));
test('the other quote wins when everyone picks up',()=>assert.equal(calc({...sample,missed:0}).b,21500));
test('each unanswered attempt counts only for A',()=>assert.equal(calc({...sample,missed:10}).b,19000));
test('no attempts leaves the original monthly totals',()=>assert.deepEqual(calc({...sample,attempts:0,missed:0}),{a:18000,b:19000,connected:0,difference:1000}));
test('zero rates and zero totals',()=>assert.equal(calc({...sample,baseA:0,baseB:0,rateA:0,rateB:0}).difference,0));
test('amounts convert to cents before multiplication',()=>assert.equal(calc({...sample,baseA:1.01,rateA:1.15}).a,1251));
test('rejected values never yield plausible bills',()=>{
  for (const bad of [{missed:11},{attempts:-1},{missed:0.5},{attempts:100001},{rateA:-1},{baseB:NaN},{rateB:0.125},{baseA:Infinity}])
    assert.throws(()=>calc({...sample,...bad}),RangeError);
});
