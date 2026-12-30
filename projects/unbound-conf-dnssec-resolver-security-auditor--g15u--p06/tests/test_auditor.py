import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_unbound_conf


class TestUnboundAuditor(unittest.TestCase):
    def test_open_resolver_and_dnssec_off(self):
        cfg = """
        server:
          interface: 0.0.0.0
          access-control: 0.0.0.0/0 allow
          module-config: "iterator"
          val-permissive-mode: yes
          qname-minimisation: no
          hide-version: no
        remote-control:
          control-enable: yes
          control-interface: 0.0.0.0
          control-use-cert: no
        forward-zone:
          name: "."
          forward-tls-upstream: yes
          forward-addr: 1.1.1.1@853
        """
        rids = {f["rule_id"] for f in audit_unbound_conf(cfg)}
        self.assertIn("UNBOUND-ACL-001", rids)
        self.assertIn("UNBOUND-DNSSEC-001", rids)
        self.assertIn("UNBOUND-DNSSEC-002", rids)
        self.assertIn("UNBOUND-TLS-001", rids)
        self.assertIn("UNBOUND-TLS-002", rids)
        self.assertIn("UNBOUND-CTRL-001", rids)
        self.assertIn("UNBOUND-CTRL-002", rids)

    def test_hardened_unbound_clean(self):
        cfg = """
        server:
          interface: 127.0.0.1
          access-control: 127.0.0.0/8 allow
          access-control: 0.0.0.0/0 refuse
          module-config: "validator iterator"
          val-permissive-mode: no
          qname-minimisation: yes
          hide-identity: yes
          hide-version: yes
          tls-system-cert: yes
        forward-zone:
          name: "."
          forward-tls-upstream: yes
          forward-addr: 1.1.1.1@853#cloudflare-dns.com
        """
        self.assertEqual(audit_unbound_conf(cfg), [])


if __name__ == "__main__":
    unittest.main()
