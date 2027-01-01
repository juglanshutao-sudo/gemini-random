import unittest
from src.auditor import audit_frr


class TestFRRAuditor(unittest.TestCase):
    def test_insecure(self):
        cfg = """frr version 10.6.0
no service password-encryption
router bgp 65001
 no bgp ebgp-requires-policy
 neighbor 192.0.2.2 remote-as 65002
"""
        ids = {f["rule_id"] for f in audit_frr(cfg)}
        self.assertIn("FRR-CVE-2026-37459-BGP-NHC-DOS", ids)
        self.assertIn("FRR-BGP-NO-EBGP-POLICY", ids)
        self.assertIn("FRR-NO-PASSWORD-ENCRYPTION", ids)
        self.assertIn("FRR-BGP-UNAUTH-PEER", ids)
        self.assertIn("FRR-BGP-NO-MAX-PREFIX", ids)

    def test_hardened(self):
        cfg = """frr version 10.7.0
service password-encryption
router bgp 65001
 bgp ebgp-requires-policy
 neighbor 192.0.2.2 remote-as 65002
 neighbor 192.0.2.2 password StrongBgpKey99
 address-family ipv4 unicast
  neighbor 192.0.2.2 maximum-prefix 1000
 exit-address-family
"""
        self.assertEqual(audit_frr(cfg), [])


if __name__ == "__main__":
    unittest.main()
