import json, sys, tempfile
from pathlib import Path
import unittest
from io import StringIO
from contextlib import redirect_stdout

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_consul_config, main


class TestConsulAuditor(unittest.TestCase):
    def test_detects_insecure_consul_config(self):
        cfg = json.dumps({
            "client_addr": "0.0.0.0",
            "enable_script_checks": True,
            "acl": {"enabled": True, "default_policy": "allow"},
        })
        rids = {f["rule_id"] for f in audit_consul_config(cfg)}
        for expected in ["CONSUL-ACL-002", "CONSUL-GOSSIP-001", "CONSUL-TLS-001", "CONSUL-TLS-002", "CONSUL-RCE-001"]:
            self.assertIn(expected, rids)

    def test_hardened_consul_config_clean_and_sarif(self):
        cfg = json.dumps({
            "client_addr": "127.0.0.1",
            "encrypt": "aPuGh+5UDskRAbkLaXRzFoSOcSM+5vAK+NEYOWHJH7w=",
            "acl": {"enabled": True, "default_policy": "deny"},
            "ports": {"http": -1, "https": 8501},
            "tls": {"defaults": {"verify_incoming": True, "verify_outgoing": True}, "internal_rpc": {"verify_server_hostname": True}},
        })
        self.assertEqual(audit_consul_config(cfg), [])
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "consul.json"
            p.write_text(cfg, encoding="utf-8")
            buf = StringIO()
            with redirect_stdout(buf):
                rc = main([str(p), "--format", "sarif", "--fail-on", "HIGH"])
            self.assertEqual(rc, 0)
            self.assertEqual(json.loads(buf.getvalue())["version"], "2.1.0")


if __name__ == "__main__":
    unittest.main()
