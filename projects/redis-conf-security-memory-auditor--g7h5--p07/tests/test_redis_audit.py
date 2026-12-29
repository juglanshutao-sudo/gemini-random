import unittest, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from redis_audit import audit_redis_conf

class TestRedisAudit(unittest.TestCase):
    def test_insecure_redis(self):
        cfg = """
        bind 0.0.0.0
        protected-mode no
        user default on nopass ~* +@all
        appendonly yes
        appendfsync no
        """
        ids = {f["id"] for f in audit_redis_conf(cfg)}
        self.assertTrue({"RED001", "RED002", "RED003", "RED004", "RED005", "RED006", "RED008", "RED009"}.issubset(ids))

    def test_hardened_redis(self):
        cfg = """
        bind 127.0.0.1
        protected-mode yes
        requirepass s3cr3tStrongPass!
        tls-port 6379
        maxmemory 2gb
        maxmemory-policy allkeys-lru
        appendonly yes
        appendfsync everysec
        """
        self.assertEqual(audit_redis_conf(cfg), [])

if __name__ == "__main__":
    unittest.main()
