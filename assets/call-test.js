// This worksheet is local. Results never go into the lead form or analytics.
export function counts(values) {
  const passed = values.filter(v => v === 'pass').length;
  const retry = values.filter(v => v === 'retry').length;
  return { passed, retry, pending: values.length - passed - retry };
}

export function worksheetCsv(rows) {
  const quote = value => '"' + String(value).replaceAll('"', '""') + '"';
  return '\uFEFF' + rows.map(row => row.map(quote).join(',')).join('\r\n') + '\r\n';
}

export function setupWorksheet(panel) {
  const fields = [...panel.querySelectorAll('select')];
  const result = panel.querySelector('output');
  const es = panel.lang === 'es';
  const refresh = () => {
    const { passed, retry, pending } = counts(fields.map(field => field.value));
    result.textContent = es
      ? `Pruebas superadas · ${passed} de ${fields.length}    Por repetir · ${retry}    Pendientes · ${pending}`
      : `${passed} of ${fields.length} passed    ·    ${retry} to repeat    ·    ${pending} untested`;
  };
  fields.forEach(field => field.addEventListener('change', refresh));
  panel.querySelector('[data-clear]').addEventListener('click', () => {
    fields.forEach(field => { field.selectedIndex = 0; });
    refresh();
  });
  panel.querySelector('[data-export]').addEventListener('click', () => {
    const header = es ? ['Prueba', 'Cómo comprobarla', 'Resultado', 'Proveedor', 'Notas']
                      : ['Test', 'What to check', 'Result', 'Provider', 'Notes'];
    const rows = fields.map(field => {
      const item = field.closest('li');
      return [item.querySelector('label').textContent, item.querySelector('p').textContent,
              field.selectedOptions[0].textContent, '', ''];
    });
    const file = new Blob([worksheetCsv([header, ...rows])], {type: 'text/csv;charset=utf-8'});
    const url = URL.createObjectURL(file);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = es ? 'kaico-prueba-de-llamadas.csv' : 'kaico-answering-service-test.csv';
    anchor.click();
    setTimeout(() => URL.revokeObjectURL(url), 1500);
  });
  refresh();
  panel.querySelector('[data-actions]').hidden = false;
}

if (typeof document !== 'undefined') {
  document.querySelectorAll('[data-call-test]').forEach(setupWorksheet);
}
