// Money is calculated in cents. Billable minutes may have two decimals per call.
export function estimate({calls, peak, months, duration, allowance, base, extra, setup, unit}) {
  if (!['minutes', 'calls', 'base'].includes(unit)) throw new RangeError('Unknown billing unit');
  const cents = x => Math.round(x * 100);
  const month = count => {
    const hundredths = unit === 'base' ? 0 : count * (unit === 'minutes' ? Math.round(duration * 100) : 100);
    const over = Math.max(0, hundredths - allowance * 100);
    const charge = Math.round(over * cents(extra) / 100);
    return {used: hundredths / 100, over: over / 100, charge, total: cents(base) + charge};
  };
  const regular = month(calls);
  const busy = month(peak);
  return {regular, busy, year: cents(setup) + regular.total * (12 - months) + busy.total * months};
}

export function installCalculator(root) {
  const el = name => root.querySelector('[data-cost="' + name + '"]');
  const spanish = root.lang === 'es';
  const money = new Intl.NumberFormat(spanish ? 'es-US' : 'en-US', {
    style: 'currency', currency: 'USD', minimumFractionDigits: 2
  });
  const count = new Intl.NumberFormat(spanish ? 'es-US' : 'en-US', {maximumFractionDigits: 2});
  const fields = ['calls', 'peak', 'months', 'duration', 'base', 'allowance', 'extra', 'setup'];
  const byUnit = {
    minutes: spanish ? 'minutos' : 'minutes',
    calls: spanish ? 'llamadas' : 'calls'
  };

  function update() {
    const unit = el('unit').value;
    const values = {unit};
    const flat = unit === 'base';
    let valid = true;
    for (const key of fields) {
      const field = el(key);
      const skip = (key === 'duration' && unit !== 'minutes') ||
        (flat && !['base', 'setup'].includes(key));
      field.disabled = skip;
      field.closest('.gs-field').hidden = skip;
      const good = skip || (field.value !== '' && field.validity.valid && Number.isFinite(field.valueAsNumber));
      field.setAttribute('aria-invalid', String(!good));
      if (!good) valid = false;
      values[key] = skip ? 0 : field.valueAsNumber;
    }
    for (const label of root.querySelectorAll('[data-cost-unit]')) label.textContent = byUnit[unit] || '';
    el('baseNote').hidden = !flat;
    el('error').hidden = valid;
    el('results').hidden = !valid;
    if (!valid) return;
    const result = estimate(values);
    for (const key of ['regular', 'busy']) {
      const row = result[key];
      el(key).textContent = money.format(row.total / 100);
      el(key + 'Detail').textContent = flat ? (spanish ? 'Solo tarifa base' : 'Base fee only') :
        count.format(row.used) + ' ' + byUnit[unit] + ' · ' + money.format(row.charge / 100) +
        (spanish ? ' de excedente' : ' overage');
    }
    el('year').textContent = money.format(result.year / 100);
    el('yearDetail').textContent = flat ? (spanish ? '12 meses + inicio' : '12 months + setup') :
      (12 - values.months) + (spanish ? ' normales + ' : ' regular + ') + values.months +
      (spanish ? ' de alta demanda + inicio' : ' busy + setup');
  }
  for (const button of root.querySelectorAll('[data-example]')) {
    button.addEventListener('click', () => {
      const names = ['unit', 'base', 'allowance', 'extra', 'setup'];
      const values = button.dataset.example.split('|');
      names.forEach((name, i) => { el(name).value = values[i]; });
      update();
    });
  }
  root.addEventListener('input', update);
  root.addEventListener('change', update);
  update();
  root.hidden = false;
}

if (typeof document !== 'undefined') {
  const root = document.querySelector('[data-cost-calculator]');
  if (root) installCalculator(root);
}
