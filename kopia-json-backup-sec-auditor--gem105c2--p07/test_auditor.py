import json
import unittest
from auditor import audit_kopia_json

class TestKopiaAuditor(unittest.TestCase):
    def test_vulnerable(self):
        cfg = json.dumps({
            "listenAddress": "0.0.0.0:51515",
            "disableTLS": True,
            "insecureSkipVerify": True,
            "enableActions": True,
            "encryption": "NONE",
            "ui": True,
            "storage": {"type": "s3", "config": {"secretAccessKey": "hardcoded"}}
        })
        ids = {f.rule_id for f in audit_kopia_json(cfg)}
        self.assertEqual(ids, {"KP-001", "KP-002", "KP-003", "KP-004", "KP-005", "KP-006", "KP-007"})

    def test_ipv6_wildcard(self):
        cfg = json.dumps({"listenAddress": "[::]:51515"})
        ids = {f.rule_id for f in audit_kopia_json(cfg)}
        self.assertEqual(ids, {"KP-003"})

    def test_hardened(self):
        cfg = json.dumps({
            "listenAddress": "127.0.0.1:51515",
            "disableTLS": False,
            "tlsCertFile": "/etc/kopia/cert.pem",
            "tlsKeyFile": "/etc/kopia/key.pem",
            "enableActions": False,
            "encryption": "AES256-GCM-HMAC-SHA256",
            "ui": True,
            "htpasswdFile": "/etc/kopia/htpasswd",
            "storage": {"type": "s3", "config": {"bucket": "backups"}}
        })
        self.assertEqual(audit_kopia_json(cfg), [])

    def test_malformed_and_non_object(self):
        self.assertEqual(audit_kopia_json("{bad json")[0].rule_id, "KP-000")
        self.assertEqual(audit_kopia_json("null")[0].rule_id, "KP-000")
        self.assertEqual(audit_kopia_json("[]")[0].rule_id, "KP-000")

if __name__ == "__main__":
    unittest.main()
