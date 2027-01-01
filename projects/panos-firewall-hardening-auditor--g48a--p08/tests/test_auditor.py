import json, os, subprocess, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDITOR = os.path.join(ROOT, "src", "auditor.py")
sys.path.insert(0, os.path.join(ROOT, "src"))
from auditor import audit_config


class TestPanosAuditor(unittest.TestCase):
    def test_insecure_and_hardened(self):
        p = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "insecure_panos.xml"), "--sarif"],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        res = json.loads(p.stdout)["runs"][0]["results"]
        self.assertEqual(len(res), 5)

        p2 = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "hardened_panos.xml"), "--sarif"],
                            capture_output=True, text=True)
        self.assertEqual(p2.returncode, 0)
        self.assertEqual(len(json.loads(p2.stdout)["runs"][0]["results"]), 0)

    def test_xxe_rejected(self):
        with self.assertRaises(ValueError):
            audit_config('<!DOCTYPE x [<!ENTITY e "1">]><config/>')


if __name__ == "__main__":
    unittest.main()
