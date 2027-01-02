import tempfile
import unittest
from pathlib import Path
from src.auditor import RULE_CATALOG, audit_file, to_sarif


class TestAppwriteAuditorV2(unittest.TestCase):
    def test_flags_openssl_cors_ssrf_and_compose_default(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / ".env"
            p.write_text(
                "_APP_OPENSSL_KEY_V1=your-secret-key-here\n"
                "_APP_OPTIONS_FORCE_HTTPS=${FORCE_HTTPS:-enabled}\n"
                "_APP_CORS_ORIGINS=*\n"
                "_APP_OPTIONS_ROUTER_PROTECTION=disabled\n"
                "_APP_DB_PASS=password\n"
            )
            ids = {f.rule_id for f in audit_file(p)}
            self.assertIn("APPWRITE-001", ids)
            self.assertNotIn("APPWRITE-002", ids)  # ${FORCE_HTTPS:-enabled} must NOT false-positive!
            self.assertIn("APPWRITE-005", ids)
            self.assertIn("APPWRITE-006", ids)
            self.assertIn("APPWRITE-007", ids)
            self.assertEqual(to_sarif("appwrite-security-auditor", audit_file(p), RULE_CATALOG)["version"], "2.1.0")


if __name__ == "__main__":
    unittest.main()
