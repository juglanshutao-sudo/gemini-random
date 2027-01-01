import json, os, subprocess, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDITOR = os.path.join(ROOT, "src", "auditor.py")
sys.path.insert(0, os.path.join(ROOT, "src"))
from auditor import audit_config


class TestGitLabAuditor(unittest.TestCase):
    def test_insecure_and_hardened_cli(self):
        p = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "insecure_gitlab.rb"), "--sarif"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertEqual(len(json.loads(p.stdout)["runs"][0]["results"]), 5)
        p2 = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "hardened_gitlab.rb"), "--sarif"], capture_output=True, text=True)
        self.assertEqual(p2.returncode, 0)
        self.assertEqual(len(json.loads(p2.stdout)["runs"][0]["results"]), 0)

    def test_r4_inline_comments_overrides_prerelease_and_parens(self):
        cfg = """
gitlab_version = 19.4.2-dev
external_url('http://a.local')
external_url('https://a.local')
gitlab_rails['gitlab_signup_enabled'] = false # was gitlab_rails['gitlab_signup_enabled'] = true
gitlab_rails['restricted_visibility_levels'] = ['public']
gitlab_rails['restricted_visibility_levels'] = []
gitlab_rails['secret_key_base'] = '                                        '
"""
        ids = {f["rule_id"] for f in audit_config(cfg)}
        self.assertEqual(ids, {"GLB-001", "GLB-003", "GLB-005"})


if __name__ == "__main__":
    unittest.main()
