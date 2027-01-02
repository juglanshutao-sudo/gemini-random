import tempfile, unittest
from pathlib import Path
from src.cli import main
from src.rules import audit_directory
from src.engine import to_sarif

ROOT = Path(__file__).resolve().parents[1]


class TestKomgaAuditor(unittest.TestCase):
    def test_vulnerable_and_hardened(self):
        ids = {f.rule_id for f in audit_directory(ROOT / "samples/vulnerable")}
        self.assertTrue({"KOMGA-002", "KOMGA-003", "KOMGA-004", "KOMGA-005"}.issubset(ids))
        self.assertEqual(audit_directory(ROOT / "samples/hardened"), [])
        self.assertEqual(main([str(ROOT / "samples/vulnerable"), "--fail-on", "HIGH"]), 1)
        self.assertEqual(main([str(ROOT / "samples/hardened"), "--fail-on", "LOW"]), 0)

    def test_r4_redteam_regressions(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "docker-compose.yml").write_text(
                "services:\n  komga:\n    image: gotson/komga:edge\n    environment:\n      KOMGA_REMEMBERME_KEY: aaaaaaaaaaaaaaaaaaaaaaaa\n"
            )
            (p / "application.yml").write_text("komga:\n  cors:\n    allowed-origins:\n      - '*'\n")
            ids = {f.rule_id for f in audit_directory(p)}
            self.assertTrue({"KOMGA-001", "KOMGA-004", "KOMGA-005"}.issubset(ids))


if __name__ == "__main__":
    unittest.main()
