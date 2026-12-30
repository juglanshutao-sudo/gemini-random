import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_loki_yaml


class TestLokiAuditor(unittest.TestCase):
    def test_insecure_detected(self):
        cfg = """
auth_enabled: false
server:
  http_listen_port: 3100
limits_config:
  reject_old_samples: false
  ingestion_rate_mb: 1000
storage_config:
  aws:
    secret_access_key: AKIA_HARDCODED_SECRET
"""
        ids = {f["rule_id"] for f in audit_loki_yaml(cfg)}
        self.assertEqual(ids, {"LOKI-AUTH-001", "LOKI-TLS-001", "LOKI-LIMIT-001", "LOKI-CRED-001"})

    def test_hardened_clean(self):
        cfg = """
auth_enabled: true
server:
  http_tls_config:
    cert_file: /etc/loki/tls.crt
    key_file: /etc/loki/tls.key
  grpc_tls_config:
    cert_file: /etc/loki/tls.crt
    key_file: /etc/loki/tls.key
limits_config:
  reject_old_samples: true
  ingestion_rate_mb: 16
storage_config:
  aws:
    secret_access_key: ${LOKI_S3_SECRET}
"""
        self.assertEqual(audit_loki_yaml(cfg), [])


if __name__ == "__main__":
    unittest.main()
