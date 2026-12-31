import unittest
from pathlib import Path
from src.auditor import audit_directory
from src.cli import main

ROOT = Path(__file__).resolve().parents[1]


class TestCalibreWebAuditor(unittest.TestCase):
    def test_vulnerable_and_hardened(self):
        ids = {f.rule_id for f in audit_directory(ROOT / "fixtures/vulnerable")}
        self.assertTrue({"CW-001", "CW-002", "CW-003", "CW-004", "CW-005", "CW-006"}.issubset(ids))
        self.assertEqual(main([str(ROOT / "fixtures/vulnerable"), "--format", "sarif", "--fail-on", "high"]), 1)
        self.assertEqual(audit_directory(ROOT / "fixtures/hardened"), [])


if __name__ == "__main__":
    unittest.main()
