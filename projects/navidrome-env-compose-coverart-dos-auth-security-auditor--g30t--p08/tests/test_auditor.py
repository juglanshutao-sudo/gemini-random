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
        self.assertGreater(len(sarif["runs"][0]["tool"]["driver"]["rules"]), 0)

    def test_hardened_fixture_passes_clean(self):
        with open(os.path.join(self.ex, "hardened.env"), encoding="utf-8") as f:
            env = f.read()
        with open(os.path.join(self.ex, "hardened-compose.yml"), encoding="utf-8") as f:
            cmp = f.read()
        self.assertEqual(audit(env, cmp), [])

    def test_cli_fail_on_and_missing_file_error(self):
        rc_vuln = main(["--env", os.path.join(self.ex, "vulnerable.env"), "--compose", os.path.join(self.ex, "vulnerable-compose.yml"), "--fail-on", "HIGH"])
        rc_hard = main(["--env", os.path.join(self.ex, "hardened.env"), "--compose", os.path.join(self.ex, "hardened-compose.yml"), "--fail-on", "HIGH"])
        rc_miss = main(["--env", "/nonexistent/file.env"])
        self.assertEqual(rc_vuln, 2)
        self.assertEqual(rc_hard, 0)
        self.assertEqual(rc_miss, 1)

    def test_redteam_bypasses_blocked(self):
        cmp_bypass = '''services:
  navidrome:
    image: deluan/navidrome:0.59.0
    ports:
      - "4533"
'''
        env_bypass = "ND_PASSWORDENCRYPTIONKEY=e1f2a3b4c5d6e7f8091a2b3c4d5e6f70\nND_EXTAUTH_TRUSTEDSOURCES=0.0.0.0/1\nND_IMAGECACHESIZE=999GB\n"
        ids = {f.rule_id for f in audit(env_bypass, cmp_bypass)}
        self.assertIn("ND-003", ids)
        self.assertIn("ND-004", ids)
        self.assertIn("NET-001", ids)


if __name__ == "__main__":
    unittest.main()
