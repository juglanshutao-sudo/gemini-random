import unittest
from src.auditor import audit_asterisk


class TestAsteriskAuditor(unittest.TestCase):
    def test_insecure(self):
        cfg = """; asterisk_version: 22.10.0
[transport-tcp]
type = transport
protocol = tcp
bind = 0.0.0.0:5060

[global]
allow_guest = yes

[auth100]
type = auth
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

    def test_hardened(self):
        cfg = """; asterisk_version: 22.10.1
[transport-tls]
type = transport
protocol = tls
bind = 10.10.0.5:5061

[global]
allow_guest = no

[auth100]
type = auth
password = S7r0ng#Pjsip$Auth99!

[acl]
permit = 10.10.0.0/24
"""
        self.assertEqual(audit_asterisk(cfg), [])


if __name__ == "__main__":
    unittest.main()
