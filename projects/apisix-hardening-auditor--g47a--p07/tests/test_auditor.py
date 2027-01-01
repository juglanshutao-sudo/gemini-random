import json, os, subprocess, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDITOR = os.path.join(ROOT, "src", "auditor.py")
sys.path.insert(0, os.path.join(ROOT, "src"))
from auditor import audit_config


class TestApisixAuditor(unittest.TestCase):
    def test_insecure_and_hardened_cli(self):
        p = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "insecure_apisix.yaml"), "--sarif"],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        sarif = json.loads(p.stdout)
        self.assertEqual(sarif["runs"][0]["tool"]["driver"]["name"], "apisix-auditor")
        self.assertEqual(len(sarif["runs"][0]["results"]), 5)

        p2 = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "hardened_apisix.yaml"), "--sarif"],
                            capture_output=True, text=True)
        self.assertEqual(p2.returncode, 0)

    def test_r4_scoping_and_variants(self):
        # Non-admin key & route CIDR must not false-positive
        clean = "plugins:\n  key-auth:\n    key: short-test\nroutes:\n  - remote_addrs:\n      - 0.0.0.0/0\n"
        self.assertEqual(audit_config(clean), [])
        # bitnami/apisix + YAML anchor default key + portless http://etcd must fire
        bad = "image: bitnami/apisix:3.19.0\nx-key: &k edd1c9f034335f136f87ad84b625c8f1\nhost: http://etcd.internal\n"
        self.assertEqual({f["rule_id"] for f in audit_config(bad)}, {"APX-002", "APX-003", "APX-005"})

    def test_missing_file_graceful(self):
        p = subprocess.run([sys.executable, AUDITOR, "/nonexistent/apisix.yaml"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 1)


if __name__ == "__main__":
    unittest.main()
