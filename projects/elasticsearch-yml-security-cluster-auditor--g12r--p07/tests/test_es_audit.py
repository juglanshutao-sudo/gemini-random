import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from es_audit import audit_es_yaml


class TestESAudit(unittest.TestCase):
    def test_catches_list_network_host_verification_none_and_cors_creds(self):
        bad = """
        xpack.security.enabled: false
        xpack.security.http.ssl.enabled: true
        xpack.security.http.ssl.verification_mode: none
        xpack.security.transport.ssl.enabled: false
        network.host: ["127.0.0.1", "0.0.0.0"]
        http.cors.enabled: true
        http.cors.allow-origin: "/*/"
        http.cors.allow-credentials: true
        """
        findings = audit_es_yaml(bad)
        rules = {f["rule"] for f in findings}
        self.assertTrue({"ELS001", "ELS003", "ELS004", "ELS005", "ELS006", "ELS008"}.issubset(rules))
        cors_f = [f for f in findings if f["rule"] == "ELS004"][0]
        self.assertEqual(cors_f["severity"], "CRITICAL")

    def test_hardened_opensearch_has_zero_false_positives(self):
        good_os = """
        plugins.security.ssl.http.enabled: true
        plugins.security.ssl.transport.enabled: true
        plugins.security.ssl.transport.enforce_hostname_verification: true
        action.destructive_requires_name: true
        """
        self.assertEqual(audit_es_yaml(good_os), [])


if __name__ == "__main__":
    unittest.main()
