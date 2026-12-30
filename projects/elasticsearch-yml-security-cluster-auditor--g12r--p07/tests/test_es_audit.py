import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from es_audit import audit_elasticsearch_text


class TestElasticsearchAudit(unittest.TestCase):
    def test_insecure_es_flags_all(self):
        yml = """
network.host: 0.0.0.0
discovery.type: single-node
xpack.security.enabled: false
http.cors.enabled: true
http.cors.allow-origin: "*"
"""
        rules = {f["rule"] for f in audit_elasticsearch_text(yml)}
        self.assertTrue({"ELS001", "ELS002", "ELS003", "ELS004", "ELS005", "ELS006"}.issubset(rules))

    def test_hardened_es_clean(self):
        yml = """
network.host: 10.0.1.10
xpack:
  security:
    enabled: true
    http:
      ssl:
        enabled: true
    transport:
      ssl:
        enabled: true
action.destructive_requires_name: true
"""
        self.assertEqual(audit_elasticsearch_text(yml), [])


if __name__ == "__main__":
    unittest.main()
