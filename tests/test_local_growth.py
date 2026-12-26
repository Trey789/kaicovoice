"""Contract for the two unlisted pilot pages and their shared layout."""
import pathlib
import re
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import build


class LocalGrowth(unittest.TestCase):
    routes = ("/local-growth", "/es/local-growth")

    @classmethod
    def setUpClass(cls):
        errors, cls.output = build.build(write=False)
        assert not errors, errors

    def test_pilot_is_unlisted_in_both_languages(self):
        for route in self.routes:
            html = self.output[route]
            self.assertIn('<meta name="robots" content="noindex, nofollow" />', html)
            self.assertIn(f'<link rel="canonical" href="{build.SITE}{route}"', html)
            for code, path in zip(("en", "es"), self.routes):
                self.assertIn(f'href="{path}" lang="{code}"', html)
            self.assertNotIn("{{", html)
        for name, output in self.output.items():
            if name not in self.routes:
                self.assertNotIn("/local-growth", output, name)

    def test_focus_layout_leaves_standard_pages_alone(self):
        for path, html in self.output.items():
            if not path.startswith("/"):
                continue
            with self.subTest(path=path):
                pilot = path in self.routes
                self.assertEqual('/assets/local-growth.css' in html, pilot)
                self.assertEqual('class="sticky-cta"' in html, not pilot)
                self.assertEqual('/assets/ghost-fibers.js' in html, not pilot)
                self.assertEqual('/assets/ghost-fibers.css' in html, not pilot)
                self.assertIn('<nav>', html)
                self.assertIn('<footer>', html)
                self.assertIn('/assets/attribution.js', html)

    def test_package_totals_and_actions_match_the_mobile_comparison(self):
        expected = [
            ("Get Found", "$499", "$149"),
            ("Get More Jobs", "$750", "$599"),
            ("Capture More Jobs", "$1,250", "$899"),
        ]
        for route in self.routes:
            html = self.output[route]
            articles = re.findall(r'<article .*?</article>', html, re.S)
            rows = re.findall(r'<tr><th scope="row".*?</tr>', html, re.S)
            self.assertEqual(len(articles), 3)
            self.assertEqual(len(rows), 3)
            self.assertEqual(html.count('class="btn btn-signal"'), 1)
            self.assertIn('href="https://cal.com/kaicovoice/demo"', articles[1])
            # The home page form asks which plan, and none of the plans is a pilot package.
            intake = '/es/start?plan=other' if route.startswith('/es/') else '/start?plan=other'
            for i, ((name, setup, monthly), card, row) in enumerate(zip(expected, articles, rows)):
                with self.subTest(route=route, name=name):
                    self.assertIn(f'>{name}</h2>', card)
                    self.assertIn(f'>{name}</span>', row)
                    self.assertEqual(re.findall(r'<dd>(.*?)</dd>', card), [setup, monthly])
                    self.assertEqual(re.findall(r'<td>(.*?)</td>', row), [setup, monthly])
                    self.assertIn('href="#' + re.search(r'id="([^"]+)"', card)[1] + '"', row)
                    self.assertEqual("pilot-pick" in card, i == 1)
                    self.assertEqual("btn-signal" in card, i == 1)
                    if i != 1:
                        self.assertIn(f'href="{intake}"', card)
