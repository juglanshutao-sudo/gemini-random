import json, os, subprocess, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDITOR = os.path.join(ROOT, "src", "auditor.py")
sys.path.insert(0, os.path.join(ROOT, "src"))
from auditor import audit_config


class TestRabbitMQAuditor(unittest.TestCase):
    def test_insecure_and_hardened_cli(self):
        p = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "insecure_rabbitmq.conf"), "--sarif"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertEqual(len(json.loads(p.stdout)["runs"][0]["results"]), 4)
        p2 = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "hardened_rabbitmq.conf"), "--sarif"], capture_output=True, text=True)
        self.assertEqual(p2.returncode, 0)
        self.assertEqual(len(json.loads(p2.stdout)["runs"][0]["results"]), 0)

    def test_r4_active_version_ipv6_inline_comments_and_quotes(self):
        cfg = """
rabbitmq_version = 4.0.22-pre1
RABBITMQ_STREAM_MANAGEMENT
loopback_users.guest = false # insecure
management.tcp.ip = ::0 # bind all
default_pass = "123456789012" # 12 chars quoted
"""
        ids = {f["rule_id"] for f in audit_config(cfg)}
        self.assertEqual(ids, {"RMQ-001", "RMQ-002", "RMQ-003", "RMQ-004"})
        # Commented mention must NOT trigger RMQ-001
        self.assertEqual(audit_config("# rabbitmq_version: 4.0.21\n# Disabled rabbitmq_stream_management\n"), [])


if __name__ == "__main__":
    unittest.main()
