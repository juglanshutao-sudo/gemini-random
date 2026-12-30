import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mongod_audit import audit_mongod_text


class TestMongodAuditV2(unittest.TestCase):
    def test_ipv6_bracket_bind_and_string_booleans(self):
        yml = """
net:
  bindIp: "127.0.0.1,[::]"
  tls:
    mode: preferTLS
    allowInvalidCertificates: "true"
security:
  authorization: enabled
  javascriptEnabled: "false"
auditLog:
  destination: file
"""
        rules = {f["rule"] for f in audit_mongod_text(yml)}
        self.assertIn("MNG002", rules)
        self.assertIn("MNG004", rules)
        self.assertIn("MNG008", rules)
        self.assertNotIn("MNG005", rules)

    def test_prefer_tls_flagged_on_loopback(self):
        yml = """
net:
  bindIp: 127.0.0.1
  tls:
    mode: preferTLS
    disabledProtocols: TLS1_0,TLS1_1
security:
  authorization: enabled
  javascriptEnabled: false
auditLog:
  destination: file
"""
        rules = {f["rule"] for f in audit_mongod_text(yml)}
        self.assertIn("MNG003", rules)
        self.assertNotIn("MNG008", rules)

    def test_legacy_require_ssl_emits_deprecation_not_critical(self):
        yml = """
net:
  bindIp: 0.0.0.0
  ssl:
    mode: requireSSL
    disabledProtocols: TLS1_0,TLS1_1
security:
  authorization: enabled
  javascriptEnabled: false
auditLog:
  destination: file
"""
        rules = {f["rule"] for f in audit_mongod_text(yml)}
        self.assertNotIn("MNG002", rules)
        self.assertIn("MNG009", rules)

    def test_hardened_mongod_clean(self):
        yml = """
net:
  bindIp: 10.0.0.5
  tls:
    mode: requireTLS
    disabledProtocols: TLS1_0,TLS1_1
security:
  authorization: enabled
  javascriptEnabled: false
  clusterAuthMode: x509
replication:
  replSetName: rs0
auditLog:
  destination: file
"""
        self.assertEqual(audit_mongod_text(yml), [])


if __name__ == "__main__":
    unittest.main()
