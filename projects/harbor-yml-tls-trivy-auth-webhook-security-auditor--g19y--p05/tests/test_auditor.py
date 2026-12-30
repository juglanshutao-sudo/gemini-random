import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_harbor_yaml, to_sarif


class TestHarborAuditor(unittest.TestCase):
    def test_insecure_and_hardened(self):
        bad = """
hostname: reg.example.com
harbor_admin_password: Harbor12345
external_url: http://reg.example.com
internal_tls:
  enabled: false
database:
  password: root123
trivy:
  insecure: true
"""
        ids = {f["rule_id"] for f in audit_harbor_yaml(bad)}
        self.assertTrue({"HARBOR-TLS-001", "HARBOR-AUTH-001", "HARBOR-TLS-002", "HARBOR-DB-001", "HARBOR-TRIVY-001", "HARBOR-URL-001"}.issubset(ids))
        sarif = to_sarif("harbor-security-auditor", audit_harbor_yaml(bad), "harbor.yml")
        self.assertEqual(sarif["version"], "2.1.0")

        good = """
hostname: reg.example.com
external_url: https://reg.example.com
https:
  port: 443
  certificate: /etc/harbor/tls.crt
  private_key: /etc/harbor/tls.key
harbor_admin_password: S3cure!Harbor#Prod2026
internal_tls:
  enabled: true
  dir: /etc/harbor/internal_tls
database:
  password: Db#StrongPassword2026
trivy:
  insecure: false
"""
        self.assertEqual(audit_harbor_yaml(good), [])


if __name__ == "__main__":
    unittest.main()
