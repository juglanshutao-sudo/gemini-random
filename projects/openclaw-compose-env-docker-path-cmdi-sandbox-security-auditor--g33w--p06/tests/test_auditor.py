import unittest
from pathlib import Path
from src.auditor import audit_directory
from src.cli import main

ROOT = Path(__file__).resolve().parents[1]


class TestOpenClawAuditor(unittest.TestCase):
    def test_vulnerable_and_hardened(self):
        ids = {f.rule_id for f in audit_directory(ROOT / "fixtures/vulnerable")}
        self.assertTrue({"OCLAW-001", "OCLAW-002", "OCLAW-003", "OCLAW-004", "OCLAW-005", "OCLAW-006"}.issubset(ids))
        self.assertEqual(main([str(ROOT / "fixtures/vulnerable"), "--format", "sarif", "--fail-on", "high"]), 1)
        self.assertEqual(audit_directory(ROOT / "fixtures/hardened"), [])


if __name__ == "__main__":
    unittest.main()
