import unittest
from src.auditor import audit_cupsd


class TestCupsAuditor(unittest.TestCase):
    def test_insecure_and_hardened(self):
        with open("examples/insecure_cupsd.conf", encoding="utf-8") as f:
            ids = {x["rule_id"] for x in audit_cupsd(f.read())}
        self.assertIn("CUPS-CVE-2026-107888-34980", ids)
        with open("examples/hardened_cupsd.conf", encoding="utf-8") as f:
            self.assertEqual(audit_cupsd(f.read()), [])

    def test_v2_non631_and_allow_from_all(self):
        cfg = "Port 8631\nListen 0.0.0.0\nAllow from all\n"
        ids = {x["rule_id"] for x in audit_cupsd(cfg)}
        self.assertIn("CUPS-NETWORK-LISTEN-631", ids)
        self.assertIn("CUPS-BROAD-ALLOW-ACL", ids)


if __name__ == "__main__":
    unittest.main()
