import json, os, subprocess, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDITOR = os.path.join(ROOT, "src", "auditor.py")
sys.path.insert(0, os.path.join(ROOT, "src"))
from auditor import audit_config


class TestTriggerDevAuditor(unittest.TestCase):
    def test_insecure_and_hardened_cli(self):
        p = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "insecure_compose.yml"), "--sarif"],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        sarif = json.loads(p.stdout)
        self.assertEqual(sarif["runs"][0]["tool"]["driver"]["name"], "trigger-dev-auditor")
        self.assertGreaterEqual(len(sarif["runs"][0]["results"]), 5)

        p2 = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "hardened_compose.yml"), "--sarif"],
                            capture_output=True, text=True)
        self.assertEqual(p2.returncode, 0)
        self.assertEqual(len(json.loads(p2.stdout)["runs"][0]["results"]), 0)

    def test_r4_edge_cases(self):
        # Commented lines & non-port labels must not trigger TRG-001/TRG-006
        clean = (
            "# image: ghcr.io/triggerdotdev/trigger.dev:4.5.5\n"
            "label: app-12:5432\n"
            "MAGIC_LINK_SECRET=" + ("a" * 40) + "\n"
            "WHITELISTED_EMAILS=ops@example.com\n"
        )
        self.assertEqual(audit_config(clean), [])
        # Prerelease 4.5.6-beta.1 and @ in Redis path must still be caught
        bad = (
            "image: ghcr.io/triggerdotdev/trigger.dev:4.5.6-beta.1\n"
            "MAGIC_LINK_SECRET=changeme\n"
            "MAGIC_LINK_SECRET=" + ("b" * 40) + "\n"
            "WHITELISTED_EMAILS=ops@example.com\n"
            "REDIS_URL=redis://redis:6379/foo@bar\n"
        )
        rids = {f["rule_id"] for f in audit_config(bad)}
        self.assertTrue({"TRG-001", "TRG-002", "TRG-005"}.issubset(rids))

    def test_missing_file_graceful(self):
        p = subprocess.run([sys.executable, AUDITOR, "/nonexistent/trigger.yml"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 1)
        self.assertIn("Error reading", p.stderr)


if __name__ == "__main__":
    unittest.main()
