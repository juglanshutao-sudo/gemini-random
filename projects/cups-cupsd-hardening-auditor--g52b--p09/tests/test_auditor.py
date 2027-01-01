import unittest
from src.auditor import audit_cupsd


class TestCupsAuditor(unittest.TestCase):
    def test_insecure(self):
        cfg = open("examples/insecure_cupsd.conf").read()
        ids = {f["rule_id"] for f in audit_cupsd(cfg)}
        self.assertIn("CUPS-CVE-2026-107888-34980", ids)
        self.assertIn("CUPS-NETWORK-LISTEN-631", ids)
        self.assertIn("CUPS-BROWSING-ENABLED", ids)
        self.assertIn("CUPS-BROAD-ALLOW-ACL", ids)

    def test_hardened(self):
        cfg = open("examples/hardened_cupsd.conf").read()
        self.assertEqual(audit_cupsd(cfg), [])


if __name__ == "__main__":
    unittest.main()
