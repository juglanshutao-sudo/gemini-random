import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_loki_yaml, to_sarif


class TestLokiAuditorV2(unittest.TestCase):
    def test_red_team_quoted_and_fallback_caught(self):
        cfg = """
auth_enabled: "false"
server:
  http_tls_config: {insecure_skip_verify: true}
  grpc_tls_config: {cert_file: ""}
limits_config:
  reject_old_samples: "false"
  ingestion_rate_mb: "1000"
compactor:
  retention_enabled: "false"
storage_config:
  aws:
    secret_access_key: ${LOKI_S3_SECRET:-AKIA_HARDCODED_SECRET}
    password: "   AKIA_SPACE_PREFIX"
"""
        ids = {f["rule_id"] for f in audit_loki_yaml(cfg)}
        self.assertEqual(ids, {"LOKI-AUTH-001", "LOKI-TLS-001", "LOKI-LIMIT-001", "LOKI-RET-001", "LOKI-CRED-001"})
        self.assertEqual(to_sarif(audit_loki_yaml(cfg), "loki.yaml")["version"], "2.1.0")

    def test_hardened_clean(self):
        cfg = """
auth_enabled: true
server:
  http_tls_config: {cert_file: /etc/loki/tls.crt, key_file: /etc/loki/tls.key}
  grpc_tls_config: {cert_file: /etc/loki/tls.crt, key_file: /etc/loki/tls.key}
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
