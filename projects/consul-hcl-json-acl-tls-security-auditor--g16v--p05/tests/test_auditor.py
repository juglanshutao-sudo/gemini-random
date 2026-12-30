import base64
import json
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_consul_config, to_sarif, RULE_CATALOG


class TestConsulAuditor(unittest.TestCase):
    def test_detects_insecure_consul_json_and_string_bool_bypasses(self):
        cfg = json.dumps({
            "acl": {"enabled": "false", "default_policy": "allow"},
            "encrypt": "short-bad-key",
            "client_addr": "127.0.0.1 0.0.0.0",
            "tls": {"internal_rpc": None, "defaults": {"verify_incoming": "false", "tls_min_version": "TLSv1_0"}},
            "enable_local_script_checks": True,
        })
        ids = {f["rule_id"] for f in audit_consul_config(cfg)}
        self.assertIn("CONSUL-ACL-001", ids)
        self.assertIn("CONSUL-GOSSIP-001", ids)
        self.assertIn("CONSUL-TLS-001", ids)
        self.assertIn("CONSUL-TLS-002", ids)
        self.assertIn("CONSUL-EXEC-001", ids)

    def test_supports_hcl_and_hardened_json_clean(self):
        valid_key = base64.b64encode(b"0123456789abcdef0123456789abcdef").decode()
        hcl = f'''
        encrypt = "{valid_key}"
        client_addr = "127.0.0.1"
        acl {{
          enabled = true
          default_policy = "deny"
        }}
        tls {{
          defaults {{
            verify_incoming = true
            verify_outgoing = true
            verify_server_hostname = true
            tls_min_version = "TLSv1_3"
          }}
        }}
        ports {{
          http = -1
          https = 8501
        }}
        '''
        findings = audit_consul_config(hcl)
        self.assertEqual(findings, [])
        sarif = to_sarif("consul-acl-tls-security-auditor", "consul.hcl", findings, RULE_CATALOG)
        self.assertEqual(sarif["version"], "2.1.0")


if __name__ == "__main__":
    unittest.main()
