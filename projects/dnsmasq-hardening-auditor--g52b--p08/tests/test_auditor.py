import unittest
from src.auditor import audit_dnsmasq


class TestDnsmasqAuditor(unittest.TestCase):
    def test_insecure(self):
        cfg = open("examples/insecure_dnsmasq.conf").read()
        ids = {f["rule_id"] for f in audit_dnsmasq(cfg)}
        self.assertIn("DNSMASQ-CVE-2026-2291-149676", ids)
        self.assertIn("DNSMASQ-WILDCARD-LISTEN", ids)
        self.assertIn("DNSMASQ-TFTP-ENABLED", ids)
        self.assertIn("DNSMASQ-RUN-AS-ROOT", ids)

    def test_hardened(self):
        cfg = open("examples/hardened_dnsmasq.conf").read()
        self.assertEqual(audit_dnsmasq(cfg), [])


if __name__ == "__main__":
    unittest.main()
