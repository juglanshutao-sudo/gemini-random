import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from keycloak_audit import audit_keycloak_text


class TestKeycloakAudit(unittest.TestCase):
    def test_insecure_keycloak_flags_all(self):
        conf = """
http-enabled=true
hostname-strict=false
db=dev-file
db-password=changeme
metrics-enabled=true
"""
        rules = {f["rule"] for f in audit_keycloak_text(conf)}
        self.assertTrue({"KCL001", "KCL002", "KCL003", "KCL004", "KCL005", "KCL006"}.issubset(rules))

    def test_hardened_keycloak_clean(self):
        conf = """
http-enabled=false
hostname=auth.example.com
hostname-strict=true
db=postgres
db-password=${KC_DB_PASSWORD}
https-certificate-file=/etc/keycloak/tls.crt
https-certificate-key-file=/etc/keycloak/tls.key
http-management-port=9000
metrics-enabled=true
"""
        self.assertEqual(audit_keycloak_text(conf), [])


if __name__ == "__main__":
    unittest.main()
