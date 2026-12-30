import unittest, os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from auditor import audit_ghost_config
class TestGhost(unittest.TestCase):
    def test_flags_and_clean(self):
        bad = json.dumps({"url": "http://blog.example.com", "server": {"host": "0.0.0.0"}, "security": {"staffDeviceVerification": False}, "database": {"connection": {"password": "root"}}})
        self.assertEqual({f["id"] for f in audit_ghost_config(bad)}, {"GHOST-TLS-001", "GHOST-NET-001", "GHOST-AUTH-001", "GHOST-DB-001"})
        good = json.dumps({"url": "https://blog.example.com", "server": {"host": "127.0.0.1"}, "security": {"staffDeviceVerification": True}, "database": {"connection": {"password": "Str0ng!Rand0mDbPass#2026"}}})
        self.assertEqual(len(audit_ghost_config(good)), 0)
if __name__ == "__main__": unittest.main()
