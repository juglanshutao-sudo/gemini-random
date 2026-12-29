import unittest, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from redis_audit import audit_redis_conf

class TestRedisAudit(unittest.TestCase):
    def test_multi_bind_case_insensitive_acl_and_tls0(self):
        cfg = """
        bind 0.0.0.0:6379
        bind 127.0.0.1
        user default ON NOPASS ~* +@ALL
        tls-port 0
        maxmemory -1
        """
        ids = {f["id"] for f in audit_redis_conf(cfg)}
        self.assertTrue({"RED001", "RED003", "RED004", "RED005", "RED006", "RED008"}.issubset(ids))

    def test_hardened_redis_clean(self):
        cfg = "bind 127.0.0.1\nprotected-mode yes\nrequirepass strong!\ntls-port 6379\nmaxmemory 2gb\nmaxmemory-policy allkeys-lru\n"
        self.assertEqual(audit_redis_conf(cfg), [])

if __name__ == "__main__":
    unittest.main()
