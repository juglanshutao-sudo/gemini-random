import tempfile, unittest
from pathlib import Path
from src.rules import audit_directory


class TestMyBBAuditor(unittest.TestCase):
    def test_samples(self):
        base = Path(__file__).resolve().parent.parent / "samples"
        vuln = {f.rule_id for f in audit_directory(str(base / "vulnerable"))}
        hard = {f.rule_id for f in audit_directory(str(base / "hardened"))}
        self.assertTrue({"MYBB-002", "MYBB-003", "MYBB-004"}.issubset(vuln))
        self.assertEqual(hard, set())

    def test_r4_cookie_allowlist_and_sqlite(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "docker-compose.yml").write_text(
                "services:\n"
                "  mybb:\n"
                "    image: mybb/mybb:1.8.40\n"
                "    environment:\n"
                "      MYBB_DB_TYPE: sqlite\n"
                "      MYBB_COOKIE_SECURE: disabled\n"
            )
            ids = {f.rule_id for f in audit_directory(d)}
            self.assertNotIn("MYBB-003", ids)
            self.assertIn("MYBB-004", ids)


if __name__ == "__main__":
    unittest.main()
