import tempfile, unittest
from pathlib import Path
from src.rules import audit_directory


class TestLibreNMSAuditor(unittest.TestCase):
    def test_samples(self):
        base = Path(__file__).resolve().parent.parent / "samples"
        vuln = {f.rule_id for f in audit_directory(str(base / "vulnerable"))}
        hard = {f.rule_id for f in audit_directory(str(base / "hardened"))}
        self.assertTrue({"LNMS-002", "LNMS-003", "LNMS-004"}.issubset(vuln))
        self.assertEqual(hard, set())

    def test_r4_regressions(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "docker-compose.yml"
            # Unresolved *_FILE + embedded placeholder + non-base64 APP_KEY
            p.write_text(
                "services:\n"
                "  librenms:\n"
                "    image: librenms/librenms:26.8.0\n"
                "    environment:\n"
                "      APP_KEY: 9fK2mP7xQ4vL8nR1tY6wZ3cB5hJ0dG2sA8eU4iO6\n"
                "      APP_KEY_FILE: ${UNSET_APP_KEY_FILE}\n"
                "      DB_PASSWORD: prefix-${UNSET_DB_PW}\n"
                "      DB_PASSWORD_FILE: /dev/null\n"
            )
            ids = {f.rule_id for f in audit_directory(d)}
            self.assertIn("LNMS-003", ids)
            self.assertIn("LNMS-004", ids)


if __name__ == "__main__":
    unittest.main()
