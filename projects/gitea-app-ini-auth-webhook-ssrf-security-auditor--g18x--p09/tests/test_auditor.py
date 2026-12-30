import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_gitea_ini


class TestGiteaAuditor(unittest.TestCase):
    def test_insecure_detected(self):
        cfg = """
[security]
INSTALL_LOCK = false
SECRET_KEY = changeme
PASSWORD_HASH_ALGO = md5
[server]
PROTOCOL = http
[session]
COOKIE_SECURE = false
[service]
DISABLE_REGISTRATION = false
[webhook]
ALLOWED_HOST_LIST = *
"""
        ids = {f["rule_id"] for f in audit_gitea_ini(cfg)}
        self.assertEqual(ids, {"GITEA-SEC-001", "GITEA-TLS-001", "GITEA-REG-001", "GITEA-SSRF-001", "GITEA-AUTH-001"})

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
[webhook]
ALLOWED_HOST_LIST = external
"""
        self.assertEqual(audit_gitea_ini(cfg), [])


if __name__ == "__main__":
    unittest.main()
