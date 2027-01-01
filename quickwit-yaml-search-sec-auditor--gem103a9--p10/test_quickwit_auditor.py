#!/usr/bin/env python3
import unittest
from quickwit_auditor import audit_quickwit_yaml

INSECURE_QW = """
version: 0.8
cluster_id: quickwit-default-cluster
listen_address: 0.0.0.0
default_index_root_uri: /tmp/qwdata
metastore_uri: postgresql://qw:supersecret@db.internal:5432/quickwit?sslmode=disable
rest:
  cors_allow_origins:
    - "*"
storage:
  s3:
    endpoint: http://minio.internal:9000
    access_key_id: AKIAEXAMPLE
    secret_access_key: SECRETEXAMPLE
jaeger:
  enable_endpoint: true
"""

HARDENED_QW = """
version: 0.8
cluster_id: prod-logs-eu-west-1
listen_address: 10.20.1.14
default_index_root_uri: s3://prod-quickwit-indexes/v1
metastore_uri: s3://prod-quickwit-indexes/v1
rest:
  cors_allow_origins:
    - "https://search.corp.example"
  tls:
    cert_path: /etc/quickwit/tls.crt
    key_path: /etc/quickwit/tls.key
storage:
  s3:
    endpoint: https://s3.eu-west-1.amazonaws.com
jaeger:
  enable_endpoint: false
"""

class TestQuickwitAuditor(unittest.TestCase):
    def test_insecure_quickwit_flags_all(self):
        res = audit_quickwit_yaml(INSECURE_QW)
        ids = {f["rule_id"] for f in res["findings"]}
        for r in ("QW-001", "QW-002", "QW-003", "QW-004", "QW-005", "QW-006", "QW-007", "QW-008", "QW-009"):
            self.assertIn(r, ids)
        self.assertEqual(res["score"], 0)

    def test_hardened_quickwit_clean(self):
        res = audit_quickwit_yaml(HARDENED_QW)
        self.assertEqual(res["finding_count"], 0)
        self.assertEqual(res["score"], 100)

if __name__ == "__main__":
    unittest.main()
