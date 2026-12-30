import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
from prom_audit import audit_prometheus_yaml


def test_insecure_prom_and_alertmanager():
    cfg = """
groups:
  - name: api
    rules:
      - alert: HighErrorRate
        expr: rate(http_requests_total{job=~".*"}[30s]) > 0.05
route:
  receiver: missing_rec
receivers:
  - name: ops
    webhook_configs:
      - url: http://alerts.internal.example.com/hook
    slack_configs:
      - api_url: https://hooks.slack.com/services/T000/B000/SECRET
"""
    ids = {f["id"] for f in audit_prometheus_yaml(cfg, scrape_interval_s=30)}
    assert {"PRM001", "PRM002", "PRM003", "PRM004", "PRM005", "PRM006", "PRM007", "PRM008", "PRM009"}.issubset(ids), ids


def test_hardened_prom_and_alertmanager():
    cfg = """
groups:
  - name: api
    rules:
      - alert: HighErrorRate
        expr: rate(http_requests_total{job="api"}[5m]) > 0.05
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "API 5xx rate > 5%"
route:
  group_by: ["alertname", "service"]
  receiver: ops
receivers:
  - name: ops
    webhook_configs:
      - url: https://alerts.example.com/hook
"""
    assert audit_prometheus_yaml(cfg, scrape_interval_s=30) == []


if __name__ == "__main__":
    test_insecure_prom_and_alertmanager()
    test_hardened_prom_and_alertmanager()
    print("P09 tests passed!")
