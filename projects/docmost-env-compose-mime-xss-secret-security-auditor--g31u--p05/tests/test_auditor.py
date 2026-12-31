import json, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import auditor


class TestAuditor(unittest.TestCase):
    def setUp(self):
        self.ex = Path(__file__).resolve().parent.parent / "examples"

    def test_vulnerable_detected(self):
        fs = auditor.audit_deployment(self.ex / "vulnerable-compose.yml", self.ex / "vulnerable.env")
        ids = {f.rule_id for f in fs}
        self.assertIn("CVE-001", ids)
        self.assertIn("NET-001", ids)

    def test_hardened_clean(self):
        fs = auditor.audit_deployment(self.ex / "hardened-compose.yml", self.ex / "hardened.env")
        self.assertEqual(fs, [])

    def test_sarif_and_cli_exit(self):
        fs = auditor.audit_deployment(self.ex / "vulnerable-compose.yml", self.ex / "vulnerable.env")
        sarif = auditor.to_sarif(fs)
        self.assertEqual(sarif["version"], "2.1.0")
        self.assertGreater(len(sarif["runs"][0]["tool"]["driver"]["rules"]), 0)
        rc = auditor.main(["--compose", str(self.ex / "vulnerable-compose.yml"), "--env", str(self.ex / "vulnerable.env"), "--fail-on", "HIGH"])
        self.assertEqual(rc, 1)
        rc_miss = auditor.main(["--compose", str(self.ex / "missing.yml")])
        self.assertEqual(rc_miss, 2)


if __name__ == "__main__":
    unittest.main()
