import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_kong_conf


class TestKongAuditor(unittest.TestCase):
    def test_v2_rules_and_cidr_bypass(self):
        bad = """
admin_listen = "[::ffff:0.0.0.0]:8001, 0.0.0.0:8444 ssl http2"
admin_gui_listen = *:8002
trusted_ips = 0.0.0.0/1, 128.0.0.0/1
pg_ssl = off
pg_ssl_verify = off
pg_password = shortpw
ssl_protocols = TLSv1 TLSv1.2
lua_ssl_verify_depth = -1
plugins = bundled,pre-function
"""
        ids = {f["rule_id"] for f in audit_kong_conf(bad)}
        self.assertTrue({"KONG-ADMIN-001", "KONG-ADMIN-002", "KONG-HTTP2-001", "KONG-NET-001", "KONG-DB-001", "KONG-DB-002", "KONG-DB-003", "KONG-TLS-001", "KONG-TLS-002", "KONG-PLUG-001"}.issubset(ids))

        good = """
admin_listen = 127.0.0.1:8444 ssl
trusted_ips = 10.0.0.0/8
pg_ssl = on
pg_ssl_verify = on
pg_password = {vault://env/kong_pg_pw}
ssl_protocols = TLSv1.2 TLSv1.3
lua_ssl_verify_depth = 2
plugins = bundled
"""
        self.assertEqual(audit_kong_conf(good), [])


if __name__ == "__main__":
    unittest.main()
