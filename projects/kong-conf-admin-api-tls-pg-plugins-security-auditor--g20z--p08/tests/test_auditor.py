import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_kong_conf


class TestKongAuditor(unittest.TestCase):
    def test_bad_and_good(self):
        bad = """
admin_listen = 0.0.0.0:8001, 0.0.0.0:8444 ssl http2
trusted_ips = 0.0.0.0/0, ::/0
pg_ssl = off
pg_ssl_verify = off
ssl_protocols = TLSv1 TLSv1.1 TLSv1.2
lua_ssl_verify_depth = 0
"""
        ids = {f["rule_id"] for f in audit_kong_conf(bad)}
        self.assertTrue({"KONG-ADMIN-001", "KONG-HTTP2-001", "KONG-NET-001", "KONG-DB-001", "KONG-DB-002", "KONG-TLS-001", "KONG-TLS-002"}.issubset(ids))

        good = """
admin_listen = 127.0.0.1:8444 ssl
trusted_ips = 10.0.0.0/8
pg_ssl = on
pg_ssl_verify = on
ssl_protocols = TLSv1.2 TLSv1.3
lua_ssl_verify_depth = 2
"""
        self.assertEqual(audit_kong_conf(good), [])


if __name__ == "__main__":
    unittest.main()
