import unittest
from src.auditor import audit_exim


class TestEximAuditor(unittest.TestCase):
    def test_insecure(self):
        cfg = """# exim_version: 4.99.2
hosts_proxy = 0.0.0.0/0
hostlist relay_from_hosts = *
tls_advertise_hosts =
chunking_advertise_hosts = *
"""
        ids = {f["rule_id"] for f in audit_exim(cfg)}
        self.assertIn("EXIM-CVE-2026-45185-BDAT-UAF", ids)
        self.assertIn("EXIM-OPEN-HOSTS-PROXY", ids)
        self.assertIn("EXIM-OPEN-RELAY", ids)
        self.assertIn("EXIM-TLS-DISABLED", ids)
        self.assertIn("EXIM-CHUNKING-OPEN", ids)

    def test_hardened(self):
        cfg = """# exim_version: 4.100.1
hosts_proxy = 10.0.0.10
hostlist relay_from_hosts = 127.0.0.1 : ::1
tls_advertise_hosts = *
chunking_advertise_hosts =
"""
        self.assertEqual(audit_exim(cfg), [])

    def test_v2_ipv6_wildcard_and_continuation(self):
        cfg = """hosts_proxy = [::]/0
hostlist relay_from_hosts = 127.0.0.1 : \
  *
chunking_advertise_hosts = 0.0.0.0/0
"""
        ids = {f["rule_id"] for f in audit_exim(cfg)}
        self.assertIn("EXIM-OPEN-HOSTS-PROXY", ids)
        self.assertIn("EXIM-OPEN-RELAY", ids)
        self.assertIn("EXIM-CHUNKING-OPEN", ids)


if __name__ == "__main__":
    unittest.main()
