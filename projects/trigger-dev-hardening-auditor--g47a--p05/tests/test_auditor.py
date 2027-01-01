import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDITOR = os.path.join(ROOT, "src", "auditor.py")


class TestTriggerDevAuditor(unittest.TestCase):
    def test_insecure_sarif(self):
        p = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "insecure_compose.yml"), "--sarif"],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        sarif = json.loads(p.stdout)
        self.assertEqual(sarif["runs"][0]["tool"]["driver"]["name"], "trigger-dev-auditor")
        self.assertGreaterEqual(len(sarif["runs"][0]["results"]), 5)

    def test_hardened_clean(self):
        p = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "hardened_compose.yml"), "--sarif"],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0)
        sarif = json.loads(p.stdout)
        self.assertEqual(len(sarif["runs"][0]["results"]), 0)

    def test_json_mode(self):
        p = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "insecure_compose.yml"), "--json"],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        data = json.loads(p.stdout)
        self.assertEqual(data["tool"], "trigger-dev-auditor")


if __name__ == "__main__":
    unittest.main()
