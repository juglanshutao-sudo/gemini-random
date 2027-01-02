import tempfile, unittest
from pathlib import Path
from src.auditor import audit_file, to_sarif

VULN_ZULIP = """
DEBUG = True
AUTH_LDAP_BIND_PASSWORD = "hardcoded_ldap_password"
AUTH_LDAP_SERVER_URI = "ldap://ldap.corp.example:389"
AUTH_LDAP_GLOBAL_OPTIONS = {1: ldap.OPT_X_TLS_NEVER}
REMOTE_POSTGRES_SSLMODE = "disable"
CAMO_URI = ""
ALLOWED_HOSTS = ["*"]
AUTHENTICATION_BACKENDS = ("zproject.backends.DevAuthBackend",)
RATE_LIMITING = False
"""

SAFE_ZULIP = """
DEBUG = False
AUTH_LDAP_SERVER_URI = "ldaps://ldap.corp.example:636"
REMOTE_POSTGRES_SSLMODE = "verify-full"
CAMO_URI = "/external_content/"
ALLOWED_HOSTS = ["chat.corp.example"]
AUTHENTICATION_BACKENDS = ("zproject.backends.ZulipLDAPAuthBackend",)
RATE_LIMITING = True
"""


class TestZulipAuditor(unittest.TestCase):
    def test_detects_vulnerable_zulip_settings(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "settings.py"
            p.write_text(VULN_ZULIP, encoding="utf-8")
            findings = audit_file(p)
            ids = {f.rule_id for f in findings}
            for expected in ("ZULIP-001", "ZULIP-002", "ZULIP-003", "ZULIP-004", "ZULIP-005", "ZULIP-006", "ZULIP-007", "ZULIP-008", "ZULIP-010"):
                self.assertIn(expected, ids)
            sarif = to_sarif("zulip-security-auditor", "1.0.0", "https://zulip.readthedocs.io", findings)
            self.assertEqual(sarif["version"], "2.1.0")

    def test_hardened_zulip_passes(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "settings.py"
            p.write_text(SAFE_ZULIP, encoding="utf-8")
            self.assertEqual(audit_file(p), [])


if __name__ == "__main__":
    unittest.main()
