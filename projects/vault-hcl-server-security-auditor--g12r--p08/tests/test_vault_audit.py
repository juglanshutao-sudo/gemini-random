import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vault_audit import audit_vault_hcl_text


class TestVaultAudit(unittest.TestCase):
    def test_insecure_hcl_flags_all(self):
        hcl = """
storage "inmem" {}
listener "tcp" {
  address = "0.0.0.0:8200"
  tls_disable = 1
  tls_min_version = "tls11"
}
disable_mlock = true
raw_storage_endpoint = true
"""
        rules = {f["rule"] for f in audit_vault_hcl_text(hcl)}
        self.assertTrue({"VLT001", "VLT002", "VLT003", "VLT004", "VLT005"}.issubset(rules))

    def test_hardened_hcl_clean(self):
        hcl = """
storage "raft" {
  path = "/vault/data"
  node_id = "node1"
}
listener "tcp" {
  address = "10.0.0.5:8200"
  tls_cert_file = "/vault/tls/tls.crt"
  tls_key_file = "/vault/tls/tls.key"
  tls_min_version = "tls13"
}
disable_mlock = false
"""
        self.assertEqual(audit_vault_hcl_text(hcl), [])


if __name__ == "__main__":
    unittest.main()
