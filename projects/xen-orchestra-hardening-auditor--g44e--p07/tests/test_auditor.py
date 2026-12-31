"""Unit tests for P07 Xen Orchestra Hardening Auditor."""
import unittest
from pathlib import Path

from src.cli import main
from src.engine import to_sarif
from src.rules import audit_directory

ROOT = Path(__file__).resolve().parent.parent


class TestXenOrchestraAuditor(unittest.TestCase):
    def test_insecure_example(self):
        findings = audit_directory(ROOT / "examples" / "insecure")
        ids = {f.rule_id for f in findings}
        for expected in ("XO-CVE-001", "XO-NET-002", "XO-PRIV-001", "XO-SEC-001", "XO-TLS-001"):
            self.assertIn(expected, ids)
        sarif = to_sarif("xen-orchestra-auditor", findings)
        self.assertEqual(sarif["version"], "2.1.0")

    def test_hardened_example(self):
        self.assertEqual(audit_directory(ROOT / "examples" / "hardened"), [])

    def test_cli_exit_codes(self):
        self.assertEqual(main([str(ROOT / "examples" / "hardened"), "--format", "json"]), 0)
        self.assertEqual(main([str(ROOT / "examples" / "insecure"), "--format", "sarif"]), 2)
        self.assertEqual(main([str(ROOT / "missing_dir")]), 1)


if __name__ == "__main__":
    unittest.main()
