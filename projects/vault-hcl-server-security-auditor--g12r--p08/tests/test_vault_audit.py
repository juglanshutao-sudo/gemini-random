import unittest
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from vault_audit import audit_vault_hcl


class TestVaultAudit(unittest.TestCase):
    def test_catches_multi_listener_bypass_and_json_config(self):
        multi_hcl = '''
        ui = true
        storage "raft" { path = "/vault/data" }
        listener "tcp" {
          address = "127.0.0.1:8200"
          tls_cert_file = "/a.pem"
          tls_key_file = "/a.key"
          tls_min_version = "tls13"
        }
        listener "tcp" {
          address = "0.0.0.0:8201"
          cluster_address = "0.0.0.0:8202"
          tls_disable = 0
          tls_min_version = "tls10"
        }
        '''
        rules = {f["rule"] for f in audit_vault_hcl(multi_hcl)}
        self.assertTrue({"VLT002", "VLT006", "VLT007", "VLT008"}.issubset(rules))

        bad_json = json.dumps({
            "storage": {"inmem": {}},
            "listener": [{"tcp": {"address": "0.0.0.0:8200", "tls_disable": True}}],
            "disable_mlock": True,
            "raw_storage_endpoint": True,
        })
        jrules = {f["rule"] for f in audit_vault_hcl(bad_json)}
        self.assertTrue({"VLT001", "VLT003", "VLT004", "VLT005"}.issubset(jrules))

    def test_hardened_hcl_passes(self):
        good = '''
        storage "raft" { path = "/opt/vault/data" }
        listener "tcp" {
          address = "10.0.0.10:8200"
          tls_disable = false
          tls_cert_file = "/etc/vault/tls.crt"
          tls_key_file = "/etc/vault/tls.key"
          tls_min_version = "tls13"
        }
        disable_mlock = false
        raw_storage_endpoint = false
        '''
        self.assertEqual(audit_vault_hcl(good), [])


if __name__ == "__main__":
    unittest.main()
