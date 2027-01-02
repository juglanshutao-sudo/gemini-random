import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from kafka_audit import audit_kafka_properties


class TestKafkaAudit(unittest.TestCase):
    def test_catches_colon_delimiter_sasl_plaintext_advertised_and_hostname_verify(self):
        bad = """
        listeners: INTERNAL://0.0.0.0:9092,EXTERNAL://0.0.0.0:9093
        advertised.listeners=PLAINTEXT://public.example.com:9092
        listener.security.protocol.map=INTERNAL:SASL_PLAINTEXT,EXTERNAL:SSL
        inter.broker.listener.name=INTERNAL
        allow.everyone.if.no.acl.found: true
        ssl.endpoint.identification.algorithm=
        """
        rules = {f["rule"] for f in audit_kafka_properties(bad)}
        self.assertTrue({"KFK001", "KFK002", "KFK003", "KFK004", "KFK008", "KFK009"}.issubset(rules))

    def test_hardened_properties_passes(self):
        good = """
        listeners=SASL_SSL://0.0.0.0:9093
        advertised.listeners=SASL_SSL://broker1.internal:9093
        security.inter.broker.protocol=SASL_SSL
        authorizer.class.name=org.apache.kafka.metadata.authorizer.StandardAuthorizer
        allow.everyone.if.no.acl.found=false
        ssl.client.auth=required
        ssl.endpoint.identification.algorithm=https
        unclean.leader.election.enable=false
        auto.create.topics.enable=false
        min.insync.replicas=2
        """
        self.assertEqual(audit_kafka_properties(good), [])


if __name__ == "__main__":
    unittest.main()
