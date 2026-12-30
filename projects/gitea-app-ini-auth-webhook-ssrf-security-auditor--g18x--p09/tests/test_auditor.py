import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_gitea_ini, to_sarif


class TestGiteaAuditorV2(unittest.TestCase):
    def test_red_team_missing_security_cidr_and_quotes(self):
        cfg = """
[server]
PROTOCOL = "http"
[session]
COOKIE_SECURE = "false"
[service]
DISABLE_REGISTRATION = true
REQUIRE_SIGNIN_VIEW = false
[webhook]
ALLOWED_HOST_LIST = 127.0.0.0/8,169.254.169.254/32
ALLOW_LOCALNETWORKS = true
"""
        ids = {f["rule_id"] for f in audit_gitea_ini(cfg)}
        self.assertEqual(ids, {"GITEA-SEC-001", "GITEA-TLS-001", "GITEA-AUTH-001", "GITEA-SSRF-001"})
        self.assertEqual(to_sarif(audit_gitea_ini(cfg), "app.ini")["version"], "2.1.0")

    def test_hardened_clean(self):
        cfg = """
[security]
INSTALL_LOCK = true
SECRET_KEY = 9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d
PASSWORD_HASH_ALGO = argon2
[server]
PROTOCOL = https
[session]
COOKIE_SECURE = true
[service]
DISABLE_REGISTRATION = true
REQUIRE_SIGNIN_VIEW = true
[webhook]
ALLOWED_HOST_LIST = external
"""
        self.assertEqual(audit_gitea_ini(cfg), [])


if __name__ == "__main__":
    unittest.main()
