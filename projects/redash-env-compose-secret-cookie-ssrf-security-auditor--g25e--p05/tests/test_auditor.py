import tempfile, unittest
from pathlib import Path
from src.auditor import audit_file, to_sarif

VULN = """
REDASH_COOKIE_SECRET=changeme
REDASH_SECRET_KEY=changeme
REDASH_ALLOW_SCRIPTS_IN_USER_INPUT=true
REDASH_ENFORCE_HTTPS=false
REDASH_ENFORCE_PRIVATE_IP_BLOCK=false
REDASH_CORS_ACCESS_CONTROL_ALLOW_ORIGIN=*
REDASH_HOST=http://bi.corp.example
"""

SAFE = """
REDASH_COOKIE_SECRET=9xK!mP2vQ8#nR4wL7@tY5zB3cF6hJ1dS0uV9aE4gK2qM7pW5
REDASH_SECRET_KEY=3a8e5c1f9b4d2a7e6c0f8b3d5a2e9c4f1b7d8a3e6c5f0b2d
REDASH_ALLOW_SCRIPTS_IN_USER_INPUT=false
REDASH_ENFORCE_HTTPS=true
REDASH_ENFORCE_PRIVATE_IP_BLOCK=true
REDASH_CORS_ACCESS_CONTROL_ALLOW_ORIGIN=https://bi.corp.example
REDASH_HOST=https://bi.corp.example
"""

class TestRedashAuditor(unittest.TestCase):
    def test_detects_vulns_and_sarif(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / ".env"
            p.write_text(VULN, encoding="utf-8")
            fs = audit_file(p)
            ids = {f.rule_id for f in fs}
            for r in ("REDASH-001", "REDASH-002", "REDASH-003", "REDASH-004", "REDASH-005", "REDASH-006", "REDASH-007", "REDASH-008"):
                self.assertIn(r, ids)
            self.assertEqual(to_sarif("redash", "1.0", "https://redash.io", fs)["version"], "2.1.0")

    def test_hardened_passes(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / ".env"
            p.write_text(SAFE, encoding="utf-8")
            self.assertEqual(audit_file(p), [])

if __name__ == "__main__":
    unittest.main()
