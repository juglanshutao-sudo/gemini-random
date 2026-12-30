import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_sonar_properties


class TestSonarAuditorV2(unittest.TestCase):
    def test_redteam_bypasses_and_aes_gcm_no_fp(self):
        bypass = """
sonar.forceAuthentication false
sonar.jdbc.password=${lowercase_literal_secret}
sonar.jdbc.url=jdbc:postgresql://db:5432/sonar?user=sonar&password=inlinePlain
ldap.url=ldap://ldap.example.com:389
sonar.web.host=::ffff:0.0.0.0
sonar.core.serverBaseURL=HTTP://sonar.example.com
sonar.auth.jwtBase64Hs256Secret=!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
"""
        ids = {f["rule_id"] for f in audit_sonar_properties(bypass)}
        self.assertTrue({"SONAR-AUTH-001", "SONAR-CRYPTO-001", "SONAR-CRED-001", "SONAR-CRED-003", "SONAR-LDAP-001", "SONAR-NET-001", "SONAR-TLS-001"}.issubset(ids))

        good = """
sonar.forceAuthentication=true
sonar.jdbc.password={aes-gcm}AbCdEf1234567890==
ldap.bindPassword=${LDAP_BIND_PASSWORD}
ldap.url=ldaps://ldap.example.com:636
sonar.auth.jwtBase64Hs256Secret=dGhpcyBpcyBhIHZlcnkgc3Ryb25nIGJhc2U2NCBqd3Qgc2VjcmV0
sonar.web.host=127.0.0.1
sonar.core.serverBaseURL=https://sonar.example.com
"""
        self.assertEqual(audit_sonar_properties(good), [])


if __name__ == "__main__":
    unittest.main()
