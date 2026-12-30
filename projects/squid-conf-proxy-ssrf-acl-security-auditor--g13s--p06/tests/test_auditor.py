import unittest
from src.auditor import audit_squid_conf, to_sarif, main


class TestSquidAuditorV2(unittest.TestCase):
    def test_ordering_alias_and_port_range_bypasses(self):
        cfg = """
        acl src_all src 0.0.0.0/0
        acl Safe_ports port 80 443 1025-65535
        acl SSL_ports port 443
        acl to_localhost dst 127.0.0.0/8 ::1
        acl to_linklocal dst 169.254.0.0/16 fe80::/10
        http_access allow src_all
        http_access deny !Safe_ports
        http_access deny CONNECT !SSL_ports
        http_access deny to_localhost
        http_access deny to_linklocal
        http_access deny all
        """
        findings = audit_squid_conf(cfg)
        ids = {f.rule_id for f in findings}
        for r in ("SQD-001", "SQD-003", "SQD-004", "SQD-005", "SQD-011", "SQD-012"):
            self.assertIn(r, ids)
        self.assertEqual(to_sarif(findings)["version"], "2.1.0")

    def test_hardened_squid_and_cli_error(self):
        cfg = """
        acl SSL_ports port 443
        acl Safe_ports port 80 443
        acl to_localhost dst 127.0.0.0/8 0.0.0.0/32 ::1
        acl to_linklocal dst 169.254.0.0/16 fe80::/10
        acl localnet src 10.0.0.0/8
        http_access deny !Safe_ports
        http_access deny CONNECT !SSL_ports
        http_access deny to_localhost
        http_access deny to_linklocal
        http_access allow localnet
        http_access deny all
        forwarded_for delete
        httpd_suppress_version_string on
        """
        self.assertEqual(audit_squid_conf(cfg), [])
        self.assertEqual(main(["/nonexistent/squid.conf"]), 2)


if __name__ == "__main__":
    unittest.main()
