import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from keycloak_audit import audit_keycloak_conf


class TestKeycloakAudit(unittest.TestCase):
    def test_catches_legacy_proxy_h2_weak_tls_and_inline_comment(self):
        bad = """
        http-enabled=true#bypass
        proxy=edge
        hostname-strict=false#bypass
        db=h2
        https-protocols=TLSv1,TLSv1.1
        http-management-scheme=http
        db-password=supersecret
        """
        rules = {f["rule"] for f in audit_keycloak_conf(bad)}
        self.assertTrue({"KCL001", "KCL002", "KCL003", "KCL004", "KCL005", "KCL006", "KCL007", "KCL008"}.issubset(rules))

    def test_hardened_conf_passes(self):
        good = """
        http-enabled=true
        proxy-headers=xforwarded
        hostname=auth.example.com
        hostname-strict=true
        db=postgres
        db-password=${env:KC_DB_PASSWORD}
        https-protocols=TLSv1.3,TLSv1.2
        http-management-scheme=https
        """
        self.assertEqual(audit_keycloak_conf(good), [])


if __name__ == "__main__":
    unittest.main()
