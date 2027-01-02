import unittest
from src.auditor import audit_asterisk


class TestAsteriskAuditor(unittest.TestCase):
    def test_insecure(self):
        cfg = """; asterisk_version: 22.10.0
[transport-tcp]
protocol = tcp
[global]
allow_guest = yes
[auth100]
password = asterisk
[acl]
permit = 0.0.0.0/0
"""
        ids = {f["rule_id"] for f in audit_asterisk(cfg)}
        self.assertIn("ASTERISK-CVE-2026-57187-PJSIP-UAF", ids)
        self.assertIn("ASTERISK-PLAINTEXT-SIP-TRANSPORT", ids)
        self.assertIn("ASTERISK-ALLOW-GUEST", ids)
        self.assertIn("ASTERISK-WEAK-AUTH-PASSWORD", ids)
        self.assertIn("ASTERISK-OPEN-ACL-PERMIT", ids)

    def test_hardened_and_v2_cert_quoted(self):
        cfg = """; asterisk_version: 20.7-cert11
[transport-tls]
protocol = "tls"
[global]
allow_guest = no
[auth100]
password = aaaaa\;bbbbbbbbbbbbbb
"""
        self.assertEqual(audit_asterisk(cfg), [])
        self.assertIn("ASTERISK-PLAINTEXT-SIP-TRANSPORT", {f["rule_id"] for f in audit_asterisk('[t]\nprotocol = "udp"')})


if __name__ == "__main__":
    unittest.main()
