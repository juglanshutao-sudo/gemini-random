import tempfile, unittest
from pathlib import Path
from src.auditor import audit_file

VULN = """
WEBUI_SECRET_KEY=t0p-s3cr3t
WEBUI_AUTH=false
CORS_ALLOW_ORIGIN=*
ENABLE_SIGNUP=true
DEFAULT_USER_ROLE=admin
ENABLE_DIRECT_CONNECTIONS=true
WEBUI_SESSION_COOKIE_SECURE=false
WEBUI_URL=http://ai.corp.example
ENABLE_CODE_EXECUTION=true
CODE_EXECUTION_ENGINE=jupyter
"""

SAFE = """
WEBUI_SECRET_KEY=9xK!mP2vQ8#nR4wL7@tY5zB3cF6hJ1dS0uV9aE4gK2qM7pW5
WEBUI_AUTH=true
CORS_ALLOW_ORIGIN=https://ai.corp.example
ENABLE_SIGNUP=false
DEFAULT_USER_ROLE=pending
ENABLE_DIRECT_CONNECTIONS=false
WEBUI_SESSION_COOKIE_SECURE=true
WEBUI_URL=https://ai.corp.example
"""

class TestOpenWebUIAuditor(unittest.TestCase):
    def test_vulns_and_safe(self):
        with tempfile.TemporaryDirectory() as td:
            pv = Path(td) / "vuln.env"; pv.write_text(VULN, encoding="utf-8")
            ids = {f.rule_id for f in audit_file(pv)}
            for r in ("OPENWEBUI-001", "OPENWEBUI-002", "OPENWEBUI-003", "OPENWEBUI-004", "OPENWEBUI-005", "OPENWEBUI-007", "OPENWEBUI-008", "OPENWEBUI-009"):
                self.assertIn(r, ids)
            ps = Path(td) / "safe.env"; ps.write_text(SAFE, encoding="utf-8")
            self.assertEqual(audit_file(ps), [])

if __name__ == "__main__":
    unittest.main()
