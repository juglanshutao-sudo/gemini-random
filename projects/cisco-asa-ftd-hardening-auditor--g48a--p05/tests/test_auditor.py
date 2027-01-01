import json, os, subprocess, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDITOR = os.path.join(ROOT, "src", "auditor.py")
sys.path.insert(0, os.path.join(ROOT, "src"))
from auditor import audit_config


class TestCiscoASAAuditor(unittest.TestCase):
    def test_insecure_and_hardened(self):
        p = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "insecure_asa.cfg"), "--sarif"],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        res = json.loads(p.stdout)["runs"][0]["results"]
        self.assertIn("ASA-001", [r["ruleId"] for r in res])

        p2 = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "hardened_asa.cfg"), "--sarif"],
                            capture_output=True, text=True)
        self.assertEqual(p2.returncode, 0)
        self.assertEqual(len(json.loads(p2.stdout)["runs"][0]["results"]), 0)

    def test_r4_scoping_and_full_headers(self):
        # Disabled webvpn must not trigger ASA-001
        self.assertEqual(audit_config("ASA Version 9.19(1)\nwebvpn\n enable outside\n no enable outside\n"), [])
        # Full Cisco header + shorthand 0 0 telnet
        f = audit_config("Cisco Adaptive Security Appliance Software Version 9.19(1)\nwebvpn\n enable outside\ntelnet 0 0 outside\n")
        ids = {x["rule_id"] for x in f}
        self.assertIn("ASA-001", ids)
        self.assertIn("ASA-003", ids)

    def test_missing_file_graceful(self):
        p = subprocess.run([sys.executable, AUDITOR, "nonexistent.cfg", "--json"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 1)


if __name__ == "__main__":
    unittest.main()
