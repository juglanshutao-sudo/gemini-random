import unittest
from src.auditor import audit_squid_conf


class TestSquidAuditor(unittest.TestCase):
    def test_insecure_squid(self):
        cfg = """
        http_access allow all
        sslproxy_cert_error allow all
        forwarded_for on
        httpd_suppress_version_string off
        icp_access allow all
        cachemgr_passwd none all
        """
        ids = {f.rule_id for f in audit_squid_conf(cfg)}
        for r in ("SQD-001", "SQD-002", "SQD-003", "SQD-004", "SQD-005", "SQD-006", "SQD-007", "SQD-008", "SQD-009", "SQD-010", "SQD-011"):
            self.assertIn(r, ids)

    def test_hardened_squid(self):
        cfg = """
        acl SSL_ports port 443
        acl Safe_ports port 80 443
        acl to_localhost dst 127.0.0.0/8 ::1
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


if __name__ == "__main__":
    unittest.main()
