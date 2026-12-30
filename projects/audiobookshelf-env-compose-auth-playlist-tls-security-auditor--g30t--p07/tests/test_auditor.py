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
  audiobookshelf:
    image: ghcr.io/advplyr/audiobookshelf:2.38.1@sha256:deadbeef
    volumes:
      - "//:/host"
      - "/run/docker.sock:/run/docker.sock"
    ports:
      - "127.0.0.10:13378:80"
'''
        env_bypass = "JWT_SECRET_KEY=4b5c6d7e8f90a1b2c3d4e5f60718293a4b5c6d7e8f90a1b2\nBASE_URL=http://localhost.evil.com\n"
        ids = {f.rule_id for f in audit(env_bypass, cmp_bypass)}
        self.assertIn("CVE-001", ids)
        self.assertIn("ABS-003", ids)
        self.assertIn("ABS-004", ids)
        self.assertIn("NET-001", ids)


if __name__ == "__main__":
    unittest.main()
