import test from 'node:test';
import assert from 'node:assert/strict';
import { counts, worksheetCsv, setupWorksheet } from '../assets/call-test.js';

test('untested calls do not count as passes or failures', () => {
  assert.deepEqual(counts(['', 'pass', 'retry', 'pass', '']), { passed: 2, retry: 1, pending: 2 });
  assert.deepEqual(counts(Array(5).fill('pass')), { passed: 5, retry: 0, pending: 0 });
});

test('download preserves quoted text, commas, accents and blank notes columns', () => {
  assert.equal(worksheetCsv([['Hora, día', 'Say "yes"', '', '']]), '\uFEFF"Hora, día","Say ""yes""","",""\r\n');
});

for (const lang of ['en', 'es']) {
  test(lang + ' reports changes and clears the worksheet', () => {
    const fields = Array.from({length: 5}, () => ({
      value: '', addEventListener(_, fn) { this.update = fn; },
      set selectedIndex(n) { assert.equal(n, 0); this.value = ''; }
    }));
    const output = {}, actions = {hidden: true};
    const button = { addEventListener(_, fn) { this.click = fn; } };
    const controls = {output, '[data-actions]': actions, '[data-clear]': button, '[data-export]': {...button}};
    setupWorksheet({lang, querySelectorAll: () => fields, querySelector: s => controls[s]});
    assert.equal(actions.hidden, false);
    const initial = output.textContent;
    fields[1].value = 'retry';
    fields[0].value = 'pass';
    fields[0].update();
    assert.match(output.textContent, lang === 'es' ? /1 de 5.+repetir · 1.+Pendientes · 3/ : /1 of 5.+1 to repeat.+3 untested/);
    button.click();
    assert.equal(output.textContent, initial);
  });
}
