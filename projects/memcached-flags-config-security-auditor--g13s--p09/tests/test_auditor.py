import unittest
from src.auditor import audit_memcached_config


class TestMemcachedAuditor(unittest.TestCase):
    def test_insecure_systemd(self):
        cfg = """
        [Service]
        ExecStart=/usr/bin/memcached -m 256 -p 11211 -U 11211 -l 0.0.0.0 -u root
        """
        ids = {f.rule_id for f in audit_memcached_config(cfg)}
        for r in ("MEM-001", "MEM-002", "MEM-003", "MEM-004", "MEM-005", "MEM-006", "MEM-007"):
            self.assertIn(r, ids)

    def test_hardened_conf(self):
        cfg = """
        -m 512
        -p 11211
        -U 0
        -l 127.0.0.1
        -u memcache
        --disable-flush-all
        -X
        """
        self.assertEqual(audit_memcached_config(cfg), [])


if __name__ == "__main__":
    unittest.main()
