import unittest
from pathlib import Path
from src.cli import main
from src.rules import audit_directory

ROOT = Path(__file__).resolve().parents[1]


class TestDokuWikiAuditor(unittest.TestCase):
    def test_vulnerable_and_hardened(self):
        ids = {f.rule_id for f in audit_directory(ROOT / "samples/vulnerable")}
        self.assertTrue({"DOKU-001", "DOKU-002", "DOKU-003", "DOKU-004", "DOKU-005", "DOKU-006"}.issubset(ids))
        self.assertEqual(audit_directory(ROOT / "samples/hardened"), [])
        self.assertEqual(main([str(ROOT / "samples/vulnerable"), "--fail-on", "CRITICAL"]), 1)
        self.assertEqual(main([str(ROOT / "samples/hardened"), "--fail-on", "LOW"]), 0)


if __name__ == "__main__":
    unittest.main()
