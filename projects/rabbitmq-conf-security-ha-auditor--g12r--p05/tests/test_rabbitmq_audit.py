import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from rabbitmq_audit import audit_rabbitmq_conf


class TestRabbitMQAudit(unittest.TestCase):
    def test_catches_bypasses_and_inline_comments(self):
        bad = """
        loopback_users.guest = false#inline
        listeners.tcp.default = none
        listeners.tcp.1 = 0.0.0.0:5672
        listeners.ssl.default = 5671
        ssl_options.versions.1 = tlsv1.1#bypass
        ssl_options.verify = verify_peer
        ssl_options.fail_if_no_peer_cert = true
        management.tcp.port = 15672
        management.ssl.port = 15671
        vm_memory_high_watermark.relative = nan
        cluster_partition_handling = ignore
        """
        rules = {f["rule"] for f in audit_rabbitmq_conf(bad)}
        self.assertTrue({"RMQ001", "RMQ002", "RMQ003", "RMQ006", "RMQ007", "RMQ009", "RMQ010"}.issubset(rules))

    def test_hardened_conf_with_env_placeholder_passes(self):
        good = """
        listeners.tcp.default = none
        listeners.ssl.default = 5671
        ssl_options.cacertfile = /etc/rmq/ca.pem
        ssl_options.certfile = /etc/rmq/cert.pem
        ssl_options.keyfile = /etc/rmq/key.pem
        ssl_options.versions.1 = tlsv1.3
        ssl_options.verify = verify_peer
        ssl_options.fail_if_no_peer_cert = true
        management.ssl.port = 15671
        vm_memory_high_watermark.relative = 0.6
        default_pass = $(env:RMQ_PASS)
        cluster_partition_handling = pause_minority
        """
        self.assertEqual(audit_rabbitmq_conf(good), [])


if __name__ == "__main__":
    unittest.main()
