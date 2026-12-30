import json, tempfile, unittest
from pathlib import Path
from src.auditor import audit_file, to_sarif


VULN_ENV = """
SECRET_KEY=changeme
UTILS_SECRET=changeme
FILE_STORAGE=local
NODE_TLS_REJECT_UNAUTHORIZED=0
FORCE_HTTPS=false
URL=http://wiki.corp.example
PGSSLMODE=disable
AWS_S3_ACL=public-read
OIDC_CLIENT_SECRET=test
"""

SAFE_ENV = """
SECRET_KEY=7f9c2e8a4b1d6f3a9e0c5b8d2a7f4e1c9b3d6a8e5f2c0b7d4a1e8f5c2b9d6a3e
UTILS_SECRET=3a8e5c1f9b4d2a7e6c0f8b3d5a2e9c4f1b7d8a3e6c5f0b2d9a4e7c1f8b6d3a5e
FILE_STORAGE=s3
FORCE_HTTPS=true
URL=https://wiki.corp.example
PGSSLMODE=verify-full
AWS_S3_ACL=private
OIDC_CLIENT_SECRET=9xK!mP2vQ8#nR4wL7@tY5zB3cF6hJ1dS
"""


class TestOutlineAuditor(unittest.TestCase):
    def test_detects_vulnerable_env_and_emits_sarif(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / ".env"
            p.write_text(VULN_ENV, encoding="utf-8")
            findings = audit_file(p)
            ids = {f.rule_id for f in findings}
            for expected in ("OUTLINE-001", "OUTLINE-002", "OUTLINE-003", "OUTLINE-004", "OUTLINE-005", "OUTLINE-006", "OUTLINE-007", "OUTLINE-008", "OUTLINE-009", "OUTLINE-010"):
                self.assertIn(expected, ids)
            sarif = to_sarif("outline-security-auditor", "1.0.0", "https://docs.getoutline.com", findings)
            self.assertEqual(sarif["version"], "2.1.0")
            self.assertEqual(len(sarif["runs"][0]["results"]), len(findings))

    def test_clean_hardened_env_passes(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / ".env"
            p.write_text(SAFE_ENV, encoding="utf-8")
            self.assertEqual(audit_file(p), [])


if __name__ == "__main__":
    unittest.main()
