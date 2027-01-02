import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_argocd_yaml


class TestArgoCDAuditorV2(unittest.TestCase):
    def test_redteam_bypasses_and_scoping(self):
        bypass = """
apiVersion: v1
kind: ConfigMap
metadata:
  name: argocd-cm
data:
  url: "HTTP://argocd.example.com"
  users.anonymous.enabled: "yes"
  admin.enabled: "false"
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: argocd-rbac-cm
data:
  policy.default: role:readonly
  policy.csv: |
    g, system:authenticated, role:admin
---
apiVersion: v1
kind: Secret
metadata:
  name: repo-cred
stringData:
  url: http://git.internal/repo.git
  insecure: "true"
"""
        ids = {f["rule_id"] for f in audit_argocd_yaml(bypass)}
        self.assertTrue({"ARGOCD-AUTH-001", "ARGOCD-URL-001", "ARGOCD-RBAC-002", "ARGOCD-REPO-001"}.issubset(ids))

        # Unrelated Secret named argocd-cm must NOT trigger ConfigMap admin.enabled FP
        unrelated = """
apiVersion: v1
kind: Secret
metadata:
  name: argocd-cm
stringData:
  url: https://git.example.com/repo.git
"""
        self.assertEqual(audit_argocd_yaml(unrelated), [])


if __name__ == "__main__":
    unittest.main()
