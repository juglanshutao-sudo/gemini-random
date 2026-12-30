import unittest, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from auditor import audit_paperless_env
class TestPaperless(unittest.TestCase):
    def test_flags_and_clean(self):
        bad = "PAPERLESS_SECRET_KEY=change-me\nPAPERLESS_AUTO_LOGIN_USERNAME=admin\nPAPERLESS_ALLOWED_HOSTS=*\nPAPERLESS_URL=http://docs.example.com\n"
        self.assertEqual({f["id"] for f in audit_paperless_env(bad)}, {"PLX-CRYPTO-001", "PLX-AUTH-001", "PLX-NET-001", "PLX-TLS-001"})
        good = "PAPERLESS_SECRET_KEY=9f8e7d6c5b4a392817263544536271809f8e7d6c\nPAPERLESS_ALLOWED_HOSTS=docs.example.com\nPAPERLESS_URL=https://docs.example.com\n"
        self.assertEqual(len(audit_paperless_env(good)), 0)
if __name__ == "__main__": unittest.main()
