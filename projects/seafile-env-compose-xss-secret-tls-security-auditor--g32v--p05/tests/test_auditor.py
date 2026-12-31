import unittest
from pathlib import Path
from src.auditor import audit_directory
from src.cli import main

ROOT = Path(__file__).resolve().parents[1]


class TestSeafileAuditor(unittest.TestCase):
    def test_vulnerable_fixture_flags_cve_and_secrets(self):
        findings = audit_directory(ROOT / "fixtures/vulnerable")
        ids = {f.rule_id for f in findings}
        self.assertIn("SEAFILE-001", ids)
        self.assertIn("SEAFILE-003", ids)
        self.assertIn("SEAFILE-007", ids)
        self.assertEqual(main([str(ROOT / "fixtures/vulnerable"), "--format", "sarif", "--fail-on", "high"]), 1)

    def test_hardened_fixture_clean(self):
        findings = audit_directory(ROOT / "fixtures/hardened")
        self.assertEqual(findings, [])
        self.assertEqual(main([str(ROOT / "fixtures/hardened"), "--fail-on", "low"]), 0)


if __name__ == "__main__":
    unittest.main()
