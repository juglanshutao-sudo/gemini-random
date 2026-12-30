import unittest, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from auditor import audit_metabase_config

class TestMetabaseAuditor(unittest.TestCase):
    def test_detects_missing_encryption_tls_and_weak_auth(self):
        cfg = """MB_ENCRYPTION_SECRET_KEY=short
MB_JETTY_HOST=0.0.0.0
MB_JETTY_SSL=false
MB_DB_CONNECTION_URI=postgres://user:pw@db:5432/mb?sslmode=disable
MB_ENABLE_PUBLIC_SHARING=true
MB_PASSWORD_COMPLEXITY=weak
"""
        findings = audit_metabase_config(cfg)
        ids = {x["id"] for x in findings}
        self.assertIn("MB-CRYPTO-001", ids)
        self.assertIn("MB-TLS-001", ids)
        self.assertIn("MB-DB-001", ids)
        self.assertIn("MB-AUTH-001", ids)
        self.assertIn("MB-AUTH-002", ids)

    def test_hardened_metabase_env(self):
        cfg = """MB_ENCRYPTION_SECRET_KEY=a1b2c3d4e5f60718293a4b5c6d7e8f90
MB_JETTY_HOST=127.0.0.1
MB_JETTY_SSL=true
MB_DB_CONNECTION_URI=postgres://user:pw@db:5432/mb?sslmode=verify-full
MB_ENABLE_PUBLIC_SHARING=false
MB_PASSWORD_COMPLEXITY=strong
"""
        findings = audit_metabase_config(cfg)
        self.assertEqual(len(findings), 0)

if __name__ == "__main__":
    unittest.main()
