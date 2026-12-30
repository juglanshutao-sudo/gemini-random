import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
from prom_audit import audit_prometheus_yaml


def test_nested_parens_rate_and_nested_routes_and_evil_localhost():
    cfg = """
groups:
  - name: api
    rules:
      - alert: HighErrorRate
        expr: rate(http_requests_total{job=~"(a|b)"}[10s]) > 0.05
route:
  group_by: ["alertname"]
  receiver: ops
  routes:
    - receiver: nonexistent_sub
receivers:
  - name: ops
    webhook_configs:
      - url: http://127.0.0.1.evil.com/hook
        http_config:
          bearer_token: hardcode_tok
"""
    ids = {f["id"] for f in audit_prometheus_yaml(cfg, scrape_interval_s=30)}
    assert {"PRM001", "PRM002", "PRM004", "PRM005", "PRM007", "PRM008", "PRM009"}.issubset(ids), ids


def test_malformed_yaml():
    res = audit_prometheus_yaml("a: [1, 2")
    assert res and res[0]["id"] == "PRM000"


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
    test_nested_parens_rate_and_nested_routes_and_evil_localhost()
    test_malformed_yaml()
    test_hardened_prom_and_alertmanager()
    print("P09 V2 tests passed!")
