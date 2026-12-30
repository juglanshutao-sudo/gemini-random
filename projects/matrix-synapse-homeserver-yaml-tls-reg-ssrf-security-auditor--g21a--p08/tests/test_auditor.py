import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_synapse_yaml


class TestSynapseAuditor(unittest.TestCase):
    def test_bad_and_good(self):
        bad = """
enable_registration: true
enable_registration_without_verification: true
federation_verify_certificates: false
url_preview_enabled: true
macaroon_secret_key: weaksecret
listeners:
  - port: 8008
    tls: false
    bind_addresses: ['0.0.0.0']
"""
        ids = {f["rule_id"] for f in audit_synapse_yaml(bad)}
        self.assertTrue({"SYN-AUTH-001", "SYN-TLS-001", "SYN-SSRF-001", "SYN-CRED-001", "SYN-NET-001"}.issubset(ids))
        good = """
enable_registration: false
federation_verify_certificates: true
url_preview_enabled: true
url_preview_ip_range_blacklist:
  - '127.0.0.0/8'
  - '169.254.0.0/16'
macaroon_secret_key: 'a_very_strong_random_macaroon_secret_32'
listeners:
  - port: 8008
    tls: false
    bind_addresses: ['127.0.0.1']
"""
        self.assertEqual(audit_synapse_yaml(good), [])


if __name__ == "__main__":
    unittest.main()
