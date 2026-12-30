import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_zabbix_conf


class TestZabbixAuditor(unittest.TestCase):
    def test_v2_negated_cipher_fp_and_bypasses(self):
        bad = """
allowroot=1 # inline comment
EnableGlobalScripts=1
DBPassword=
VaultToken=hvs.plaintextToken
ListenIP=127.0.0.1, ::ffff:0.0.0.0
TLSCipherAll=DEFAULT:ADH-AES256-SHA
AlertScriptsPath=/tmp/scripts
"""
        ids = {f["rule_id"] for f in audit_zabbix_conf(bad)}
        self.assertTrue({"ZBX-PRIV-001", "ZBX-RCE-001", "ZBX-CRED-001", "ZBX-CRED-002", "ZBX-TLS-001", "ZBX-NET-001", "ZBX-TLS-002", "ZBX-FS-001"}.issubset(ids))

        # OpenSSL negated tokens !RC4:!MD5:!NULL must NOT trigger false positive
        good = """
AllowRoot=0
EnableGlobalScripts=0
Vault=HashiCorp
DBPassword=
DBTLSConnect=verify_full
ListenIP=127.0.0.1
TLSCipherAll=HIGH:!aNULL:!MD5:!RC4:!DES
"""
        self.assertEqual(audit_zabbix_conf(good), [])


if __name__ == "__main__":
    unittest.main()
