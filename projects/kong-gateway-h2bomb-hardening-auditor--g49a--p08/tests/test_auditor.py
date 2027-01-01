import json, os, subprocess, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDITOR = os.path.join(ROOT, "src", "auditor.py")
sys.path.insert(0, os.path.join(ROOT, "src"))
from auditor import audit_config


class TestKongAuditor(unittest.TestCase):
    def test_insecure_and_hardened_cli(self):
        p = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "insecure_kong.conf"), "--sarif"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertEqual(len(json.loads(p.stdout)["runs"][0]["results"]), 5)
        p2 = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "hardened_kong.conf"), "--sarif"], capture_output=True, text=True)
        self.assertEqual(p2.returncode, 0)
        self.assertEqual(len(json.loads(p2.stdout)["runs"][0]["results"]), 0)

    def test_r4_wildcard_ipv6_inline_comments_prerelease(self):
        cfg = """
# kong_version: 3.14.0.6-rc1
proxy_listen = *:8443 ssl http2
admin_listen = [::0]:8001
pg_ssl_verify = off
pg_ssl_verify = on
pg_password = short # very long inline comment should not hide weak password
"""
        ids = {f["rule_id"] for f in audit_config(cfg)}
        self.assertEqual(ids, {"KNG-001", "KNG-002", "KNG-003", "KNG-005"})


if __name__ == "__main__":
    unittest.main()
