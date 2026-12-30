import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from mongod_audit import audit_mongod_text


class TestMongodAudit(unittest.TestCase):
    def test_insecure_mongod(self):
        yml = """
net:
  bindIp: 0.0.0.0
  tls:
    mode: allowTLS
    allowInvalidCertificates: true
security:
  authorization: disabled
replication:
  replSetName: rs0
"""
        rules = {f["rule"] for f in audit_mongod_text(yml)}
        for r in ("MNG001", "MNG002", "MNG004", "MNG005", "MNG006", "MNG007"):
            self.assertIn(r, rules)

    def test_hardened_mongod(self):
        yml = """
net:
  bindIp: 127.0.0.1
  tls:
    mode: requireTLS
    certificateKeyFile: /etc/ssl/mongodb.pem
security:
  authorization: enabled
  javascriptEnabled: false
  keyFile: /etc/mongodb/keyfile
replication:
  replSetName: rs0
auditLog:
  destination: file
  path: /var/log/mongodb/audit.json
"""
        self.assertEqual(audit_mongod_text(yml), [])


if __name__ == "__main__":
    unittest.main()
