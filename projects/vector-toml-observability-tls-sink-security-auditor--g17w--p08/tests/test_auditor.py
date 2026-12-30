import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_vector_toml


class TestVectorAuditor(unittest.TestCase):
    def test_detects_exposed_api_tls_disable_and_secrets(self):
        cfg = '''
        [api]
        enabled = true
        address = "0.0.0.0:8686"
        playground = true

        [sinks.es]
        type = "elasticsearch"
        endpoints = ["http://es.prod.internal:9200"]
        api_key = "hardcoded-key-123"
        [sinks.es.tls]
        verify_certificate = false
        verify_hostname = false
        '''
        ids = {f["rule_id"] for f in audit_vector_toml(cfg)}
        self.assertIn("VECTOR-API-001", ids)
        self.assertIn("VECTOR-TLS-001", ids)
        self.assertIn("VECTOR-SINK-001", ids)
        self.assertIn("VECTOR-CRED-001", ids)

    def test_hardened_vector_clean(self):
        cfg = '''
        [api]
        enabled = true
        address = "127.0.0.1:8686"
        playground = false

        [sinks.es]
        type = "elasticsearch"
        endpoints = ["https://es.prod.internal:9200"]
        api_key = "${ES_API_KEY}"
        [sinks.es.tls]
        verify_certificate = true
        verify_hostname = true
        '''
        self.assertEqual(audit_vector_toml(cfg), [])


if __name__ == "__main__":
    unittest.main()
