import { test } from 'node:test';
import assert from 'node:assert/strict';
import { cents, compare, describe } from '../assets/package-cost.js';

test('Only USD cents and ungrouped positive amounts are accepted, including a Spanish decimal comma', () => {
  for (const value of ['', ' ', '.', '+25', '99999999', '-1', '1e2', '0.011', '5,000', '$5', '1,234.56', null]) {
    assert.equal(cents(value), null);
  }
  assert.equal(cents(' 129.4 '), 12940);
  assert.equal(cents('129,41'), 12941);
  assert.equal(cents('0'), 0);
});

test('An empty or malformed comparison must never be treated as free', () => {
  for (const entry of ['', 'oops', '-1', '1,000']) {
    assert.deepEqual(compare('0', entry, '2000'), { kaico:1080000 });
    assert.deepEqual(compare('1500', '500', entry), { kaico:1230000 });
  }
  assert.throws(() => compare('333','100','0'), RangeError);
});

test('12 recurring months and just one website build, with no artificial setup charge', () => {
  assert.deepEqual(compare('1500','750','2000'),{kaico:1230000,quote:1100000,difference:-130000});
  assert.deepEqual(compare('3500','1200','0'),{kaico:1430000,quote:1440000,difference:10000});
  assert.deepEqual(compare('0','899.99','0,12'),{kaico:1080000,quote:1080000,difference:0});
  assert.equal(compare('0','0','0').quote, 0);
});

test('Results can favor either vendor or neither in both languages', () => {
  for (const es of [true,false]) {
    assert.match(describe(100, es, String), /^Front Door/);
    assert.match(describe(-100, es, String), es ? /^La otra/ : /^The other/);
    assert.match(describe(0, es, String), es ? /iguales/ : /equal/);
  }
});
