"""The sales pages may only promise what the scope sheets include (vault wiki/Delivery/Scope-Sheets)."""
import re
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import build

SALES = ("/", "/pricing", "/services/front-door", "/services/job-system", "/services/websites",
         "/services/google-ads", "/services/google-business-profile")
# Built but not running for a real client, or not sold. Take a line out once Trey adds it to a scope sheet.
NOT_INCLUDED = (r"by card(?!\?)", r"card-payment", r"your own Stripe", r"one-tap", r"taps? Accept", r"two-way email", r"tap Approve",
                r"email to approve", r"phone that (answers|picks up)", r"line that answers", r"call answered", r"content and listing pass",
                r"con tarjeta(?!\?)", r"cuenta de Stripe", r"toca Aceptar", r"tocas Aprobar", r"correo para aprobar", r"que contesta\b", r"contestadas?\b")
MONTHLY = {"149", "299", "499", "1750"}


class ScopeMatch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        errors, cls.pages = build.build(write=False)
        assert not errors, errors

    def test_sales_pages_promise_only_what_is_included(self):
        for path in SALES:
            for page in (path, "/es" + path.rstrip("/")):
                body = (ROOT / "src/pages" / ((page.strip("/") or "index") + ".html" if page != "/es" else "es/index.html")).read_text(encoding="utf-8")
                for words in NOT_INCLUDED:
                    if page.endswith("google-business-profile") and "contesta" in words:
                        continue  # the plumber in that story answers his own phone
                    with self.subTest(page=page, words=words):
                        self.assertIsNone(re.search(words, body, re.I))

    def test_monthly_prices_in_search_data_are_current(self):
        for f in sorted((ROOT / "src/schema").glob("*.json")):
            for price in re.findall(r'"price": "(\d+)",\s*"priceCurrency": "USD",\s*"billingDuration": "P1M"', f.read_text(encoding="utf-8")):
                with self.subTest(file=f.name):
                    self.assertIn(price, MONTHLY)


if __name__ == "__main__":
    unittest.main()
