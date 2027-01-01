import json, os, subprocess, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDITOR = os.path.join(ROOT, "src", "auditor.py")
sys.path.insert(0, os.path.join(ROOT, "src"))
from auditor import audit_config


class TestHAProxyAuditor(unittest.TestCase):
    def test_insecure_and_hardened_cli(self):
        p = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "insecure_haproxy.cfg"), "--sarif"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertEqual(len(json.loads(p.stdout)["runs"][0]["results"]), 4)
        p2 = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "hardened_haproxy.cfg"), "--sarif"], capture_output=True, text=True)
        self.assertEqual(p2.returncode, 0)
        self.assertEqual(len(json.loads(p2.stdout)["runs"][0]["results"]), 0)

    def test_r4_prerelease_and_scoped_stats(self):
        cfg = """
# haproxy_version: 3.4.6-pre1
# dataplaneapi_version: 3.4.4-rc1
scheme: http
tls_ca: /etc/ca.pem
frontend f1
    stats enable
frontend f2
    stats auth admin:secret
"""
        ids = {f["rule_id"] for f in audit_config(cfg)}
        self.assertEqual(ids, {"HAP-001", "HAP-002", "HAP-004"})


if __name__ == "__main__":
    unittest.main()
