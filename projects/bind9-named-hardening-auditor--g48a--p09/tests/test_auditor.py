import json, os, subprocess, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDITOR = os.path.join(ROOT, "src", "auditor.py")
sys.path.insert(0, os.path.join(ROOT, "src"))
from auditor import audit_config


class TestBind9Auditor(unittest.TestCase):
    def test_insecure_and_hardened(self):
        p = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "insecure_named.conf"), "--sarif"],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertEqual(len(json.loads(p.stdout)["runs"][0]["results"]), 5)

        p2 = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "hardened_named.conf"), "--sarif"],
                            capture_output=True, text=True)
        self.assertEqual(p2.returncode, 0)
        self.assertEqual(len(json.loads(p2.stdout)["runs"][0]["results"]), 0)

    def test_r4_multiline_acl_and_negated_any(self):
        conf = (
            "// BIND 9.20.29-rc1\n"
            "acl everyone {\n  any;\n};\n"
            "options {\n"
            "  allow-recursion {\n    everyone;\n  };\n"
            "  allow-transfer { !any; };\n"
            "  dnssec-validation\n    no;\n"
            "};\n"
        )
        ids = {f["rule_id"] for f in audit_config(conf)}
        self.assertEqual(ids, {"BND-001", "BND-002", "BND-004"})


if __name__ == "__main__":
    unittest.main()
