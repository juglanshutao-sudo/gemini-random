import unittest
from src.auditor import audit_dropbear


class TestDropbearAuditor(unittest.TestCase):
    def test_insecure(self):
        cfg = open("examples/insecure_dropbear.conf").read()
        ids = {f["rule_id"] for f in audit_dropbear(cfg)}
        self.assertIn("DROPBEAR-CVE-2026-146431-159628", ids)
        self.assertIn("DROPBEAR-ECDSA-TIMING-RISK", ids)
        self.assertIn("DROPBEAR-REMOTE-PORT-FWD", ids)
        self.assertIn("DROPBEAR-ROOT-PASSWORD", ids)

    def test_hardened(self):
        cfg = open("examples/hardened_dropbear.conf").read()
        self.assertEqual(audit_dropbear(cfg), [])


if __name__ == "__main__":
    unittest.main()
