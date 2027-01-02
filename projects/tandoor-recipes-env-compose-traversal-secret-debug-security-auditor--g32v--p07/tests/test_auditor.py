import tempfile
import unittest
from pathlib import Path
from src.auditor import audit_directory
from src.cli import main

ROOT = Path(__file__).resolve().parents[1]


class TestTandoorAuditor(unittest.TestCase):
    def test_vulnerable_and_hardened_fixtures(self):
        findings = audit_directory(ROOT / "fixtures/vulnerable")
        ids = {f.rule_id for f in findings}
        self.assertIn("TANDOOR-001", ids)
        self.assertIn("TANDOOR-002", ids)
        self.assertIn("TANDOOR-004", ids)
        self.assertEqual(main([str(ROOT / "fixtures/vulnerable"), "--format", "sarif", "--fail-on", "critical"]), 1)
        self.assertEqual(audit_directory(ROOT / "fixtures/hardened"), [])

    def test_redteam_wildcard_subdomain_digest_and_secret_files(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "docker-compose.yml").write_text(
                "services:\n  web:\n    image: vabene1111/recipes:2.7.3@sha256:abcdef012345\n"
                "    environment:\n      - ALLOWED_HOSTS=*.example.com\n"
                "      - SECRET_KEY_FILE=/run/secrets/sk\n      - POSTGRES_PASSWORD_FILE=/run/secrets/pg\n"
            )
            ids = {f.rule_id for f in audit_directory(p)}
            self.assertIn("TANDOOR-001", ids)
            self.assertIn("TANDOOR-004", ids)
            self.assertNotIn("TANDOOR-003", ids)
            self.assertNotIn("TANDOOR-005", ids)


if __name__ == "__main__":
    unittest.main()
