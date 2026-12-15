"""Public HTML, structured data and bilingual navigation must describe the same business."""
from html import unescape
import re
import unittest
from unittest.mock import patch

from test_shared_schema import LinkedData, build


class EntityMarkup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        errors, outputs = build.build(write=False)
        assert not errors, errors
        cls.pages = {k: v for k, v in outputs.items() if k.startswith('/')}
        cls.llms = outputs['llms.txt']
        cls.sitemap = outputs['sitemap.xml']
        cls.nodes = {k: LinkedData(v).nodes for k, v in cls.pages.items()}

    def test_bilingual_service_pairs_have_stable_ids_and_a_single_provider(self):
        pairs = [p for p in self.pages if p.startswith('/services/') or p == '/tulsa']
        self.assertEqual(len(pairs), 8)
        for path in pairs:
            for prefix in ('', '/es'):
                route = prefix + path
                with self.subTest(route=route):
                    nodes = [n for n in self.nodes[route] if n['@type'] == 'Service']
                    self.assertEqual(len(nodes), 1)
                    item = nodes[0]
                    self.assertEqual(item['provider'], {'@id': build.SITE + '/#organization'})
                    self.assertEqual(item.get('@id'), build.SITE + path + '#service')
                    self.assertEqual(item['url'], build.SITE + route)
                    if prefix:
                        self.assertIn(item['name'], self.pages[route])
                        self.assertIn(item['description'], self.pages[route])
                        self.assertNotIn('offers', item)
                        self.assertFalse(any(n['@type'] == 'FAQPage' for n in self.nodes[route]))

    def test_breadcrumbs_follow_visible_valid_paths(self):
        for route, html in self.pages.items():
            with self.subTest(route=route):
                nodes = [n for n in self.nodes[route] if n['@type'] == 'BreadcrumbList']
                trail = re.search(r'<p class="breadcrumbs">(.*?)</p>', html, re.S)
                self.assertEqual(len(nodes), int(bool(trail)))
                if not nodes:
                    continue
                items = nodes[0]['itemListElement']
                self.assertGreaterEqual(len(items), 2)
                self.assertEqual(items[-1]['item'], build.SITE + route)
                prefix = '/es' if route.startswith('/es/') else '/'
                self.assertEqual(items[0]['item'], build.SITE + prefix)
                for pos, item in enumerate(items, 1):
                    self.assertEqual(item['position'], pos)
                    self.assertIn(item['name'], unescape(trail.group(1)))
                    self.assertIn(item['item'].removeprefix(build.SITE), self.pages)
        self.assertTrue(any(n['@type'] == 'BreadcrumbList' and len(n['itemListElement']) == 3
                            for n in self.nodes['/es/guides/ai-receptionist-cost']))

    def test_faq_answers_match_displayed_copy(self):
        for route, html in self.pages.items():
            def plain(value):
                return ' '.join(unescape(re.sub(r'<[^>]*>', '', value)).split())
            visible = {plain(q): plain(a) for q, a in re.findall(
                r'<details[^>]*>\s*<summary>([^<]*)</summary>\s*<p>(.*?)</p>', html, re.S)}
            for node in self.nodes[route]:
                if node['@type'] != 'FAQPage':
                    continue
                for question in node['mainEntity']:
                    with self.subTest(route=route, question=question['name']):
                        self.assertEqual(visible.get(question['name']), question['acceptedAnswer']['text'])

    def test_skip_links_and_public_guide(self):
        for route, html in self.pages.items():
            with self.subTest(route=route):
                self.assertEqual(len(re.findall(r'<main\b[^>]*\bid="main"', html)), 1)
        listed = re.findall(r'\]\((https://[^)]+)\)', self.llms)
        self.assertCountEqual(listed, re.findall(r'<loc>(.*?)</loc>', self.sitemap))

    @patch('build.subprocess.run')
    def test_sitemap_uses_generated_html_to_detect_shared_changes(self, run):
        page = {'canonical': '/es/pricing', 'html': 'precio'}
        prior = build.subprocess.CompletedProcess([], 0, stdout=b'precio')
        dated = build.subprocess.CompletedProcess([], 0, stdout='2026-09-10\n')
        run.side_effect = [prior, dated, prior]
        self.assertEqual(build.lastmod(build.ROOT, page), '2026-09-10')
        self.assertEqual(run.call_args_list[0].args[0][-1], 'HEAD:es/pricing.html')
        page['html'] = 'precio y condiciones'
        self.assertEqual(build.lastmod(build.ROOT, page), build.datetime.date.today().isoformat())

    def test_neutral_review_invitations_and_limited_on_site_work(self):
        for prefix, county, obsolete in [('', 'Tulsa County', 'route unhappy customers'),
                                         ('/es', 'condado de Tulsa', 'primero a los clientes insatisfechos')]:
            self.assertFalse(obsolete in self.pages[prefix + '/services/google-business-profile'])
            self.assertIn(county, self.pages[prefix or '/'])
            self.assertIn(county, self.pages[prefix + '/services/websites'])
