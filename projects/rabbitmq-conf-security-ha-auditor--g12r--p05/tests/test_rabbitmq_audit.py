import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rabbitmq_audit import audit_rabbitmq_text


class TestRabbitMQAudit(unittest.TestCase):
    def test_insecure_conf_flags_rules(self):
        conf = """
loopback_users.guest = false # bad
listeners.tcp.default = 5672
management.tcp.port = 15672
vm_memory_high_watermark.relative = 0.95
default_pass = supersecret
"""
        rules = {f["rule"] for f in audit_rabbitmq_text(conf)}
        self.assertTrue({"RMQ001", "RMQ002", "RMQ006", "RMQ007", "RMQ008"}.issubset(rules))

    def test_hardened_conf_clean(self):
        conf = """
listeners.tcp.default = none
listeners.ssl.default = 5671
ssl_options.versions.1 = tlsv1.3
ssl_options.verify = verify_peer
ssl_options.fail_if_no_peer_cert = true
management.ssl.port = 15671
vm_memory_high_watermark.relative = 0.6
"""
        self.assertEqual(audit_rabbitmq_text(conf), [])


if __name__ == "__main__":
    unittest.main()
