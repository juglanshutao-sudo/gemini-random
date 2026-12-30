import unittest, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from auditor import audit_directus_env
class TestDirectus(unittest.TestCase):
    def test_flags_and_clean(self):
        bad = "SECRET=replace-with-secure-random-value\nCORS_ENABLED=true\nCORS_ORIGIN=true\nREFRESH_TOKEN_COOKIE_SECURE=false\nRATE_LIMITER_ENABLED=false\n"
        self.assertEqual({f["id"] for f in audit_directus_env(bad)}, {"DIR-CRYPTO-001", "DIR-CORS-001", "DIR-TLS-001", "DIR-DOS-001"})
        good = "SECRET=9f8e7d6c5b4a392817263544536271809f8e7d6c\nCORS_ENABLED=true\nCORS_ORIGIN=https://cms.example.com\nREFRESH_TOKEN_COOKIE_SECURE=true\nRATE_LIMITER_ENABLED=true\n"
        self.assertEqual(len(audit_directus_env(good)), 0)
if __name__ == "__main__": unittest.main()
