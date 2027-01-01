import json
import subprocess
import sys
import unittest
from pathlib import Path

from src.rules import audit_directory

ROOT = Path(__file__).resolve().parent.parent


class TestAuditor(unittest.TestCase):
    def test_insecure_example_triggers_primary_cve(self):
        findings = audit_directory(ROOT / "examples" / "insecure")
        ids = {f.rule_id for f in findings}
        self.assertIn("GRAYLOG-CVE-2026-142307", ids)
        self.assertIn("DOCKER-PRIVILEGED", ids)

    def test_hardened_example_clean(self):
        findings = audit_directory(ROOT / "examples" / "hardened")
        self.assertEqual(findings, [])

    def test_cli_sarif_and_missing_dir(self):
        res = subprocess.run(
            [sys.executable, "src/cli.py", "examples/insecure", "--format", "sarif"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertIn(res.returncode, (0, 2))
        doc = json.loads(res.stdout)
        self.assertEqual(doc["version"], "2.1.0")
        self.assertGreater(len(doc["runs"][0]["results"]), 0)
        self.assertIn("partialFingerprints", doc["runs"][0]["results"][0])

        bad = subprocess.run(
            [sys.executable, "src/cli.py", "examples/does_not_exist"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(bad.returncode, 0)


if __name__ == "__main__":
    unittest.main()
