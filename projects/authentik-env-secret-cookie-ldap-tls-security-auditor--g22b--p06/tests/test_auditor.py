import unittest, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from auditor import audit_authentik_env

class TestAuthentikV2(unittest.TestCase):
    def test_comment_export_and_repeated_secret_caught(self):
        cfg = """export AUTHENTIK_SECRET_KEY=changeme_changeme_changeme_changeme # padded
AUTHENTIK_DEBUG=true # inline
AUTHENTIK_POSTGRESQL__SSLMODE=prefer
AUTHENTIK_LISTEN__HTTP=[::]:9000
"""
        ids = {f["id"] for f in audit_authentik_env(cfg)}
        self.assertEqual(ids, {"AK-CRYPTO-001", "AK-DEBUG-001", "AK-TLS-001", "AK-NET-001"})

    def test_hardened_clean(self):
        cfg = """AUTHENTIK_SECRET_KEY=9f8e7d6c5b4a392817263544536271809f8e7d6c5b4a39281726354453627180
AUTHENTIK_DEBUG=false
AUTHENTIK_POSTGRESQL__SSLMODE=verify-full
AUTHENTIK_LISTEN__HTTP=127.0.0.1:9000
"""
        self.assertEqual(len(audit_authentik_env(cfg)), 0)

if __name__ == "__main__":
    unittest.main()
