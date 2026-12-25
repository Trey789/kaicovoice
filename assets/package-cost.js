// Compare quoted fees in integer US cents. No request or persistent input history.
export function cents(text) {
  const value = String(text ?? '').trim();
  if (!/^\d{1,7}(?:[.,]\d{1,2})?$/.test(value)) return null;
  const [dollars, fraction = ''] = value.split(/[.,]/);
  return Number(dollars) * 100 + Number(fraction.padEnd(2, '0'));
}

export function compare(build, monthly, once) {
  if (!['0', '1500', '3500'].includes(build)) throw new RangeError('Unknown website option');
  const kaico = 499 * 12 * 100 + cents(build);
  const recurring = cents(monthly);
  const upfront = cents(once);
  if (recurring === null || upfront === null) return { kaico };
  const quote = recurring * 12 + upfront;
  return { kaico, quote, difference: quote - kaico };
}

export function describe(difference, es, money) {
  if (!difference) return es ? 'Los dos totales son iguales.' : 'Both first-year totals are equal.';
  const amount = money(Math.abs(difference));
  if (es) return difference > 0 ? 'Front Door cuesta ' + amount + ' menos el primer año.' :
    'La otra opción cuesta ' + amount + ' menos el primer año.';
  return difference > 0 ? 'Front Door costs ' + amount + ' less in year one.' :
    'The other option costs ' + amount + ' less in year one.';
}

function mount(panel) {
  const es = panel.lang === 'es';
  const select = panel.querySelector('select');
  const [monthly, once] = panel.querySelectorAll('input');
  const [kaico, quote, note] = panel.querySelectorAll('[data-amount]');
  const format = new Intl.NumberFormat(es ? 'es-US' : 'en-US', {
    style: 'currency', currency: 'USD', minimumFractionDigits: 0, maximumFractionDigits: 2
  });
  const money = n => format.format(n / 100);
  const render = () => {
    const result = compare(select.value, monthly.value, once.value);
    let error = false;
    for (const input of [monthly, once]) {
      const invalid = !!input.value.trim() && cents(input.value) === null;
      input.setAttribute('aria-invalid', String(invalid));
      error ||= invalid;
    }
    kaico.textContent = money(result.kaico);
    quote.textContent = result.quote === undefined ? (es ? 'Pendiente' : 'Pending') : money(result.quote);
    if (error) {
      note.textContent = es ? 'Usa entre 0 y 9999999.99, sin símbolo de moneda ni separadores de miles.' :
        'Use 0 to 9999999.99 without a currency sign or thousands separators.';
    } else if (result.quote === undefined) {
      note.textContent = es ? 'Ingresa ambos importes. Si no hay un cargo, escribe 0.' :
        'Enter both amounts. Use 0 if there is no charge.';
    } else {
      note.textContent = describe(result.difference, es, money);
    }
  };
  panel.addEventListener('input', render);
  select.addEventListener('change', render);
  panel.querySelector('button').addEventListener('click', () => {
    select.selectedIndex = 0;
    monthly.value = once.value = '';
    render();
    select.focus();
  });
  render();
  panel.hidden = false;
}

if (typeof document !== 'undefined') document.querySelectorAll('[data-package-cost]').forEach(mount);
