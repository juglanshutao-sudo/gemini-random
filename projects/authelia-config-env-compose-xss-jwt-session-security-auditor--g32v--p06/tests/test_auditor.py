import tempfile
import unittest
from pathlib import Path
from src.auditor import audit_directory
from src.cli import main

ROOT = Path(__file__).resolve().parents[1]


class TestAutheliaAuditor(unittest.TestCase):
    def test_vulnerable_and_hardened_fixtures(self):
        findings = audit_directory(ROOT / "fixtures/vulnerable")
        ids = {f.rule_id for f in findings}
        self.assertIn("AUTHELIA-001", ids)
        self.assertIn("AUTHELIA-003", ids)
        self.assertIn("AUTHELIA-008", ids)
        self.assertEqual(main([str(ROOT / "fixtures/vulnerable"), "--format", "sarif", "--fail-on", "high"]), 1)
        self.assertEqual(audit_directory(ROOT / "fixtures/hardened"), [])

    def test_redteam_file_secrets_and_yaml_extension(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "docker-compose.yml").write_text(
                "services:\n  authelia: # main\n    image: authelia/authelia:4.39.16\n"
                "    environment:\n"
                "      - AUTHELIA_IDENTITY_VALIDATION_RESET_PASSWORD_JWT_SECRET_FILE=/run/secrets/jwt\n"
                "      - AUTHELIA_SESSION_SECRET_FILE=/run/secrets/sess\n"
                "      - AUTHELIA_STORAGE_ENCRYPTION_KEY_FILE=/run/secrets/enc\n"
            )
            (p / "configuration.yaml").write_text("access_control:\n  default_policy: bypass\n")
            findings = audit_directory(p)
            ids = {f.rule_id for f in findings}
            self.assertEqual(ids, {"AUTHELIA-008"})
            self.assertEqual(findings[0].line, 2)


if __name__ == "__main__":
    unittest.main()
