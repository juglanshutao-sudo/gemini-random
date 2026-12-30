import json
import sys
import tempfile
from pathlib import Path
import unittest
from io import StringIO
from contextlib import redirect_stdout

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_etcd_yaml, main


class TestEtcdAuditor(unittest.TestCase):
    def test_catches_list_urls_string_ciphers_nondict_and_rbac(self):
        cfg = """
name: node1
listen-client-urls:
  - http://0.0.0.0:2379
listen-metrics-urls: http://0.0.0.0:2381
auth-token: simple
cors: ["*"]
unsafe-no-fsync: true
tls-min-version: TLS1.0
cipher-suites: "TLS_RSA_WITH_AES_128_CBC_SHA256,TLS_ECDHE_RSA_WITH_AES_256_GCM_SHA384"
client-transport-security: false
peer-transport-security:
  client-cert-auth: false
  auto-tls: true
"""
        rids = {f["rule_id"] for f in audit_etcd_yaml(cfg)}
        for expected in [
            "ETCD-TLS-001", "ETCD-PARSE-002", "ETCD-AUTH-001", "ETCD-PEER-001",
            "ETCD-PEER-002", "ETCD-TLS-002", "ETCD-TLS-003", "ETCD-RBAC-001",
            "ETCD-NET-001", "ETCD-SAFETY-001",
        ]:
            self.assertIn(expected, rids)

    def test_hardened_etcd_clean_and_cli_sarif(self):
        cfg = """
name: node1
listen-client-urls: https://10.0.0.10:2379
advertise-client-urls: https://10.0.0.10:2379
listen-peer-urls: https://10.0.0.10:2380
tls-min-version: TLS1.3
auth-token: jwt,pub-key=/etc/etcd/jwt.pub,priv-key=/etc/etcd/jwt.key,sign-method=RS256
client-transport-security:
  cert-file: /etc/etcd/server.crt
  key-file: /etc/etcd/server.key
  client-cert-auth: true
  trusted-ca-file: /etc/etcd/ca.crt
  auto-tls: false
peer-transport-security:
  cert-file: /etc/etcd/peer.crt
  key-file: /etc/etcd/peer.key
  client-cert-auth: true
  trusted-ca-file: /etc/etcd/peer-ca.crt
  auto-tls: false
"""
        self.assertEqual(audit_etcd_yaml(cfg), [])
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "etcd.conf.yml"
            p.write_text(cfg, encoding="utf-8")
            buf = StringIO()
            with redirect_stdout(buf):
                rc = main([str(p), "--format", "sarif", "--fail-on", "HIGH"])
            self.assertEqual(rc, 0)
            self.assertEqual(json.loads(buf.getvalue())["version"], "2.1.0")


if __name__ == "__main__":
    unittest.main()
