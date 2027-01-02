import unittest, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from auditor import audit_directus_env

class TestDirectusV2(unittest.TestCase):
    def test_boolean_1_0_bypass_and_credentialed_cors(self):
        bad = (
            "SECRET=short\n"
            "CORS_ENABLED=1\n"
            "CORS_ORIGIN=true\n"
            "CORS_CREDENTIALS=yes\n"
            "RATE_LIMITER_ENABLED=0\n"
            "PUBLIC_URL=http://api.example.com\n"
        )
        f = audit_directus_env(bad)
        by_id = {x["rule_id"]: x for x in f}
        self.assertEqual(by_id["DIR-CORS-001"]["severity"], "CRITICAL")
        self.assertIn("DIR-CRYPTO-001", by_id)
        self.assertIn("DIR-RATE-001", by_id)
        self.assertIn("DIR-TLS-001", by_id)

    def test_hardened_clean(self):
        s1 = "K9x!mP2#qR8vL4nW7zB5cT1yF6hJ3dG0"
        s2 = "M4n$tW8@pL3vK9xR2bQ7zF1yH5jC6dE0"
        good = (
            f"SECRET={s1}\nKEY={s2}\n"
            "CORS_ENABLED=true\nCORS_ORIGIN=https://app.example.com\n"
            "REFRESH_TOKEN_COOKIE_SECURE=true\nRATE_LIMITER_ENABLED=true\n"
            "PUBLIC_URL=https://api.example.com\n"
        )
        self.assertEqual(audit_directus_env(good), [])

if __name__ == "__main__":
    unittest.main()
