import tempfile
import unittest
from pathlib import Path
from src.rules import audit_directory


class TestPhpBBAuditor(unittest.TestCase):
    def test_samples(self):
        root = Path(__file__).resolve().parents[1]
        self.assertGreaterEqual(len(audit_directory(root / "samples/vulnerable")), 4)
        self.assertEqual(len(audit_directory(root / "samples/hardened")), 0)

    def test_sqlite_exemption_and_bypass_guard(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            # Genuine SQLite -> no PHPBB-003
            (p / "docker-compose.yml").write_text(
                "services:\n  phpbb:\n    image: bitnami/phpbb:3.3.11\n"
                "    environment:\n      PHPBB_DATABASE_TYPE: sqlite3\n      PHPBB_COOKIE_SECURE: 'true'\n",
                encoding="utf-8",
            )
            self.assertEqual(len(audit_directory(p)), 0)

            # Bypass attempt: sqlite3 + remote host + weak pw -> must flag PHPBB-003
            (p / "docker-compose.yml").write_text(
                "services:\n  phpbb:\n    image: bitnami/phpbb:3.3.11\n"
                "    environment:\n      PHPBB_DATABASE_TYPE: sqlite3\n      PHPBB_DATABASE_HOST: mariadb\n"
                "      PHPBB_DATABASE_PASSWORD: admin\n      PHPBB_COOKIE_SECURE: 'true'\n",
                encoding="utf-8",
            )
            self.assertIn("PHPBB-003", {x["rule_id"] for x in audit_directory(p)})


if __name__ == "__main__":
    unittest.main()
