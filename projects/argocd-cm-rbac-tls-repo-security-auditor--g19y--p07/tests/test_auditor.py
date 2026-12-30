import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_argocd_yaml


class TestArgoCDAuditor(unittest.TestCase):
    def test_insecure_and_hardened(self):
        bad = """
apiVersion: v1
kind: ConfigMap
metadata:
  name: argocd-cm
data:
  url: http://argocd.example.com
  users.anonymous.enabled: "true"
  admin.enabled: "true"
  exec.enabled: "true"
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: argocd-rbac-cm
data:
  policy.default: role:admin
"""
        ids = {f["rule_id"] for f in audit_argocd_yaml(bad)}
        self.assertTrue({"ARGOCD-AUTH-001", "ARGOCD-AUTH-002", "ARGOCD-EXEC-001", "ARGOCD-RBAC-001", "ARGOCD-URL-001"}.issubset(ids))

        good = """
apiVersion: v1
kind: ConfigMap
metadata:
  name: argocd-cm
data:
  url: https://argocd.example.com
  users.anonymous.enabled: "false"
  admin.enabled: "false"
  exec.enabled: "false"
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: argocd-rbac-cm
data:
  policy.default: role:readonly
"""
        self.assertEqual(audit_argocd_yaml(good), [])


if __name__ == "__main__":
    unittest.main()
