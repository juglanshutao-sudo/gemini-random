import tempfile
import unittest
from pathlib import Path
from src.auditor import RULE_CATALOG, audit_file, to_sarif


class TestNocoDBAuditorV2(unittest.TestCase):
    def test_flags_weak_jwt_cors_attachment_and_db_tls(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / ".env"
            p.write_text(
                "NC_AUTH_JWT_SECRET=your-secret-key-here\n"
                "NC_PUBLIC_URL=http://db.example.com\n"
                "NC_CORS_ORIGIN=*\n"
                "NC_JWT_EXPIRES_IN=604800\n"
                "NC_ATTACHMENT_ACCESS_CONTROL_ENABLED=false\n"
                "NC_DB=pg://db:5432/noco?sslmode=prefer\n"
            )
            ids = {f.rule_id for f in audit_file(p)}
            self.assertTrue({"NOCODB-001", "NOCODB-002", "NOCODB-003", "NOCODB-004", "NOCODB-005", "NOCODB-007"}.issubset(ids))
            sarif = to_sarif("nocodb-security-auditor", audit_file(p), RULE_CATALOG)
            self.assertEqual(sarif["version"], "2.1.0")


if __name__ == "__main__":
    unittest.main()
