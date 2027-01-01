import json, os, subprocess, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDITOR = os.path.join(ROOT, "src", "auditor.py")
sys.path.insert(0, os.path.join(ROOT, "src"))
from auditor import audit_config


class TestZimbraAuditor(unittest.TestCase):
    def test_insecure_and_hardened_cli(self):
        p = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "insecure_localconfig.xml"), "--sarif"],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        res = json.loads(p.stdout)["runs"][0]["results"]
        self.assertEqual(len(res), 4)

        p2 = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "hardened_localconfig.xml"), "--sarif"],
                            capture_output=True, text=True)
        self.assertEqual(p2.returncode, 0)
        self.assertEqual(len(json.loads(p2.stdout)["runs"][0]["results"]), 0)

    def test_r4_spoofed_host_prerelease_duplicate_and_xxe(self):
        xml = (
            '<!-- <!DOCTYPE ignored> --><localconfig xmlns="urn:zimbra">'
            '<key name="zimbra_version"><value>10.1.20-alpha</value></key>'
            '<key name="snmp_notify"><value>true</value></key>'
            '<key name="snmp_notify"><value>false</value></key>'
            '<key name="snmp_trap_host"><value>127.evil.com</value></key>'
            '<key name="snmp_trap_host"><value>::1</value></key>'
            '</localconfig>'
        )
        ids = [f["rule_id"] for f in audit_config(xml)]
        self.assertIn("ZCS-001", ids)
        self.assertEqual(ids.count("ZCS-003"), 1)  # 127.evil.com flagged, ::1 allowed
        with self.assertRaises(ValueError):
            audit_config('<!DOCTYPE foo [<!ENTITY xxe "boom">]><localconfig/>')


if __name__ == "__main__":
    unittest.main()
