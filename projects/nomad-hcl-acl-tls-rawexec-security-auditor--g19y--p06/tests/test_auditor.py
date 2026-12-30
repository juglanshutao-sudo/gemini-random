import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_nomad_hcl


class TestNomadAuditorV2(unittest.TestCase):
    def test_redteam_bypasses_and_block_isolation(self):
        # Duplicate acl block + IPv4-mapped IPv6 + legacy driver.raw_exec.enable
        bypass = """
bind_addr = "::ffff:0.0.0.0"
acl { enabled = true }
acl { enabled = false }
client {
  options {
    "driver.raw_exec.enable" = "1"
  }
}
"""
        ids = {f["rule_id"] for f in audit_nomad_hcl(bypass)}
        self.assertTrue({"NOMAD-ACL-001", "NOMAD-EXEC-001", "NOMAD-NET-001"}.issubset(ids))

        # Block comment + raw_exec disabled followed by docker volumes enabled must NOT FP
        good = """
/* plugin "raw_exec" { config { enabled = true } } */
bind_addr = "10.0.1.5"
server {
  enabled = true
  encrypt = "cg8StVXbQJ0gPvMd9o7yrg==extra"
}
acl { enabled = true }
tls {
  http = true
  rpc = true
  verify_server_hostname = true
}
plugin "raw_exec" { config { enabled = false } }
plugin "docker" { config { volumes { enabled = true } } }
"""
        self.assertEqual(audit_nomad_hcl(good), [])


if __name__ == "__main__":
    unittest.main()
