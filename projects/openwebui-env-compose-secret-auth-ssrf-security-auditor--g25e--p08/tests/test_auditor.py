import tempfile
import unittest
from pathlib import Path
from src.auditor import RULE_CATALOG, audit_file, to_sarif


class TestOpenWebUIAuditorV2(unittest.TestCase):
    def test_detects_auth_cors_implicit_signup_and_ssrf(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / ".env"
            p.write_text(
                "WEBUI_SECRET_KEY=supersecretkey123\n"
                "WEBUI_AUTH=${AUTH:-false}\n"
                "CORS_ALLOW_ORIGIN=http://ai.example.com\n"
                "DEFAULT_USER_ROLE=admin\n"
                "ENABLE_RAG_WEB_LOADER_SSL_VERIFICATION=false\n"
                "WEBUI_SESSION_COOKIE_SECURE=false\n"
            )
            ids = {f.rule_id for f in audit_file(p)}
            self.assertTrue({"OPENWEBUI-001", "OPENWEBUI-002", "OPENWEBUI-003", "OPENWEBUI-004", "OPENWEBUI-005", "OPENWEBUI-006"}.issubset(ids))
            self.assertEqual(to_sarif("openwebui-security-auditor", audit_file(p), RULE_CATALOG)["version"], "2.1.0")


if __name__ == "__main__":
    unittest.main()
