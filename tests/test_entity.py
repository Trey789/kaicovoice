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
                        for faq in (n for n in self.nodes[route] if n['@type'] == 'FAQPage'):
                            self.assertTrue(all(q['name'].startswith('¿') for q in faq['mainEntity']))

    def test_phone_pricing_and_demo_are_explicit_in_both_languages(self):
        for prefix, price, demo in [('', '$299 one-time setup and $299 per month', 'English demo'),
                                    ('/es', '$299 de configuración inicial y $299 al mes', 'demo en inglés')]:
            for path in ('/industries/plumbing', '/services/phone'):
                route = prefix + path
                with self.subTest(route=route):
                    body = self.pages[route].split('<main id="main">')[1]
                    hero = body.split('</header>')[0]
                    self.assertTrue('Kaico Voice' in hero and price in hero)
                    self.assertIn('Google Calendar', hero)
                    self.assertIn(demo, body)
                    faqs = [n for n in self.nodes[route] if n['@type'] == 'FAQPage']
                    self.assertEqual(len(faqs), 1)
                    self.assertEqual(len(faqs[0]['mainEntity']), body.count('<details>'))
                    self.assertTrue(any(price in q['acceptedAnswer']['text'] for q in faqs[0]['mainEntity']))
                    self.assertNotRegex(body, r'Pricing Proof Call|500 minutes|500 minutos|Microsoft 365')
            for target in ('/pricing', '/services/phone', '/industries/plumbing'):
                line = next(line for line in self.llms.splitlines() if '(' + build.SITE + prefix + target + ')' in line)
                self.assertEqual(line.count('$299'), 2, line)

    def test_call_capacity_and_price_are_consistent(self):
        for route, html in self.pages.items():
            with self.subTest(route=route):
                self.assertNotRegex(html, r'(?i)first ring|primer timbr(?:e|azo)|every call is picked up')
        for prefix, question, fees in [
                ('', 'What does Front Door cost in the first year?', 'usage fees'),
                ('/es', '¿Cuánto cuesta Front Door el primer año?', 'cargos por uso')]:
            route = prefix + '/pricing'
            faq, = [n for n in self.nodes[route] if n['@type'] == 'FAQPage']
            self.assertEqual(len(faq['mainEntity']), 4)
            item, = [e for e in faq['mainEntity'] if e['name'] == question]
            answer = item['acceptedAnswer']['text']
            for price in ('$1,500', '$499', '$299'):
                self.assertIn(price, answer)
            self.assertIn('<summary>' + question + '</summary><p>' + answer + '</p>', self.pages[route])
            self.assertNotRegex(self.pages[route].split('<main id="main">')[1].split('</main>')[0],
                                r'(?i)receptionist|recepcionista|\$900|\$450')
            path = prefix + '/industries/plumbing'
            summary = next(l for l in self.llms.splitlines() if '(' + build.SITE + path + ')' in l)
            self.assertIn(fees, summary)
            self.assertIn(fees, self.pages[path].split('<main id="main">')[1].split('</header>')[0])

    def test_about_pages_reference_the_company_and_display_verified_details(self):
        pages = {k for k, nodes in self.nodes.items() if any(n['@type'] == 'AboutPage' for n in nodes)}
        self.assertEqual(pages, {'/about', '/es/about'})
        for route, lang, prefix, price in [('/about', 'en', '', '$299 one-time setup and $299 per month'),
                                           ('/es/about', 'es', '/es', '$299 de configuración inicial y $299 al mes')]:
            with self.subTest(route=route):
                html = self.pages[route]
                body = html.split('<main id="main">')[1].split('</main>')[0]
                about, = [n for n in self.nodes[route] if n['@type'] == 'AboutPage']
                company, = [n for n in self.nodes[route] if n['@type'] == 'Organization']
                self.assertEqual(about['url'], build.SITE + route)
                self.assertEqual(about['@id'], about['url'] + '#about')
                self.assertEqual(about['inLanguage'], lang)
                self.assertEqual(about['mainEntity'], {'@id': company['@id']})
                self.assertNotIn('foundingDate', company)
                self.assertIn(about['name'], body)
                self.assertIn('name="description" content="' + about['description'] + '"', html)
                self.assertIn('<loc>' + about['url'] + '</loc>', self.sitemap)
                self.assertIn('](' + about['url'] + ')', self.llms)
                for fact in ('Trey Jordan', '2022', 'Kaico LLC', 'Tulsa, Oklahoma', 'Blue Sands Trucking',
                             'Google Calendar', price):
                    self.assertIn(fact, body)
                for href in [*company['sameAs'], 'mailto:' + company['email'], 'tel:' + company['telephone'],
                             'https://cal.com/kaicovoice/demo', prefix + '/proof', prefix + '/pricing',
                             prefix + '/services/phone', prefix + '/start']:
                    self.assertIn('href="' + href + '"', body)
                for code, target in [('en', '/about'), ('es', '/es/about'), ('x-default', '/about')]:
                    self.assertIn(f'hreflang="{code}" href="{build.SITE}{target}"', html)
        for path, html in self.pages.items():
            prefix = '/es' if path == '/es' or path.startswith('/es/') else ''
            self.assertIn(f'href="{prefix}/about"', html.split('<footer>')[1], path)
            if path in ('/', '/es'):
                self.assertIn(f'<a href="{prefix}/about">Trey Jordan</a>', html.split('<main id="main">')[1])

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
