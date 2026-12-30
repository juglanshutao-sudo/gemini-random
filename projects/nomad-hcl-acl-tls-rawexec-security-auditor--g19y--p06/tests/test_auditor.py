import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_nomad_hcl


class TestNomadAuditor(unittest.TestCase):
    def test_insecure_and_hardened(self):
        bad = """
bind_addr = "0.0.0.0"
server {
  enabled = true
  bootstrap_expect = 3
}
acl {
  enabled = false
}
plugin "raw_exec" {
  config {
    enabled = true
  }
}
"""
        ids = {f["rule_id"] for f in audit_nomad_hcl(bad)}
        self.assertTrue({"NOMAD-ACL-001", "NOMAD-TLS-001", "NOMAD-TLS-002", "NOMAD-EXEC-001", "NOMAD-GOSSIP-001", "NOMAD-NET-001"}.issubset(ids))

        good = """
bind_addr = "10.0.1.5"
server {
  enabled = true
  encrypt = "cg8StVXbQJ0gPvMd9o7yrg=="
}
acl {
  enabled = true
}
tls {
  http = true
  rpc  = true
  verify_server_hostname = true
}
"""
        self.assertEqual(audit_nomad_hcl(good), [])


if __name__ == "__main__":
    unittest.main()
