import unittest
from src.auditor import audit_cyrus


class TestCyrusAuditor(unittest.TestCase):
    def test_insecure(self):
        cfg = open("examples/insecure_imapd.conf").read()
        ids = {f["rule_id"] for f in audit_cyrus(cfg)}
        self.assertIn("CYRUS-CVE-2026-47087-61910", ids)
        self.assertIn("CYRUS-ALLOW-PLAINTEXT", ids)
        self.assertIn("CYRUS-ANONYMOUS-LOGIN", ids)
        self.assertIn("CYRUS-WEAK-TLS", ids)

    def test_hardened(self):
        cfg = open("examples/hardened_imapd.conf").read()
        self.assertEqual(audit_cyrus(cfg), [])


if __name__ == "__main__":
    unittest.main()
