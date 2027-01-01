import json, os, subprocess, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDITOR = os.path.join(ROOT, "src", "auditor.py")


class TestOpenBaoAuditor(unittest.TestCase):
    def test_insecure(self):
        p = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "insecure_openbao.hcl"), "--sarif"],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        sarif = json.loads(p.stdout)
        self.assertEqual(sarif["runs"][0]["tool"]["driver"]["name"], "openbao-auditor")
        self.assertEqual(len(sarif["runs"][0]["results"]), 5)

    def test_hardened(self):
        p = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "hardened_openbao.hcl"), "--sarif"],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0)
        self.assertEqual(len(json.loads(p.stdout)["runs"][0]["results"]), 0)

    def test_json(self):
        p = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "insecure_openbao.hcl"), "--json"],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertEqual(json.loads(p.stdout)["tool"], "openbao-auditor")


if __name__ == "__main__":
    unittest.main()
