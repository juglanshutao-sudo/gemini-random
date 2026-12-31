import unittest
from pathlib import Path
from src.auditor import audit_directory
from src.cli import main

ROOT = Path(__file__).resolve().parents[1]


class TestBlueprintUEAuditor(unittest.TestCase):
    def test_vulnerable_and_hardened(self):
        ids = {f.rule_id for f in audit_directory(ROOT / "fixtures/vulnerable")}
        self.assertTrue({"BUE-001", "BUE-002", "BUE-003", "BUE-004", "BUE-005"}.issubset(ids))
        self.assertEqual(main([str(ROOT / "fixtures/vulnerable"), "--format", "sarif", "--fail-on", "critical"]), 1)
        self.assertEqual(audit_directory(ROOT / "fixtures/hardened"), [])


if __name__ == "__main__":
    unittest.main()
