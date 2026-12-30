import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_prometheus_yml


class TestPrometheusAuditor(unittest.TestCase):
    def test_bad_and_good(self):
        bad = """
scrape_configs:
  - job_name: app
    scheme: http
    tls_config:
      insecure_skip_verify: true
    basic_auth:
      username: prom
      password: superSecretPassword
    static_configs:
      - targets: ['10.0.1.5:9100']
remote_write:
  - url: http://metrics.internal:9009/api/v1/push
    oauth2:
      client_id: prom
      client_secret: rawOAuthSecret
"""
        ids = {f["rule_id"] for f in audit_prometheus_yml(bad)}
        self.assertTrue({"PROM-TLS-001", "PROM-TLS-002", "PROM-CRED-001", "PROM-CRED-004", "PROM-RW-001"}.issubset(ids))

        good = """
scrape_configs:
  - job_name: app
    scheme: https
    tls_config:
      insecure_skip_verify: false
    basic_auth:
      username: prom
      password_file: /etc/prometheus/secrets/prom_pw
    static_configs:
      - targets: ['10.0.1.5:9100']
remote_write:
  - url: https://metrics.internal/api/v1/push
    authorization:
      credentials_file: /etc/prometheus/secrets/rw_token
"""
        self.assertEqual(audit_prometheus_yml(good), [])


if __name__ == "__main__":
    unittest.main()
