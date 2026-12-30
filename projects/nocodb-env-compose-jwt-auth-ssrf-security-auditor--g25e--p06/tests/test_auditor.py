import tempfile, unittest
from pathlib import Path
from src.auditor import audit_file

VULN = """
NC_AUTH_JWT_SECRET=changeme
NC_PUBLIC_URL=http://db.corp.example
NC_ALLOW_LOCAL_HOOKS=true
NC_SMTP_IGNORE_TLS=true
NODE_TLS_REJECT_UNAUTHORIZED=0
NC_DB=pg://db:5432?u=a&p=b&d=nc&sslmode=disable
"""

SAFE = """
NC_AUTH_JWT_SECRET=9xK!mP2vQ8#nR4wL7@tY5zB3cF6hJ1dS0uV9aE4gK2qM7pW5
NC_PUBLIC_URL=https://db.corp.example
NC_ALLOW_LOCAL_HOOKS=false
NC_DISABLE_TELE=true
NC_SMTP_IGNORE_TLS=false
NC_DB=pg://db:5432?u=a&p=b&d=nc&sslmode=verify-full
"""

class TestNocoDBAuditor(unittest.TestCase):
    def test_vulns_and_safe(self):
        with tempfile.TemporaryDirectory() as td:
            pv = Path(td) / "vuln.env"; pv.write_text(VULN, encoding="utf-8")
            ids = {f.rule_id for f in audit_file(pv)}
            for r in ("NOCODB-001", "NOCODB-002", "NOCODB-003", "NOCODB-006", "NOCODB-007", "NOCODB-008"):
                self.assertIn(r, ids)
            ps = Path(td) / "safe.env"; ps.write_text(SAFE, encoding="utf-8")
            self.assertEqual(audit_file(ps), [])

if __name__ == "__main__":
    unittest.main()
