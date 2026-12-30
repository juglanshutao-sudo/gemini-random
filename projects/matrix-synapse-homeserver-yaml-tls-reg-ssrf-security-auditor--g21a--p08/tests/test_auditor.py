import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_synapse_yaml


class TestSynapseAuditor(unittest.TestCase):
    def test_detects_yaml_type_cidr_and_ipv6_bypasses(self):
        cfg = """
enable_registration: 'true'
enable_registration_without_verification: 'true'
federation_verify_certificates: 'false'
allow_guest_access: true
url_preview_ip_range_blacklist: ['192.0.2.1/32']
macaroon_secret_key: '                '
listeners:
  - port: 8008
    bind_addresses: '0:0:0:0:0:0:0:0'
"""
        ids = {f["id"] for f in audit_synapse_yaml(cfg)}
        self.assertEqual(ids, {"SYN-AUTH-001", "SYN-TLS-001", "SYN-AUTH-002", "SYN-SSRF-001", "SYN-CRYPTO-001", "SYN-NET-001"})


if __name__ == "__main__":
    unittest.main()
