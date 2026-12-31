import io
import json
import os
import unittest
from contextlib import redirect_stdout
from src.cli import main
from src.rules import audit_path

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestAuditor(unittest.TestCase):
    def test_vulnerable_fixture_detected(self):
        findings = audit_path(os.path.join(BASE, "samples", "vulnerable"))
        self.assertGreaterEqual(len(findings), 3)
        severities = {f.severity for f in findings}
        self.assertTrue("CRITICAL" in severities or "HIGH" in severities)

    def test_hardened_fixture_clean(self):
        findings = audit_path(os.path.join(BASE, "samples", "hardened"))
        self.assertEqual(findings, [], f"Unexpected findings in hardened fixture: {findings}")

    def test_sarif_and_exit_codes(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main([os.path.join(BASE, "samples", "vulnerable"), "--format", "sarif", "--fail-on", "HIGH"])
        self.assertEqual(rc, 2)
        sarif = json.loads(buf.getvalue())
        self.assertEqual(sarif["version"], "2.1.0")
        self.assertGreater(len(sarif["runs"][0]["results"]), 0)

        buf2 = io.StringIO()
        with redirect_stdout(buf2):
            rc2 = main([os.path.join(BASE, "samples", "hardened"), "--format", "json", "--fail-on", "LOW"])
        self.assertEqual(rc2, 0)


if __name__ == "__main__":
    unittest.main()
