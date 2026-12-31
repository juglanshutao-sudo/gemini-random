import tempfile, unittest
from pathlib import Path
from src.cli import main
from src.rules import audit_directory

ROOT = Path(__file__).resolve().parents[1]


class TestHedgeDocAuditor(unittest.TestCase):
    def test_vulnerable_and_hardened(self):
        ids = {f.rule_id for f in audit_directory(ROOT / "samples/vulnerable")}
        self.assertTrue({"HDOC-001", "HDOC-002", "HDOC-003", "HDOC-004", "HDOC-005", "HDOC-006"}.issubset(ids))
        self.assertEqual(audit_directory(ROOT / "samples/hardened"), [])
        self.assertEqual(main([str(ROOT / "samples/vulnerable"), "--fail-on", "CRITICAL"]), 1)
        self.assertEqual(main([str(ROOT / "samples/hardened"), "--fail-on", "LOW"]), 0)

    def test_r4_floating_and_long_port(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "docker-compose.yml").write_text(
                "services:\n  hedgedoc:\n    image: quay.io/hedgedoc/hedgedoc:latest\n    ports:\n      - target: 3000\n        published: 3000\n"
            )
            ids = {f.rule_id for f in audit_directory(p)}
            self.assertTrue({"HDOC-000", "HDOC-003"}.issubset(ids))


if __name__ == "__main__":
    unittest.main()
