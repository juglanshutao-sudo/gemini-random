import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from rules import _is_vuln_shopware, audit_directory

ROOT = Path(__file__).resolve().parent.parent


class TestShopwareAuditor(unittest.TestCase):
    def test_samples_and_4part_branches(self):
        self.assertGreaterEqual(len(audit_directory(ROOT / "samples" / "vulnerable")), 4)
        self.assertEqual(len(audit_directory(ROOT / "samples" / "hardened")), 0)
        self.assertTrue(_is_vuln_shopware((6, 6, 10, 14), False))
        self.assertFalse(_is_vuln_shopware((6, 6, 10, 15), False))
        self.assertTrue(_is_vuln_shopware((6, 7, 8, 0), False))
        self.assertFalse(_is_vuln_shopware((6, 7, 8, 1), False))




class TestAuditorV2Regressions(unittest.TestCase):
    def test_inline_comment_db_classification_and_sarif_schema(self):
        import tempfile
        from engine import to_sarif
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "docker-compose.yml").write_text(
                "services: # main stack\n"
                "  app-db: # database\n"
                "    image: postgres:16.4\n"
                "    environment: # creds\n"
                "      POSTGRES_PASSWORD: \"secret\" # weak\n      MYSQL_PASSWORD: \"secret\" # weak\n"
                "    ports:\n"
                "      - \"5432:5432\" # public\n",
                encoding="utf-8",
            )
            fs = audit_directory(p)
            self.assertTrue(any("DB-001" in f["rule_id"] for f in fs))
            self.assertTrue(any("DB-002" in f["rule_id"] for f in fs))
            sarif = to_sarif("shopware-auditor", fs)
            self.assertEqual(sarif["version"], "2.1.0")
            for r in sarif["runs"][0]["results"]:
                self.assertIn("ruleIndex", r)
                self.assertGreaterEqual(r["locations"][0]["physicalLocation"]["region"]["startLine"], 1)


if __name__ == "__main__":
    unittest.main()
