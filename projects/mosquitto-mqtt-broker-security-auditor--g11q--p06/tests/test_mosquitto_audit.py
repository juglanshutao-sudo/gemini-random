import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from mosquitto_audit import audit_mosquitto_text


class TestMosquittoAudit(unittest.TestCase):
    def test_insecure_broker_config(self):
        cfg = """
allow_anonymous true
max_queued_messages 0
listener 1883 0.0.0.0
tls_version tlsv1.1
"""
        rules = {f["rule"] for f in audit_mosquitto_text(cfg)}
        for r in ("MQT001", "MQT002", "MQT003", "MQT004", "MQT005", "MQT006", "MQT007"):
            self.assertIn(r, rules)

    def test_hardened_tls_broker(self):
        cfg = """
allow_anonymous false
password_file /etc/mosquitto/passwd
acl_file /etc/mosquitto/acl
max_queued_messages 1000
listener 8883 0.0.0.0
certfile /etc/mosquitto/certs/server.crt
keyfile /etc/mosquitto/certs/server.key
tls_version tlsv1.3
max_connections 500
"""
        self.assertEqual(audit_mosquitto_text(cfg), [])


if __name__ == "__main__":
    unittest.main()
