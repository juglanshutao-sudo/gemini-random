import unittest
from pathlib import Path
from src.cli import main
from src.rules import audit_directory

ROOT = Path(__file__).resolve().parents[1]


class TestFreshRSSAuditor(unittest.TestCase):
    def test_vulnerable_and_hardened(self):
        ids = {f.rule_id for f in audit_directory(ROOT / "samples/vulnerable")}
        self.assertTrue({"FRSS-001", "FRSS-002", "FRSS-003", "FRSS-004", "FRSS-005"}.issubset(ids))
        self.assertEqual(audit_directory(ROOT / "samples/hardened"), [])
        self.assertEqual(main([str(ROOT / "samples/vulnerable"), "--fail-on", "CRITICAL"]), 1)
        self.assertEqual(main([str(ROOT / "samples/hardened"), "--fail-on", "LOW"]), 0)


if __name__ == "__main__":
    unittest.main()
