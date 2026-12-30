import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mosquitto_audit import audit_mosquitto_text


class TestMosquittoAuditV2(unittest.TestCase):
    def test_inline_comments_stripped(self):
        conf = """
allow_anonymous true # temp debug
listener 1883 127.0.0.1 # local only
max_connections 200 # cap
"""
        rules = {f["rule"] for f in audit_mosquitto_text(conf)}
        self.assertIn("MQT001", rules)
        self.assertNotIn("MQT002", rules)
        self.assertNotIn("MQT006", rules)

    def test_legacy_global_bind_address_exposed(self):
        conf = """
bind_address 0.0.0.0
allow_anonymous false
max_queued_bytes 0
"""
        rules = {f["rule"] for f in audit_mosquitto_text(conf)}
        self.assertIn("MQT002", rules)
        self.assertIn("MQT004", rules)
        self.assertIn("MQT007", rules)

    def test_mtls_and_auth_plugin_accepted_and_ws_advisory(self):
        conf = """
per_listener_settings true
listener 8883 0.0.0.0
certfile /etc/mosquitto/certs/server.crt
keyfile /etc/mosquitto/certs/server.key
cafile /etc/mosquitto/certs/ca.crt
require_certificate true
acl_file /etc/mosquitto/acl
tls_version tlsv1.3
max_connections 500

listener 9001 0.0.0.0
protocol websockets
certfile /etc/mosquitto/certs/server.crt
keyfile /etc/mosquitto/certs/server.key
auth_plugin /usr/lib/mosquitto_go_auth.so
max_connections 100
"""
        rules = {f["rule"] for f in audit_mosquitto_text(conf)}
        self.assertNotIn("MQT004", rules)
        self.assertNotIn("MQT005", rules)
        self.assertIn("MQT008", rules)


if __name__ == "__main__":
    unittest.main()
