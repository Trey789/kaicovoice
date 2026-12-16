import test from 'node:test';
import assert from 'node:assert/strict';
import { estimate } from '../assets/answering-cost.js';
const sample = {unit:'minutes', calls:30, peak:60, months:2, duration:3, base:189, allowance:100, extra:2.09, setup:0};
test('minute example uses monthly allowances and repeats the tier', () => {
  const bill = estimate(sample);
  assert.deepEqual(bill.regular,{used:90,over:0,charge:0,total:18900});
  assert.deepEqual(bill.busy,{used:180,over:80,charge:16720,total:35620});
  assert.equal(bill.year,260240);
});
test('per-call example ignores duration', () => {
  const bill = estimate({...sample, unit:'calls',base:300, allowance:30,extra:11.50});
  assert.equal(bill.regular.total,30000);
  assert.equal(bill.busy.total,64500);
  assert.equal(bill.year,429000);
});
test('base fee with one setup fee, never assumes usage terms', () => {
  const bill = estimate({...sample,unit:'base',base:299,setup:299});
  assert.equal(bill.year,388700);
  assert.equal(bill.busy.charge,0);
});
test('fractional units, no calls and overage rounded once per month', () => {
  const bill = estimate({...sample,calls:0,peak:3,duration:1.25,allowance:1,extra:1.50,setup:0.25,months:12});
  assert.equal(bill.regular.total,18900);
  assert.equal(bill.busy.over,2.75);
  assert.equal(bill.busy.charge,413);
  assert.equal(bill.year,19313*12+25);
});
test('zero peak months and no excess at exact boundary', () => {
  const bill=estimate({...sample,months:0,calls:25,duration:4,setup:80});
  assert.equal(bill.regular.charge,0);
  assert.equal(bill.year,234800);
});
test('unknown billing model is rejected', () => {
  assert.throws(()=>estimate({...sample,unit:'unknown'}),RangeError);
});
