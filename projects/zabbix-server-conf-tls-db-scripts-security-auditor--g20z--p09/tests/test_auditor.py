import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_zabbix_conf


class TestZabbixAuditor(unittest.TestCase):
    def test_bad_and_good(self):
        bad = """
AllowRoot=1
EnableGlobalScripts=1
DBPassword=zabbix
ListenIP=0.0.0.0
TLSCipherAll=DEFAULT:RC4-SHA
"""
        ids = {f["rule_id"] for f in audit_zabbix_conf(bad)}
        self.assertTrue({"ZBX-PRIV-001", "ZBX-RCE-001", "ZBX-CRED-001", "ZBX-TLS-001", "ZBX-NET-001", "ZBX-TLS-002"}.issubset(ids))

        good = """
AllowRoot=0
EnableGlobalScripts=0
DBTLSConnect=verify_full
ListenIP=127.0.0.1
"""
        self.assertEqual(audit_zabbix_conf(good), [])


if __name__ == "__main__":
    unittest.main()
