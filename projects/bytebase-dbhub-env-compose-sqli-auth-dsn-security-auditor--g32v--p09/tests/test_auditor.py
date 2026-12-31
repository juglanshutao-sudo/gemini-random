import tempfile
import unittest
from pathlib import Path
from src.auditor import audit_directory
from src.cli import main

ROOT = Path(__file__).resolve().parents[1]


class TestDBHubAuditor(unittest.TestCase):
    def test_vulnerable_and_hardened_fixtures(self):
        findings = audit_directory(ROOT / "fixtures/vulnerable")
        ids = {f.rule_id for f in findings}
        self.assertIn("DBHUB-001", ids)
        self.assertIn("DBHUB-002", ids)
        self.assertIn("DBHUB-004", ids)
        self.assertEqual(main([str(ROOT / "fixtures/vulnerable"), "--format", "sarif", "--fail-on", "critical"]), 1)
        self.assertEqual(audit_directory(ROOT / "fixtures/hardened"), [])

    def test_redteam_readonly_false_sse_missing_sslmode_toml_comments(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "docker-compose.yml").write_text(
                "services:\n  dbhub:\n    image: bytebase/dbhub:1.2.0@sha256:abcdef012345\n"
                "    command: ['--transport', 'sse', '--readonly=false']\n"
                "    environment:\n      - DBHUB_DSN=postgres://app_admin:pass@db:5432/prod\n"
            )
            (p / "dbhub.toml").write_text("# readonly = false\n")
            ids = {f.rule_id for f in audit_directory(p)}
            self.assertIn("DBHUB-001", ids)
            self.assertIn("DBHUB-002", ids)
            self.assertIn("DBHUB-003", ids)
            self.assertIn("DBHUB-004", ids)
            self.assertIn("DBHUB-006", ids)
            self.assertNotIn("DBHUB-007", ids)


if __name__ == "__main__":
    unittest.main()
