import unittest
import sys
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from csp_auditor import audit_headers


class TestCSPAuditor(unittest.TestCase):
    def test_detects_unquoted_keyword_and_gtm_bypass(self):
        headers = {
            "Content-Security-Policy": "default-src self; script-src 'unsafe-inline' https://www.googletagmanager.com"
        }
        ids = {f.rule_id for f in audit_headers(headers)}
        self.assertIn("CSP002", ids)  # unquoted self
        self.assertIn("CSP004", ids)  # unsafe-inline
        self.assertIn("CSP007", ids)  # GTM bypass
        self.assertIn("CSP008", ids)  # object-src
        self.assertIn("HDR001", ids)  # HSTS

    def test_strict_headers_clean(self):
        headers = {
            "Content-Security-Policy": "default-src 'none'; script-src 'strict-dynamic' 'nonce-abc'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'",
            "Strict-Transport-Security": "max-age=63072000; includeSubDomains",
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
        }
        self.assertEqual(audit_headers(headers), [])


if __name__ == "__main__":
    unittest.main()
