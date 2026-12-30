import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_prometheus_yml, to_sarif


class TestPrometheusAuditor(unittest.TestCase):
    def test_v2_rules_and_bypasses(self):
        bad = """
scrape_configs:
  - job_name: app
    scheme: http
    tls_config:
      insecure_skip_verify: "true"
    basic_auth:
      username: prom
      password: superSecretPassword
    relabel_configs:
      - target_label: __scheme__
        replacement: http
      - target_label: __address__
        replacement: 169.254.169.254:80
    http_sd_configs:
      - url: http://sd.internal/targets
    static_configs:
      - targets: [' 10.0.1.5:9100 ']
remote_write:
  - url: https://metrics.internal/api/v1/push
    tls_config: {}
"""
        findings = audit_prometheus_yml(bad)
        ids = {f["rule_id"] for f in findings}
        self.assertTrue({"PROM-TLS-001", "PROM-TLS-002", "PROM-CRED-001", "PROM-RELABEL-001", "PROM-RELABEL-002", "PROM-SD-001", "PROM-RW-002"}.issubset(ids))
        sarif = to_sarif("prometheus-yml-auditor", findings, "prometheus.yml")
        self.assertEqual(sarif["version"], "2.1.0")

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
    tls_config:
      cert_file: /etc/prometheus/tls/client.crt
      key_file: /etc/prometheus/tls/client.key
"""
        self.assertEqual(audit_prometheus_yml(good), [])


if __name__ == "__main__":
    unittest.main()
