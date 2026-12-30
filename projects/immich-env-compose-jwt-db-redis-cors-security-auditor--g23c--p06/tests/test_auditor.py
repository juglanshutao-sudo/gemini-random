import unittest, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from auditor import audit_immich_env
class TestImmich(unittest.TestCase):
    def test_flags_and_clean(self):
        bad = "DB_PASSWORD=postgres\nJWT_SECRET=short\nIMMICH_HOST=0.0.0.0\n"
        self.assertEqual({f["id"] for f in audit_immich_env(bad)}, {"IMM-DB-001", "IMM-CRYPTO-001", "IMM-NET-001"})
        good = "DB_PASSWORD=Str0ng!Rand0mDbPass#2026\nIMMICH_HOST=127.0.0.1\n"
        self.assertEqual(len(audit_immich_env(good)), 0)
if __name__ == "__main__": unittest.main()
