import tempfile
import unittest
from pathlib import Path
from src.auditor import audit_directory
from src.cli import main

ROOT = Path(__file__).resolve().parents[1]


class TestSeafileAuditor(unittest.TestCase):
    def test_vulnerable_and_hardened_fixtures(self):
        findings = audit_directory(ROOT / "fixtures/vulnerable")
        ids = {f.rule_id for f in findings}
        self.assertIn("SEAFILE-001", ids)
        self.assertIn("SEAFILE-003", ids)
        self.assertIn("SEAFILE-007", ids)
        self.assertEqual(main([str(ROOT / "fixtures/vulnerable"), "--format", "sarif", "--fail-on", "high"]), 1)
        self.assertEqual(audit_directory(ROOT / "fixtures/hardened"), [])

    def test_redteam_regressions_digest_pro_comments(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "docker-compose.yml").write_text(
                "services:\n  sf:\n    image: seafileltd/seafile-pro-mc:12.0.19@sha256:abcdef0123456789\n"
                "    ports:\n      - '${BIND_IP:-127.0.0.1}:8000:8000'\n"
                "    environment:\n      - JWT_PRIVATE_KEY=12345678901234567890123456789012\n"
                "      - SEAFILE_ADMIN_PASSWORD=StrongPass!2026#1\n"
            )
            (p / "seahub_settings.py").write_text(
                "# SERVICE_URL = 'http://commented.example.com'\n"
                "FILE_SERVER_ROOT = 'HTTP://files.example.com/seafhttp'\n"
            )
            ids = {f.rule_id for f in audit_directory(p)}
            self.assertIn("SEAFILE-001", ids)
            self.assertIn("SEAFILE-003", ids)
            self.assertIn("SEAFILE-009", ids)
            self.assertNotIn("SEAFILE-006", ids)


if __name__ == "__main__":
    unittest.main()
