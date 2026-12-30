import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_harbor_yaml


class TestHarborAuditorV2(unittest.TestCase):
    def test_redteam_bypasses_and_null_safety(self):
        bypass = """
hostname: reg.example.com
external_url: "  HTTP://reg.example.com"
harbor_admin_password: "  Harbor12345_placeholder  "
internal_tls:
  enabled: "false"
trivy:
  insecure: "false"
webhook:
  endpoint: http://internal-hook.local/cb
"""
        ids = {f["rule_id"] for f in audit_harbor_yaml(bypass)}
        self.assertIn("HARBOR-TLS-002", ids)
        self.assertIn("HARBOR-URL-001", ids)
        self.assertIn("HARBOR-AUTH-001", ids)
        self.assertIn("HARBOR-WEBHOOK-001", ids)
        self.assertNotIn("HARBOR-TRIVY-001", ids)  # "false" string must NOT FP

        # external_url: null + external_database valid hardened config
        good = """
hostname: reg.example.com
external_url: null
https:
  certificate: /etc/harbor/tls.crt
  private_key: /etc/harbor/tls.key
harbor_admin_password: S3cure!Harbor#Prod2026
internal_tls:
  enabled: true
external_database:
  host: pg.internal
  password: ExtDb#Strong2026!
trivy:
  insecure: "false"
"""
        self.assertEqual(audit_harbor_yaml(good), [])


if __name__ == "__main__":
    unittest.main()
