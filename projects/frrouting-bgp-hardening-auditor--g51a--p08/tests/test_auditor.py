import unittest
from src.auditor import audit_frr


class TestFRRAuditor(unittest.TestCase):
    def test_v2_peer_group_and_prerelease_and_no_password(self):
        cfg_ok = """frr version 10.7.0
service password-encryption
router bgp 65001
 bgp ebgp-requires-policy
 neighbor UPSTREAM peer-group
 neighbor UPSTREAM password StrongKey99
 neighbor 198.51.100.1 peer-group UPSTREAM
 neighbor 198.51.100.1 remote-as 65002
 address-family ipv4 unicast
  neighbor UPSTREAM maximum-prefix 500
 exit-address-family
"""
        self.assertEqual(audit_frr(cfg_ok), [])
        cfg_bad = """frr version 10.7.0-rc1
service password-encryption
router bgp 65001
 bgp ebgp-requires-policy
 neighbor 198.51.100.1 remote-as 65002
 neighbor 198.51.100.1 password Key1
 no neighbor 198.51.100.1 password
"""
        ids = {f["rule_id"] for f in audit_frr(cfg_bad)}
        self.assertIn("FRR-CVE-2026-37459-BGP-NHC-DOS", ids)
        self.assertIn("FRR-BGP-UNAUTH-PEER", ids)


if __name__ == "__main__":
    unittest.main()
