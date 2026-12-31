import unittest
from pathlib import Path
from src.auditor import audit_directory
from src.cli import main

ROOT = Path(__file__).resolve().parents[1]


class TestAutheliaAuditor(unittest.TestCase):
    def test_vulnerable_fixture(self):
        findings = audit_directory(ROOT / "fixtures/vulnerable")
        ids = {f.rule_id for f in findings}
        self.assertIn("AUTHELIA-001", ids)
        self.assertIn("AUTHELIA-003", ids)
        self.assertIn("AUTHELIA-008", ids)
        self.assertEqual(main([str(ROOT / "fixtures/vulnerable"), "--format", "sarif", "--fail-on", "high"]), 1)

    def test_hardened_fixture(self):
        self.assertEqual(audit_directory(ROOT / "fixtures/hardened"), [])


if __name__ == "__main__":
    unittest.main()
