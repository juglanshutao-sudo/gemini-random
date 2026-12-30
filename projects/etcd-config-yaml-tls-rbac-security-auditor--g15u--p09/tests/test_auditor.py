import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_etcd_yaml


class TestEtcdAuditor(unittest.TestCase):
    def test_insecure_etcd_yaml(self):
        cfg = """
        listen-client-urls: http://0.0.0.0:2379
        listen-peer-urls: http://0.0.0.0:2380
        client-transport-security:
          client-cert-auth: false
          auto-tls: true
        peer-transport-security:
          client-cert-auth: false
          auto-tls: true
        tls-min-version: TLS1.1
        cipher-suites:
          - TLS_RSA_WITH_RC4_128_SHA
        enable-pprof: true
        """
        rids = {f["rule_id"] for f in audit_etcd_yaml(cfg)}
        self.assertIn("ETCD-TLS-001", rids)
        self.assertIn("ETCD-AUTH-001", rids)
        self.assertIn("ETCD-TLS-002", rids)
        self.assertIn("ETCD-PEER-001", rids)
        self.assertIn("ETCD-TLS-003", rids)
        self.assertIn("ETCD-TLS-004", rids)
        self.assertIn("ETCD-DEBUG-001", rids)

    def test_hardened_etcd_clean(self):
        cfg = """
        listen-client-urls: https://10.0.0.10:2379
        listen-peer-urls: https://10.0.0.10:2380
        client-transport-security:
          cert-file: /etc/etcd/server.crt
          key-file: /etc/etcd/server.key
          trusted-ca-file: /etc/etcd/ca.crt
          client-cert-auth: true
          auto-tls: false
        peer-transport-security:
          cert-file: /etc/etcd/peer.crt
          key-file: /etc/etcd/peer.key
          trusted-ca-file: /etc/etcd/peer-ca.crt
          client-cert-auth: true
          auto-tls: false
        tls-min-version: TLS1.2
        enable-pprof: false
        """
        self.assertEqual(audit_etcd_yaml(cfg), [])


if __name__ == "__main__":
    unittest.main()
