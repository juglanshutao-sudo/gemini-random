import pathlib
import tempfile
import unittest
from src.auditor import audit_plausible


class TestPlausibleAuditor(unittest.TestCase):
    def test_detects_plausible_issues(self):
        with tempfile.TemporaryDirectory() as td:
            env = pathlib.Path(td) / ".env"
            cmp = pathlib.Path(td) / "docker-compose.yml"
            env.write_text("SECRET_KEY_BASE=short\nTOTP_VAULT_KEY=weak\nBASE_URL=http://analytics.example.com\nDISABLE_REGISTRATION=false\n", encoding="utf-8")
            cmp.write_text(
                "services:\n"
                "  plausible:\n"
                "    image: ghcr.io/plausible/community-edition:v3.2.1\n"
                "  plausible_events_db:\n"
                "    image: clickhouse/clickhouse-server:24.3\n"
                "    ports:\n"
                "      - '8123:8123'\n",
                encoding="utf-8",
            )
            ids = {f.rule_id for f in audit_plausible(env, cmp)}
            self.assertTrue({"PLAUS-001", "PLAUS-002", "PLAUS-003", "PLAUS-004", "PLAUS-005", "PLAUS-006"}.issubset(ids))

    def test_hardened_plausible_clean(self):
        with tempfile.TemporaryDirectory() as td:
            env = pathlib.Path(td) / ".env"
            cmp = pathlib.Path(td) / "docker-compose.yml"
            env.write_text(
                "SECRET_KEY_BASE=a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8s9T0u1V2w3X4y5Z6a7B8c9D0e1F2\n"
                "TOTP_VAULT_KEY=K9xP2mQ7vL4nR8wT1yB6cF3hJ5dG0sA9zE2uN7kM4qW=\n"
                "BASE_URL=https://analytics.example.com\n"
                "DISABLE_REGISTRATION=invite_only\n",
                encoding="utf-8",
            )
            cmp.write_text(
                "services:\n"
                "  plausible:\n"
                "    image: ghcr.io/plausible/community-edition:v3.2.2\n",
                encoding="utf-8",
            )
            self.assertEqual(audit_plausible(env, cmp), [])


if __name__ == "__main__":
    unittest.main()
