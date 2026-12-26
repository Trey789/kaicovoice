import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import vm from 'node:vm';
const page = lang => readFileSync(new URL(`../src/pages/${lang}pricing.html`, import.meta.url), 'utf8');
const swipeScript = html => html.match(/<script>([\s\S]*?plan-pick[\s\S]*?)<\/script>/)?.[1] ?? '';

// A stand-in for the browser: three 300px cards with a 12px gap in a row 340px wide.
function open(html, phone) {
  const lists = [0, 1, 2].map(() => ({ open: true }));
  const picks = [0, 1, 2].map(i => ({ attrs: {}, setAttribute(k, v) { this.attrs[k] = String(v); }, addEventListener(_, f) { this.click = f; }, i }));
  const row = { children: [0, 1, 2].map(i => ({ offsetLeft: 24 + i * 312 })), scrollLeft: 0, clientWidth: 340, scrollWidth: 972,
    addEventListener(_, f) { this.scrolled = f; }, scrollTo(o) { this.scrollLeft = Math.min(o.left, this.scrollWidth - this.clientWidth); this.scrolled(); },
    querySelectorAll: () => lists };
  const media = { matches: phone };
  vm.runInNewContext(swipeScript(html), { document: { querySelector: () => row, querySelectorAll: () => picks }, window: { matchMedia: () => media } });
  return { lists, picks, row, media, now: () => picks.findIndex(p => p.attrs['aria-current'] === 'true') };
}

for (const lang of ['', 'es/']) {
  const html = page(lang), name = lang || 'en/';
  test(`${name} prices go up from left to right, in the buttons, the cards and the table`, () => {
    const cards = [...html.matchAll(/<article class="plan[^"]*" id="([a-z-]+)">[\s\S]*?class="plan-price"><b>([^<]+)<[\s\S]*?<\/article>/g)].map(m => [m[1], m[2]]);
    const picks = [...html.matchAll(/<a href="#([a-z-]+)"[^>]*>[^<]+<b>([^<]+)<\/b><\/a>/g)].map(m => [m[1], m[2]]);
    assert.deepEqual(cards, [['google-listing', '$299'], ['front-door', '$499'], ['growth', '$1,750']]);
    assert.deepEqual(picks, cards);
    assert.deepEqual([...html.matchAll(/<th scope="col"[^>]*>([^<]+)</g)].map(m => m[1]).slice(1), ['Google Listing', 'Front Door', 'Growth']);
  });
  test(`${name} every list is open in the page itself, so nothing is lost without scripts`, () => {
    assert.equal([...html.matchAll(/<details class="plan-list" open>/g)].length, 3);
  });
  test(`${name} lists are tucked away on a phone and open on a computer`, () => {
    assert.deepEqual(open(html, true).lists.map(l => l.open), [false, false, false]);
    const wide = open(html, false);
    assert.deepEqual(wide.lists.map(l => l.open), [true, true, true]);
    wide.media.matches = true; wide.media.onchange();
    assert.deepEqual(wide.lists.map(l => l.open), [false, false, false]);
  });
  test(`${name} a price button moves to its card, and the lit button follows a swipe`, () => {
    const p = open(html, true);
    for (const i of [2, 1, 0]) {
      let stopped = false;
      p.picks[i].click({ preventDefault() { stopped = true; } });
      assert.ok(stopped); assert.equal(p.now(), i);
    }
    p.row.scrollLeft = 330; p.row.scrolled();
    assert.equal(p.now(), 1);
  });
}
test('both languages run the same swipe script', () => {
  assert.ok(swipeScript(page('')));
  assert.equal(swipeScript(page('')), swipeScript(page('es/')));
});
