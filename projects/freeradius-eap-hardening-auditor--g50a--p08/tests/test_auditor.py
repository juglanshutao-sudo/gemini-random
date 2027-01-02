import unittest
from src.auditor import audit_freeradius


class TestFreeRADIUSAuditor(unittest.TestCase):
    def test_insecure(self):
        cfg = """# freeradius_version: 3.2.7
eap {
  default_eap_type = fast
  fast {
    cipher_list = "HIGH"
  }
  sim {
  }
}
client any {
  ipaddr = 0.0.0.0/0
  secret = testing123
}
"""
        ids = {f["rule_id"] for f in audit_freeradius(cfg)}
        self.assertIn("FREERADIUS-VERSION-OLD", ids)
        self.assertIn("FREERADIUS-CVE-2026-127029-EAP-SIM", ids)
        self.assertIn("FREERADIUS-CVE-2026-127030-EAP-FAST", ids)
        self.assertIn("FREERADIUS-OPEN-CLIENT-SUBNET", ids)
        self.assertIn("FREERADIUS-WEAK-SHARED-SECRET", ids)

    def test_hardened(self):
        cfg = """# freeradius_version: 3.2.8
eap {
  default_eap_type = tls
  # fast { }
  # sim { }
}
client corp_ap {
  ipaddr = 10.10.20.0/24
  secret = "VeryStrongCorpRadiusSecret2026!"
}
"""
        self.assertEqual(audit_freeradius(cfg), [])


    def test_v2_quoted_eap_and_singleline_client(self):
        cfg = '# freeradius_version: 3.2.8\neap { default_eap_type = "sim" }\nclient any { ipaddr = 0.0.0.0 secret = testing123 }\n'
        ids = {f["rule_id"] for f in audit_freeradius(cfg)}
        self.assertIn("FREERADIUS-CVE-2026-127029-EAP-SIM", ids)
        self.assertIn("FREERADIUS-OPEN-CLIENT-SUBNET", ids)
        self.assertIn("FREERADIUS-WEAK-SHARED-SECRET", ids)


if __name__ == "__main__":
    unittest.main()
