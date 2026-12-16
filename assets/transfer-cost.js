// USD in cents. Quotes include all non-transfer monthly charges for the same calls.
export function compareTransfers({attempts, missed, baseA, rateA, baseB, rateB}) {
  if (![attempts, missed].every(n => Number.isInteger(n) && n >= 0 && n <= 100000) || missed > attempts)
    throw new RangeError('Invalid transfer counts');
  const cents = value => {
    const rounded = Math.round(value * 100);
    if (!Number.isFinite(value) || value < 0 || value > 100000 || Math.abs(value * 100 - rounded) > 1e-7)
      throw new RangeError('Invalid dollar amount');
    return rounded;
  };
  const connected = attempts - missed;
  const a = cents(baseA) + attempts * cents(rateA);
  const b = cents(baseB) + connected * cents(rateB);
  return {a, b, connected, difference: Math.abs(a - b)};
}

export function mountTransfers(root) {
  const es = root.lang === 'es';
  const fmt = new Intl.NumberFormat(es ? 'es-US' : 'en-US', {style:'currency', currency:'USD'});
  const dollars = cents => fmt.format(cents / 100);
  const inputs = Array.from(root.querySelectorAll('input[data-tc]'));
  const get = key => root.querySelector('[data-tc="' + key + '"]');
  function render() {
    const values = {};
    let invalid = false;
    for (const field of inputs) {
      values[field.dataset.tc] = field.valueAsNumber;
      const bad = !field.validity.valid || !Number.isFinite(field.valueAsNumber);
      field.setAttribute('aria-invalid', String(bad));
      invalid ||= bad;
    }
    const impossible = !invalid && values.missed > values.attempts;
    if (impossible) get('missed').setAttribute('aria-invalid','true');
    const error = get('error');
    get('results').hidden = invalid || impossible;
    error.hidden = !invalid && !impossible;
    if (invalid || impossible) {
      error.textContent = impossible
        ? (es ? 'Los intentos sin respuesta no pueden superar el total de intentos.' : 'Unanswered attempts cannot exceed total attempts.')
        : (es ? 'Usa números enteros para los intentos y hasta dos decimales para los precios. Ingresa valores de 0 a 100,000.' : 'Use whole counts and prices with up to two decimal places. Enter values from 0 to 100,000.');
      return;
    }
    const {a, b, connected, difference} = compareTransfers(values);
    for (const [id, amount, units, rate, base] of [
      ['A',a,values.attempts,values.rateA,values.baseA], ['B',b,connected,values.rateB,values.baseB]
    ]) {
      get('total' + id).textContent = dollars(amount);
      get('math' + id).textContent = fmt.format(base) + ' + ' + units + ' × ' + fmt.format(rate);
      get('bar' + id).style.width = (amount * 100 / Math.max(a,b,1)) + '%';
    }
    const cheaper = a < b ? 'A' : 'B';
    get('gap').textContent = !difference
      ? (es ? 'Los dos planes cuestan lo mismo este mes.' : 'Both plans cost the same this month.')
      : es ? 'El plan ' + cheaper + ' cuesta ' + dollars(difference) + ' menos este mes.'
        : 'Plan ' + cheaper + ' costs ' + dollars(difference) + ' less this month.';
  }
  root.addEventListener('input', render);
  get('reset').addEventListener('click', () => {
    for (const field of inputs) field.value = field.defaultValue;
    render();
  });
  render();
  root.hidden = false;
}
if (typeof document !== 'undefined') {
  const panel = document.querySelector('[data-transfer-comparison]');
  if (panel) mountTransfers(panel);
}
