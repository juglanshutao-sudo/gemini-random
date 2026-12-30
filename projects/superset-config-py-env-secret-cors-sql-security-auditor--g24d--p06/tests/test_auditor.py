import tempfile, unittest
from pathlib import Path
from src.auditor import audit_file, to_sarif

VULN_PY = """
SECRET_KEY = "thisISaSECRET_1234"
TALISMAN_ENABLED = False
WTF_CSRF_ENABLED = False
CORS_OPTIONS = {"supports_credentials": True, "origins": ["*"]}
HTML_SANITIZATION = False
SESSION_COOKIE_SECURE = False
SESSION_COOKIE_HTTPONLY = False
PUBLIC_ROLE_LIKE = "Gamma"
FEATURE_FLAGS = {"ENABLE_TEMPLATE_PROCESSING": True}
SQLALCHEMY_DATABASE_URI = "postgresql://superset:superset@db:5432/superset"
DEBUG = True
"""

SAFE_PY = """
SECRET_KEY = "k9P!mX4vQ7#rT2wL8@nZ5cB1yF6hJ3dS0uV9aE4gK2qM7pW5"
TALISMAN_ENABLED = True
WTF_CSRF_ENABLED = True
CORS_OPTIONS = {"supports_credentials": True, "origins": ["https://bi.corp.example"]}
HTML_SANITIZATION = True
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
FEATURE_FLAGS = {"ENABLE_TEMPLATE_PROCESSING": False}
SQLALCHEMY_DATABASE_URI = "postgresql://svc_bi:StrongPass99!@db.internal:5432/superset?sslmode=verify-full"
DEBUG = False
"""


class TestSupersetAuditor(unittest.TestCase):
    def test_detects_known_cve_and_misconfigs(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "superset_config.py"
            p.write_text(VULN_PY, encoding="utf-8")
            findings = audit_file(p)
            ids = {f.rule_id for f in findings}
            for expected in ("SUPERSET-001", "SUPERSET-002", "SUPERSET-003", "SUPERSET-004", "SUPERSET-005", "SUPERSET-006", "SUPERSET-007", "SUPERSET-008", "SUPERSET-009", "SUPERSET-011", "SUPERSET-012"):
                self.assertIn(expected, ids)
            sarif = to_sarif("superset-security-auditor", "1.0.0", "https://superset.apache.org/admin-docs/security/", findings)
            self.assertEqual(sarif["version"], "2.1.0")

    def test_hardened_config_passes(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "superset_config.py"
            p.write_text(SAFE_PY, encoding="utf-8")
            self.assertEqual(audit_file(p), [])


if __name__ == "__main__":
    unittest.main()
