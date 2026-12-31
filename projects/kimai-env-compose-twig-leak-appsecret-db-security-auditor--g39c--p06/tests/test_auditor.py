import tempfile, unittest
from pathlib import Path
from src.rules import audit_directory


class TestKimaiAuditor(unittest.TestCase):
    def test_samples(self):
        base = Path(__file__).resolve().parent.parent / "samples"
        vuln = {f.rule_id for f in audit_directory(str(base / "vulnerable"))}
        hard = {f.rule_id for f in audit_directory(str(base / "hardened"))}
        self.assertTrue({"KIMAI-002", "KIMAI-003", "KIMAI-004"}.issubset(vuln))
        self.assertEqual(hard, set())

    def test_r4_empty_omitted_urlencoded_and_sqlite(self):
        for dsn, expect_hit in [
            ("mysql://kimai:@db:3306/kimai", True),
            ("mysql://kimai@db:3306/kimai", True),
            ("mysql://kimai:pass%20word%21%40@db:3306/kimai", True),
            ("sqlite:///%kernel.project_dir%/var/data/kimai.sqlite", False),
        ]:
            with tempfile.TemporaryDirectory() as d:
                (Path(d) / "docker-compose.yml").write_text(
                    "services:\n"
                    "  kimai:\n"
                    "    image: kimai/kimai2:2.56.0\n"
                    "    environment:\n"
                    "      APP_SECRET: K9mP2xQ7vL4nR8tY1wZ6cB3hJ0dG5sA9eU2iO7pF\n"
                    f"      DATABASE_URL: {dsn}\n"
                )
                ids = {f.rule_id for f in audit_directory(d)}
                if expect_hit:
                    self.assertIn("KIMAI-004", ids, msg=dsn)
                else:
                    self.assertNotIn("KIMAI-004", ids, msg=dsn)


if __name__ == "__main__":
    unittest.main()
