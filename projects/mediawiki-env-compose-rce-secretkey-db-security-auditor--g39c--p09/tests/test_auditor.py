import tempfile, unittest
from pathlib import Path
from src.rules import audit_directory


class TestMediaWikiAuditor(unittest.TestCase):
    def test_samples(self):
        base = Path(__file__).resolve().parent.parent / "samples"
        vuln = {f.rule_id for f in audit_directory(str(base / "vulnerable"))}
        hard = {f.rule_id for f in audit_directory(str(base / "hardened"))}
        self.assertTrue({"MW-002", "MW-003", "MW-004"}.issubset(vuln))
        self.assertEqual(hard, set())

    def test_r4_custom_image_sqlite_and_digest(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "docker-compose.yml").write_text(
                "services:\n"
                "  mediawiki:\n"
                "    image: myorg/mediawiki-db-patch:1.46.4\n"
                "    ports:\n"
                "      - 8080:80\n"
                "    environment:\n"
                "      MW_SECRET_KEY: weak\n"
                "      MEDIAWIKI_DB_PASSWORD: weak\n"
            )
            ids = {f.rule_id for f in audit_directory(d)}
            self.assertTrue({"MW-002", "MW-003", "MW-004", "MW-005"}.issubset(ids))
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "docker-compose.yml").write_text(
                "services:\n"
                "  mediawiki:\n"
                "    image: mediawiki@sha256:" + "a" * 64 + "\n"
                "    environment:\n"
                "      MW_SECRET_KEY: K9mP2xQ7vL4nR8tY1wZ6cB3hJ0dG5sA9eU2iO7pF\n"
                "      MEDIAWIKI_DB_TYPE: sqlite\n"
            )
            ids = {f.rule_id for f in audit_directory(d)}
            self.assertEqual(ids, set())


if __name__ == "__main__":
    unittest.main()
