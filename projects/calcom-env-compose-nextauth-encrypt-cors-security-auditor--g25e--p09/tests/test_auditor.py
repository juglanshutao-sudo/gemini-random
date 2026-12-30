import tempfile, unittest
from pathlib import Path
from src.auditor import audit_file

VULN = """
NEXTAUTH_SECRET=changeme
CALENDSO_ENCRYPTION_KEY=changeme
NEXT_PUBLIC_WEBAPP_URL=http://cal.corp.example
NODE_TLS_REJECT_UNAUTHORIZED=0
CSP_POLICY=disabled
DATABASE_URL=postgresql://u:p@db:5432/cal?sslmode=disable
CRON_API_KEY=123456
"""

SAFE = """
NEXTAUTH_SECRET=9xK!mP2vQ8#nR4wL7@tY5zB3cF6hJ1dS0uV9aE4gK2qM7pW5
CALENDSO_ENCRYPTION_KEY=3a8e5c1f9b4d2a7e6c0f8b3d5a2e9c4f1b7d8a3e
NEXT_PUBLIC_WEBAPP_URL=https://cal.corp.example
CSP_POLICY=strict
DATABASE_URL=postgresql://u:p@db:5432/cal?sslmode=verify-full
CRON_API_KEY=M2@qW8eR5#tY1uI4$oP7aS3dF6gH9jK2
"""

class TestCalcomAuditor(unittest.TestCase):
    def test_vulns_and_safe(self):
        with tempfile.TemporaryDirectory() as td:
            pv = Path(td) / "vuln.env"; pv.write_text(VULN, encoding="utf-8")
            ids = {f.rule_id for f in audit_file(pv)}
            for r in ("CALCOM-001", "CALCOM-002", "CALCOM-003", "CALCOM-004", "CALCOM-005", "CALCOM-006", "CALCOM-007", "CALCOM-008"):
                self.assertIn(r, ids)
            ps = Path(td) / "safe.env"; ps.write_text(SAFE, encoding="utf-8")
            self.assertEqual(audit_file(ps), [])

if __name__ == "__main__":
    unittest.main()
