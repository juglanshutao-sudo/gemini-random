import json, os, subprocess, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDITOR = os.path.join(ROOT, "src", "auditor.py")
sys.path.insert(0, os.path.join(ROOT, "src"))
from auditor import audit_config


class TestFluentBitAuditor(unittest.TestCase):
    def test_insecure_and_hardened(self):
        p = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "insecure_fluentbit.conf"), "--sarif"],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertEqual(len(json.loads(p.stdout)["runs"][0]["results"]), 5)

        p2 = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "hardened_fluentbit.conf"), "--sarif"],
                            capture_output=True, text=True)
        self.assertEqual(p2.returncode, 0)
        self.assertEqual(len(json.loads(p2.stdout)["runs"][0]["results"]), 0)

    def test_r4_yaml_prerelease_tlsverify_and_hash_secret(self):
        yml = (
            "# fluent-bit/5.0.8-rc1\n"
            "service:\n  supervisor: on\n  http_server: on\n  http_listen: '[::]'\n"
            "pipeline:\n  outputs:\n    - name: forward\n      shared_key: '#secret'\n      tls: on\n      tls.verify: off\n"
        )
        ids = {f["rule_id"] for f in audit_config(yml, "fluent-bit.yaml")}
        self.assertEqual(ids, {"FLB-001", "FLB-002", "FLB-003", "FLB-004"})
        # Empty_Shared_Key False without Shared_Key must not trigger FLB-001
        clean = "# fluent-bit 5.0.7\n[OUTPUT]\n  Name forward\n  Empty_Shared_Key False\n  tls On\n  tls.verify On\n"
        self.assertEqual(audit_config(clean), [])


if __name__ == "__main__":
    unittest.main()
