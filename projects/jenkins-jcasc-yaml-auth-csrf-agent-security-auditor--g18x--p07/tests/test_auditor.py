import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_jcasc_yaml


class TestJCasCAuditor(unittest.TestCase):
    def test_insecure_detected(self):
        cfg = """
jenkins:
  authorizationStrategy:
    unsecured: {}
  crumbIssuer: null
  agentProtocols:
    - "JNLP2-connect"
security:
  s2m:
    masterKillSwitchDisabled: false
credentials:
  system:
    password: plain_admin_password
"""
        ids = {f["rule_id"] for f in audit_jcasc_yaml(cfg)}
        self.assertEqual(ids, {"JCASC-AUTH-001", "JCASC-CSRF-001", "JCASC-AGENT-001", "JCASC-AGENT-002", "JCASC-CRED-001"})

    def test_hardened_clean(self):
        cfg = """
jenkins:
  authorizationStrategy:
    projectMatrix:
      entries: []
  crumbIssuer:
    standard:
      excludeClientIPFromCrumb: false
  agentProtocols:
    - "JNLP4-connect"
security:
  s2m:
    masterKillSwitchDisabled: true
credentials:
  system:
    password: ${JENKINS_ADMIN_PASS}
"""
        self.assertEqual(audit_jcasc_yaml(cfg), [])


if __name__ == "__main__":
    unittest.main()
