import unittest, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from auditor import audit_metabase_config

class TestMetabaseV2(unittest.TestCase):
    def test_h2_ipv6_and_jdbc_ssl_false(self):
        cfg = """export MB_ENCRYPTION_SECRET_KEY=short # padded
MB_DB_TYPE: h2
MB_JETTY_HOST=[::]
MB_JETTY_SSL=false
MB_DB_CONNECTION_URI=jdbc:postgresql://db:5432/mb?ssl=false
"""
        ids = {f["id"] for f in audit_metabase_config(cfg)}
        self.assertEqual(ids, {"MB-CRYPTO-001", "MB-DB-002", "MB-TLS-001", "MB-DB-001"})

if __name__ == "__main__":
    unittest.main()
