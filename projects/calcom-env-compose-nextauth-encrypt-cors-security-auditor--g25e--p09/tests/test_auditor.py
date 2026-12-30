import tempfile
import unittest
from pathlib import Path
from src.auditor import RULE_CATALOG, audit_file, to_sarif


class TestCalcomAuditorV2(unittest.TestCase):
    def test_detects_nextauth_enc_tls_cors_csp_and_db(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / ".env"
            p.write_text(
                "NEXTAUTH_SECRET=short_secret\n"
                "CALENDSO_ENCRYPTION_KEY=1234567890abcdef\n"
                "NODE_TLS_REJECT_UNAUTHORIZED=${TLS:-0}\n"
                "NEXTAUTH_URL=http://cal.example.com\n"
                "ALLOWED_ORIGINS=*\n"
                "CSP_POLICY=\"default-src 'self' 'unsafe-eval'\"\n"
                "DATABASE_URL=postgresql://db/cal?sslmode=disable\n"
            )
            ids = {f.rule_id for f in audit_file(p)}
            self.assertTrue({"CALCOM-001", "CALCOM-002", "CALCOM-003", "CALCOM-004", "CALCOM-005", "CALCOM-006", "CALCOM-007"}.issubset(ids))
            self.assertEqual(to_sarif("calcom-security-auditor", audit_file(p), RULE_CATALOG)["version"], "2.1.0")


if __name__ == "__main__":
    unittest.main()
