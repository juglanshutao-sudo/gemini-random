import tempfile, unittest
from pathlib import Path
from src.rules import audit_directory


class TestChamiloAuditor(unittest.TestCase):
    def test_samples(self):
        base = Path(__file__).resolve().parent.parent / "samples"
        vuln = {f.rule_id for f in audit_directory(str(base / "vulnerable"))}
        hard = {f.rule_id for f in audit_directory(str(base / "hardened"))}
        self.assertTrue({"CHAM-002", "CHAM-003", "CHAM-004"}.issubset(vuln))
        self.assertEqual(hard, set())

    def test_r4_app_env_nested_var_and_db_rule(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / ".env").write_text("A=${B}\nB=1\n")
            (Path(d) / "docker-compose.yml").write_text(
                "services:\n"
                "  chamilo:\n"
                "    image: chamilo/chamilo:2.0.3\n"
                "    environment:\n"
                "      APP_SECRET: K9mP2xQ7vL4nR8tY1wZ6cB3hJ0dG5sA9eU2iO7pF\n"
                "      APP_DEBUG: ${A}\n"
                "      DATABASE_URL: mysql://chamilo:@db:3306/chamilo\n"
            )
            ids = {f.rule_id for f in audit_directory(d)}
            self.assertIn("CHAM-004", ids)
            self.assertIn("CHAM-005", ids)
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "docker-compose.yml").write_text(
                "services:\n"
                "  chamilo:\n"
                "    image: chamilo/chamilo:2.0.3\n"
                "    environment:\n"
                "      APP_SECRET: K9mP2xQ7vL4nR8tY1wZ6cB3hJ0dG5sA9eU2iO7pF\n"
                "      APP_ENV: dev\n"
            )
            ids = {f.rule_id for f in audit_directory(d)}
            self.assertIn("CHAM-004", ids)


if __name__ == "__main__":
    unittest.main()
