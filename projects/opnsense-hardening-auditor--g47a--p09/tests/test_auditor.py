import json, os, subprocess, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDITOR = os.path.join(ROOT, "src", "auditor.py")
sys.path.insert(0, os.path.join(ROOT, "src"))
from auditor import audit_xml


class TestOPNsenseAuditor(unittest.TestCase):
    def test_insecure_and_hardened_cli(self):
        p = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "insecure_config.xml"), "--sarif"],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        sarif = json.loads(p.stdout)
        self.assertEqual(sarif["runs"][0]["tool"]["driver"]["name"], "opnsense-auditor")
        self.assertEqual(len(sarif["runs"][0]["results"]), 5)

        p2 = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "hardened_config.xml"), "--sarif"],
                            capture_output=True, text=True)
        self.assertEqual(p2.returncode, 0)

    def test_r4_xxe_normal_quotes_and_selfclosing_ssh(self):
        with self.assertRaises(ValueError):
            audit_xml('<!DOCTYPE foo [<!ENTITY xxe "http">]><opnsense/>')
        # Normal prose quotes must NOT false-positive
        clean = "<opnsense><system><firmware><version>26.7.8</version></firmware></system><aliases><alias><description>Ops' \"prod\" API</description></alias></aliases></opnsense>"
        self.assertEqual(audit_xml(clean), [])
        # Self-closing <enabled/> + prerelease 26.7.8_rc1 must fire
        bad = "<opnsense><system><firmware><version>26.7.8_rc1</version></firmware><ssh><enabled/><permitrootlogin>1</permitrootlogin></ssh></system></opnsense>"
        self.assertEqual({f["rule_id"] for f in audit_xml(bad)}, {"OPN-001", "OPN-004"})

    def test_malformed_cli_graceful(self):
        p = subprocess.run([sys.executable, AUDITOR, "/dev/null"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 1)


if __name__ == "__main__":
    unittest.main()
