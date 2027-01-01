import json, os, subprocess, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDITOR = os.path.join(ROOT, "src", "auditor.py")
sys.path.insert(0, os.path.join(ROOT, "src"))
from auditor import audit_xml


class TestPfSenseAuditor(unittest.TestCase):
    def test_insecure_and_hardened_cli(self):
        p = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "insecure_config.xml"), "--sarif"],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        sarif = json.loads(p.stdout)
        self.assertEqual(sarif["runs"][0]["tool"]["driver"]["name"], "pfsense-auditor")
        self.assertEqual(len(sarif["runs"][0]["results"]), 5)

        p2 = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "hardened_config.xml"), "--sarif"],
                            capture_output=True, text=True)
        self.assertEqual(p2.returncode, 0)

    def test_r4_xxe_disabled_rule_and_ranges(self):
        with self.assertRaises(ValueError):
            audit_xml('<!DOCTYPE foo [<!ENTITY x "http">]><pfsense/>')
        with self.assertRaises(ValueError):
            audit_xml('<other><system/></other>')
        # Disabled WAN rule must not fire; port range & sshdkeyonly=both must fire
        xml = (
            "<pfsense><system><webgui><protocol>https</protocol><port>8443</port></webgui>"
            "<ssh><enable/><sshdkeyonly>both</sshdkeyonly></ssh></system>"
            "<filter>"
            "<rule><disabled/><type>pass</type><interface>wan</interface><destination><port>443</port></destination></rule>"
            "<rule><type>pass</type><interface>wan</interface><destination><port>8000-9000</port></destination></rule>"
            "</filter></pfsense>"
        )
        self.assertEqual({f["rule_id"] for f in audit_xml(xml)}, {"PFS-003", "PFS-005"})

    def test_malformed_cli_graceful(self):
        p = subprocess.run([sys.executable, AUDITOR, "/dev/null"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 1)
        self.assertIn("Error parsing", p.stderr)


if __name__ == "__main__":
    unittest.main()
