import unittest
from src.auditor import audit_pdns


class TestPowerDNSAuditor(unittest.TestCase):
    def test_insecure(self):
        cfg = """# pdns_version: 5.1.5
launch=bind
autosecondary=yes
webserver=yes
webserver-address=0.0.0.0
webserver-allow-from=0.0.0.0/0
api=yes
api-key=   short # inline comment
allow-axfr-ips=0.0.0.0/0
"""
        ids = {f["rule_id"] for f in audit_pdns(cfg)}
        self.assertIn("PDNS-SA-2026-14-VERSION", ids)
        self.assertIn("PDNS-CVE-2026-123757-BIND-AUTOSEC", ids)
        self.assertIn("PDNS-CVE-2026-123758-WEBSERVER", ids)
        self.assertIn("PDNS-WEAK-API-KEY", ids)
        self.assertIn("PDNS-OPEN-AXFR", ids)

    def test_hardened(self):
        cfg = """# pdns_version: 5.1.6
launch=gpgsql
autosecondary=no
webserver=yes
webserver-address=127.0.0.1
webserver-allow-from=127.0.0.1
api=yes
api-key=SuperStrongRandomPowerDNSKey2026!
allow-axfr-ips=192.0.2.10/32
"""
        self.assertEqual(audit_pdns(cfg), [])


if __name__ == "__main__":
    unittest.main()
