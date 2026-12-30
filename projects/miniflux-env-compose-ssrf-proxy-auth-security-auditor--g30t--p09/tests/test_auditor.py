import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from auditor import audit, to_sarif, main


class TestAuditor(unittest.TestCase):
    def setUp(self):
        self.ex = os.path.join(os.path.dirname(__file__), "..", "examples")

    def test_vulnerable_fixture_flags_cve_and_secrets(self):
        with open(os.path.join(self.ex, "vulnerable.env"), encoding="utf-8") as f:
            env = f.read()
        with open(os.path.join(self.ex, "vulnerable-compose.yml"), encoding="utf-8") as f:
            cmp = f.read()
        findings = audit(env, cmp)
        ids = {f.rule_id for f in findings}
        self.assertIn("CVE-001", ids)
        self.assertIn("SEC-001", ids)
        self.assertIn("NET-001", ids)
        sarif = to_sarif(findings)
        self.assertEqual(sarif["version"], "2.1.0")
        self.assertEqual(len(sarif["runs"][0]["results"]), len(findings))

    def test_hardened_fixture_passes_clean(self):
        with open(os.path.join(self.ex, "hardened.env"), encoding="utf-8") as f:
            env = f.read()
        with open(os.path.join(self.ex, "hardened-compose.yml"), encoding="utf-8") as f:
            cmp = f.read()
        findings = audit(env, cmp)
        self.assertEqual(findings, [])

    def test_cli_fail_on_exit_code(self):
        rc_vuln = main(["--env", os.path.join(self.ex, "vulnerable.env"), "--compose", os.path.join(self.ex, "vulnerable-compose.yml"), "--fail-on", "HIGH"])
        rc_hard = main(["--env", os.path.join(self.ex, "hardened.env"), "--compose", os.path.join(self.ex, "hardened-compose.yml"), "--fail-on", "HIGH"])
        self.assertEqual(rc_vuln, 2)
        self.assertEqual(rc_hard, 0)


if __name__ == "__main__":
    unittest.main()
