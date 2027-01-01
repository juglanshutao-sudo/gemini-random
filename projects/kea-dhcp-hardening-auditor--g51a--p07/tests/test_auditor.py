import unittest
from src.auditor import audit_kea


class TestKeaAuditor(unittest.TestCase):
    def test_insecure(self):
        cfg = """# kea_version: 2.6.4
{
  "Control-agent": {
    "http-host": "0.0.0.0",
    "http-port": 8000
  },
  "Dhcp4": {
    "hooks-libraries": [
      {
        "library": "/usr/lib/kea/hooks/libdhcp_ha.so",
        "parameters": {
          "high-availability": [
            {"peers": [{"name": "p1", "url": "http://10.0.0.2:8001/"}]}
          ]
        }
      }
    ]
  }
}
"""
        ids = {f["rule_id"] for f in audit_kea(cfg)}
        self.assertIn("KEA-CVE-2026-3608-SOCKET-OVERFLOW", ids)
        self.assertIn("KEA-CTRL-AGENT-WILDCARD-HOST", ids)
        self.assertIn("KEA-CTRL-AGENT-NO-AUTH", ids)
        self.assertIn("KEA-CTRL-AGENT-NO-MTLS", ids)
        self.assertIn("KEA-HA-PLAINTEXT-PEER", ids)

    def test_hardened(self):
        cfg = """# kea_version: 2.6.5
{
  "Control-agent": {
    "http-host": "127.0.0.1",
    "http-port": 8000,
    "cert-file": "/etc/kea/server.crt",
    "key-file": "/etc/kea/server.key",
    "cert-required": true,
    "authentication": {"type": "basic", "clients": [{"user": "ops", "password-file": "/etc/kea/pw"}]}
  }
}
"""
        self.assertEqual(audit_kea(cfg), [])


if __name__ == "__main__":
    unittest.main()
