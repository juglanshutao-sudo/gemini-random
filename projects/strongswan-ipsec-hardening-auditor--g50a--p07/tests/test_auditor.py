import unittest
from src.auditor import audit_strongswan


class TestStrongSwanAuditor(unittest.TestCase):
    def test_insecure(self):
        cfg = """# strongswan_version: 6.0.5
connections {
  vpn {
    version = 1
    proposals = aes128-sha1-modp1024
    remote { auth = eap-sim }
  }
}
secrets {
  ike-1 { secret = "weakpsk" }
}
"""
        ids = {f["rule_id"] for f in audit_strongswan(cfg)}
        self.assertIn("STRONGSWAN-CVE-2026-132819", ids)
        self.assertIn("STRONGSWAN-CVE-2026-35330-35334", ids)
        self.assertIn("STRONGSWAN-EAP-SIM-AKA", ids)
        self.assertIn("STRONGSWAN-IKEV1-LEGACY", ids)
        self.assertIn("STRONGSWAN-WEAK-PROPOSAL", ids)
        self.assertIn("STRONGSWAN-WEAK-PSK", ids)

    def test_hardened(self):
        cfg = """# strongswan_version: 6.2.0
connections {
  vpn {
    version = 2
    proposals = aes256gcm16-prfsha384-ecp384
    remote { auth = pubkey }
  }
}
"""
        self.assertEqual(audit_strongswan(cfg), [])


    def test_v2_version0_and_sha1_96(self):
        cfg = "# strongswan_version: 6.2.0\nconnections { v { version = 0\n proposals = aes128-sha1_96-modp2048\n remote { auth = eap_sim } } }\n"
        ids = {f["rule_id"] for f in audit_strongswan(cfg)}
        self.assertIn("STRONGSWAN-IKEV1-LEGACY", ids)
        self.assertIn("STRONGSWAN-WEAK-PROPOSAL", ids)
        self.assertIn("STRONGSWAN-EAP-SIM-AKA", ids)


if __name__ == "__main__":
    unittest.main()
