import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from kafka_audit import audit_kafka_text


class TestKafkaAudit(unittest.TestCase):
    def test_insecure_kafka_flags_all(self):
        props = """
listeners=PLAINTEXT://0.0.0.0:9092
allow.everyone.if.no.acl.found=true
unclean.leader.election.enable=true
min.insync.replicas=1
ssl.enabled.protocols=TLSv1.1,TLSv1.2
"""
        rules = {f["rule"] for f in audit_kafka_text(props)}
        self.assertTrue({"KFK001", "KFK002", "KFK003", "KFK004", "KFK005", "KFK006", "KFK007"}.issubset(rules))

    def test_hardened_kafka_clean(self):
        props = """
listeners=SASL_SSL://10.0.0.5:9093
authorizer.class.name=org.apache.kafka.metadata.authorizer.StandardAuthorizer
allow.everyone.if.no.acl.found=false
unclean.leader.election.enable=false
auto.create.topics.enable=false
min.insync.replicas=2
ssl.enabled.protocols=TLSv1.2,TLSv1.3
"""
        self.assertEqual(audit_kafka_text(props), [])


if __name__ == "__main__":
    unittest.main()
