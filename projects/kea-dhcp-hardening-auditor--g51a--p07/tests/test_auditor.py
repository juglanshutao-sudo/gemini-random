import unittest
from src.auditor import audit_kea


class TestKeaAuditor(unittest.TestCase):
    def test_v2_jsonc_and_malformed_ha_and_prerelease(self):
        cfg = """// kea_version: 2.6.5-rc1
{
  /* block comment */
  "Control-agent": {
    "http-host": "0.0.0.0",
    "authentication": {"type": "basic", "clients": []}
  },
  "Dhcp4": {"hooks-libraries": [{"library": "libdhcp_ha.so", "parameters": null}]}
}
"""
        ids = {f["rule_id"] for f in audit_kea(cfg)}
        self.assertIn("KEA-CVE-2026-3608-SOCKET-OVERFLOW", ids)
        self.assertIn("KEA-CTRL-AGENT-WILDCARD-HOST", ids)
        self.assertIn("KEA-CTRL-AGENT-NO-AUTH", ids)
        self.assertNotIn("KEA-INVALID-JSON", ids)
        # 2.7.0 dev branch flagged
        self.assertIn("KEA-CVE-2026-3608-SOCKET-OVERFLOW", {f["rule_id"] for f in audit_kea("{}", "2.7.0")})

    def test_hardened(self):
        cfg = """# kea_version: 2.6.5
{
  "Control-agent": {
    "http-host": "127.0.0.1",
    "cert-file": "/etc/kea/s.crt",
    "key-file": "/etc/kea/s.key",
    "cert-required": true,
    "authentication": {"type": "basic", "clients": [{"user": "ops"}]}
  }
}
"""
        self.assertEqual(audit_kea(cfg), [])


if __name__ == "__main__":
    unittest.main()
