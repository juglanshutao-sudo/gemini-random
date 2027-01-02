import unittest
from src.auditor import audit_memcached_config, to_sarif, main


class TestMemcachedAuditorV2(unittest.TestCase):
    def test_notls_ipv6_attached_flags_and_ssl_verify(self):
        cfg = """
        [Service]
        ExecStart=-/usr/bin/memcached -U11211 --listen=notls:0.0.0.0:11211,[::]:11211 -Z --extended=ssl_verify_mode=0 -uroot
        """
        findings = audit_memcached_config(cfg)
        ids = {f.rule_id for f in findings}
        for r in ("MEM-001", "MEM-002", "MEM-003", "MEM-005", "MEM-008", "MEM-009"):
            self.assertIn(r, ids)
        self.assertEqual(to_sarif(findings)["version"], "2.1.0")

    def test_systemd_user_and_ipv6_loopback_no_false_positive(self):
        cfg = """
        [Service]
        User=memcache
        ExecStart=/usr/bin/memcached -m 512 -U 0 -l [::1]:11211 --disable-flush-all -X
        """
        self.assertEqual(audit_memcached_config(cfg), [])
        self.assertEqual(main(["/nonexistent/memcached.conf"]), 2)


if __name__ == "__main__":
    unittest.main()
