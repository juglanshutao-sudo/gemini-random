import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_sonar_properties


class TestSonarAuditor(unittest.TestCase):
    def test_insecure_and_hardened(self):
        bad = """
sonar.forceAuthentication=false
sonar.jdbc.password=myPlainDbPass
ldap.bindPassword=ldapSecret123
sonar.web.host=0.0.0.0
sonar.core.serverBaseURL=http://sonar.example.com
"""
        ids = {f["rule_id"] for f in audit_sonar_properties(bad)}
        self.assertTrue({"SONAR-AUTH-001", "SONAR-CRYPTO-001", "SONAR-CRED-001", "SONAR-CRED-002", "SONAR-NET-001", "SONAR-TLS-001"}.issubset(ids))

        good = """
sonar.forceAuthentication=true
sonar.auth.jwtBase64Hs256Secret=dGhpcyBpcyBhIHZlcnkgc3Ryb25nIGJhc2U2NCBqd3Qgc2VjcmV0
sonar.web.host=127.0.0.1
sonar.core.serverBaseURL=https://sonar.example.com
"""
        self.assertEqual(audit_sonar_properties(good), [])


if __name__ == "__main__":
    unittest.main()
