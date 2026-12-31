"""Unit tests for P08 Drupal Hardening Auditor."""
import unittest
from pathlib import Path

from src.cli import main
from src.engine import to_sarif
from src.rules import audit_directory

ROOT = Path(__file__).resolve().parent.parent


class TestDrupalAuditor(unittest.TestCase):
    def test_insecure_example(self):
        findings = audit_directory(ROOT / "examples" / "insecure")
        ids = {f.rule_id for f in findings}
        for expected in ("DRUPAL-CVE-001", "DRUPAL-NET-002", "DRUPAL-PRIV-001", "DRUPAL-INST-001", "DRUPAL-API-001", "DRUPAL-SEC-001"):
            self.assertIn(expected, ids)
        sarif = to_sarif("drupal-auditor", findings)
        self.assertEqual(sarif["version"], "2.1.0")

    def test_hardened_example(self):
        self.assertEqual(audit_directory(ROOT / "examples" / "hardened"), [])

    def test_cli_exit_codes(self):
        self.assertEqual(main([str(ROOT / "examples" / "hardened"), "--format", "json"]), 0)
        self.assertEqual(main([str(ROOT / "examples" / "insecure"), "--format", "sarif"]), 2)
        self.assertEqual(main([str(ROOT / "missing_dir")]), 1)


if __name__ == "__main__":
    unittest.main()
