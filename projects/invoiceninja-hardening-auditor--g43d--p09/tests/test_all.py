import unittest
import json
from pathlib import Path
from src.rules import audit_directory
from src.engine import to_sarif, should_fail

ROOT = Path(__file__).resolve().parent.parent


class TestInvoiceNinjaAuditor(unittest.TestCase):
    def test_vulnerable_sample(self):
        findings = audit_directory(ROOT / "samples" / "vulnerable")
        rule_ids = {f.rule_id for f in findings}
        self.assertIn("IN-CVE-2026-82030", rule_ids)
        self.assertGreaterEqual(len(findings), 4)
        self.assertTrue(should_fail(findings, "HIGH"))
        sarif = to_sarif("invoiceninja-auditor", findings)
        self.assertEqual(sarif["version"], "2.1.0")
        self.assertEqual(len(sarif["runs"][0]["results"]), len(findings))
        self.assertGreater(len(sarif["runs"][0]["tool"]["driver"]["rules"]), 0)

    def test_hardened_sample(self):
        findings = audit_directory(ROOT / "samples" / "hardened")
        self.assertEqual(findings, [], f"Unexpected findings on hardened sample: {findings}")
        self.assertFalse(should_fail(findings, "LOW"))


if __name__ == "__main__":
    unittest.main()
