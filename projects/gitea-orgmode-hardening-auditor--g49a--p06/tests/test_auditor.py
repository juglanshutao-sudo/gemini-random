import json, os, subprocess, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDITOR = os.path.join(ROOT, "src", "auditor.py")
sys.path.insert(0, os.path.join(ROOT, "src"))
from auditor import audit_config


class TestGiteaAuditor(unittest.TestCase):
    def test_insecure_and_hardened_cli(self):
        p = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "insecure_app.ini"), "--sarif"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertEqual(len(json.loads(p.stdout)["runs"][0]["results"]), 5)
        p2 = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "hardened_app.ini"), "--sarif"], capture_output=True, text=True)
        self.assertEqual(p2.returncode, 0)
        self.assertEqual(len(json.loads(p2.stdout)["runs"][0]["results"]), 0)

    def test_r4_inline_comments_prerelease_and_overrides(self):
        cfg = """
# gitea_version: 1.27.1-pre1
[service] # inline comment
REQUIRE_SIGNIN_VIEW = false ; tighten later
[server]
PROTOCOL = http # dev
PROTOCOL = https
[security]
INTERNAL_TOKEN = changeme ; long trailing comment padding padding padding
"""
        ids = {f["rule_id"] for f in audit_config(cfg)}
        self.assertEqual(ids, {"GTE-001", "GTE-002", "GTE-005"})


if __name__ == "__main__":
    unittest.main()
