import sys, pathlib, unittest, yaml
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from k8s_sec_linter import lint_manifests


class TestK8sSecLinter(unittest.TestCase):
    def test_inherits_pod_security_context_without_false_positive(self):
        doc = yaml.safe_load("""
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
  namespace: prod
spec:
  template:
    spec:
      securityContext:
        runAsNonRoot: true
        runAsUser: 10001
      containers:
        - name: app
          image: ghcr.io/org/app:1.2.3
          securityContext:
            allowPrivilegeEscalation: false
            capabilities:
              drop: ["ALL"]
          resources:
            limits:
              cpu: "500m"
              memory: "256Mi"
""")
        self.assertEqual(lint_manifests([doc]), [])

    def test_flags_privileged_and_rbac_wildcard(self):
        docs = list(yaml.safe_load_all("""
apiVersion: v1
kind: Pod
metadata:
  name: bad
spec:
  containers:
    - name: c1
      image: nginx:latest
      securityContext:
        privileged: true
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: admin-all
rules:
  - apiGroups: ["*"]
    resources: ["*"]
    verbs: ["*"]
"""))
        rules = {f["rule"] for f in lint_manifests(docs)}
        self.assertIn("K8S-PRIVILEGED", rules)
        self.assertIn("K8S-IMAGE-LATEST", rules)
        self.assertIn("K8S-RBAC-WILDCARD", rules)


if __name__ == "__main__":
    unittest.main()
