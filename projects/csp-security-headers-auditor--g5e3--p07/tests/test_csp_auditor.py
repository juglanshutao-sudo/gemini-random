import unittest
import sys
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from csp_auditor import audit_headers


class TestCSPAuditorV2(unittest.TestCase):
    def test_case_insensitive_script_src_elem_and_hsts_zero(self):
        headers = {
            "Content-Security-Policy": "default-src 'NONE'; script-src 'strict-dynamic' 'nonce-AbC'; script-src-elem 'UNSAFE-INLINE' DATA: https://www.googletagmanager.com:443; object-src 'NONE'; base-uri 'none'; frame-ancestors 'none'",
            "Strict-Transport-Security": "max-age=0",
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
        }
        ids = {f.rule_id for f in audit_headers(headers)}
        self.assertIn("CSP004", ids)
        self.assertIn("CSP006", ids)
        self.assertIn("CSP007", ids)
        self.assertIn("HDR001", ids)

    def test_empty_script_src_does_not_fallback(self):
        headers = {
            "Content-Security-Policy": "default-src 'unsafe-inline'; script-src ; object-src 'none'; base-uri 'none'; frame-ancestors 'none'",
            "Strict-Transport-Security": "max-age=31536000",
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
        }
        ids = {f.rule_id for f in audit_headers(headers)}
        self.assertNotIn("CSP004", ids)


if __name__ == "__main__":
    unittest.main()
