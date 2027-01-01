import json, os, subprocess, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDITOR = os.path.join(ROOT, "src", "auditor.py")


class TestFluentBitAuditor(unittest.TestCase):
    def test_insecure_and_hardened(self):
        p = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "insecure_fluentbit.conf"), "--sarif"],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        res = json.loads(p.stdout)["runs"][0]["results"]
        self.assertEqual(len(res), 5)
        self.assertIn("FLB-001", [r["ruleId"] for r in res])

        p2 = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "hardened_fluentbit.conf"), "--sarif"],
                            capture_output=True, text=True)
        self.assertEqual(p2.returncode, 0)
        self.assertEqual(len(json.loads(p2.stdout)["runs"][0]["results"]), 0)

    def test_missing_file_graceful(self):
        p = subprocess.run([sys.executable, AUDITOR, "missing.conf", "--json"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 1)


if __name__ == "__main__":
    unittest.main()
