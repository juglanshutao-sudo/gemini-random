import tempfile, unittest
from pathlib import Path
from src.auditor import audit_file

VULN = """
_APP_OPENSSL_KEY_V1=your-secret-key
_APP_ENV=development
_APP_OPTIONS_FORCE_HTTPS=disabled
_APP_OPTIONS_ABUSE=disabled
_APP_DB_PASS=password
_APP_DB_ROOT_PASS=rootsecretpassword
_APP_OPTIONS_CONSOLE_SIGNUP=enabled
"""

SAFE = """
_APP_OPENSSL_KEY_V1=9xK!mP2vQ8#nR4wL7@tY5zB3cF6hJ1dS0uV9aE4gK2qM7pW5
_APP_ENV=production
_APP_OPTIONS_FORCE_HTTPS=enabled
_APP_OPTIONS_ABUSE=enabled
_APP_DB_PASS=K9!pX4vQ7#rT2wL8@nZ5cB1yF6hJ3dS
_APP_DB_ROOT_PASS=M2@qW8eR5#tY1uI4$oP7aS3dF6gH9jK
_APP_CONSOLE_WHITELIST_EMAILS=admin@corp.example
"""

class TestAppwriteAuditor(unittest.TestCase):
    def test_vulns_and_safe(self):
        with tempfile.TemporaryDirectory() as td:
            pv = Path(td) / "vuln.env"; pv.write_text(VULN, encoding="utf-8")
            ids = {f.rule_id for f in audit_file(pv)}
            for r in ("APPWRITE-001", "APPWRITE-002", "APPWRITE-003", "APPWRITE-004", "APPWRITE-006", "APPWRITE-007", "APPWRITE-008"):
                self.assertIn(r, ids)
            ps = Path(td) / "safe.env"; ps.write_text(SAFE, encoding="utf-8")
            self.assertEqual(audit_file(ps), [])

if __name__ == "__main__":
    unittest.main()
