import tempfile, unittest
from pathlib import Path
from src.auditor import audit_file, to_sarif

VULN_BS = """
APP_KEY=SomeRandomStringWith32Characters
APP_DEBUG=true
ALLOW_UNTRUSTED_SERVER_FETCHING=true
ALLOW_CONTENT_SCRIPTS=true
APP_CONTENT_FILTERING=none
APP_URL=http://docs.corp.example
SESSION_SECURE_COOKIE=false
ALLOW_WKHTMLTOPDF=true
DB_PASS=password
LDAP_TLS_INSECURE=true
"""

SAFE_BS = """
APP_KEY=base64:9xK2mP8vQ4nR7wL1tY5zB3cF6hJ0dS8uV2aE9gK4qM1=
APP_DEBUG=false
ALLOW_UNTRUSTED_SERVER_FETCHING=false
APP_CONTENT_FILTERING=js,form,iframe
APP_URL=https://docs.corp.example
SESSION_SECURE_COOKIE=true
DB_PASS=K9!pX4vQ7#rT2wL8@nZ5cB1yF6hJ3dS
LDAP_TLS_INSECURE=false
"""


class TestBookStackAuditor(unittest.TestCase):
    def test_detects_vulnerable_bookstack_env(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / ".env"
            p.write_text(VULN_BS, encoding="utf-8")
            findings = audit_file(p)
            ids = {f.rule_id for f in findings}
            for expected in ("BOOKSTACK-001", "BOOKSTACK-002", "BOOKSTACK-003", "BOOKSTACK-004", "BOOKSTACK-005", "BOOKSTACK-006", "BOOKSTACK-007", "BOOKSTACK-008", "BOOKSTACK-009", "BOOKSTACK-010"):
                self.assertIn(expected, ids)
            sarif = to_sarif("bookstack-security-auditor", "1.0.0", "https://www.bookstackapp.com/docs/admin/security/", findings)
            self.assertEqual(sarif["version"], "2.1.0")

    def test_hardened_bookstack_passes(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / ".env"
            p.write_text(SAFE_BS, encoding="utf-8")
            self.assertEqual(audit_file(p), [])


if __name__ == "__main__":
    unittest.main()
