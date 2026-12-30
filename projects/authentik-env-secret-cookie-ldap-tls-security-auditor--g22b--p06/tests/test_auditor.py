import unittest, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from auditor import audit_authentik_env

class TestAuthentikAuditor(unittest.TestCase):
    def test_detects_weak_secret_debug_and_ssl_disable(self):
        cfg = """AUTHENTIK_SECRET_KEY=changeme
AUTHENTIK_DEBUG=true
AUTHENTIK_POSTGRESQL__PASSWORD=postgres
AUTHENTIK_POSTGRESQL__SSLMODE=disable
AUTHENTIK_LISTEN__HTTP=0.0.0.0:9000
"""
        findings = audit_authentik_env(cfg)
        ids = {x["id"] for x in findings}
        self.assertIn("AK-CRYPTO-001", ids)
        self.assertIn("AK-DEBUG-001", ids)
        self.assertIn("AK-DB-001", ids)
        self.assertIn("AK-TLS-001", ids)
        self.assertIn("AK-NET-001", ids)

    def test_clean_hardened_env(self):
        cfg = """AUTHENTIK_SECRET_KEY=9f8e7d6c5b4a392817263544536271809f8e7d6c5b4a39281726354453627180
AUTHENTIK_DEBUG=false
AUTHENTIK_POSTGRESQL__PASSWORD=Str0ng!Rand0mDbPass#2026
AUTHENTIK_POSTGRESQL__SSLMODE=verify-full
AUTHENTIK_LISTEN__HTTP=127.0.0.1:9000
"""
        findings = audit_authentik_env(cfg)
        self.assertEqual(len(findings), 0)

if __name__ == "__main__":
    unittest.main()
