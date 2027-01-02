import sys, pathlib, unittest, yaml
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from k8s_sec_linter import lint_manifests


class TestK8sSecLinterV2(unittest.TestCase):
    def test_catches_runAsUser_zero_hostIPC_capAdd_and_ephemeral(self):
        doc = yaml.safe_load("""
apiVersion: v1
kind: Pod
metadata: { name: tricky }
spec:
  hostIPC: true
  securityContext: { runAsNonRoot: true }
  containers:
    - name: app
      image: app:1.0
      securityContext:
        runAsUser: 0
        allowPrivilegeEscalation: false
        capabilities: { drop: ["ALL"], add: ["SYS_ADMIN"] }
      resources: { limits: { cpu: "100m", memory: "128Mi" } }
  ephemeralContainers:
    - name: dbg
      image: busybox:latest
      securityContext: { privileged: true }
""")
        rules = {f["rule"] for f in lint_manifests([doc])}
        self.assertIn("K8S-HOST-NS", rules)
        self.assertIn("K8S-RUN-AS-ROOT", rules)
        self.assertIn("K8S-CAP-ADD-DISALLOWED", rules)
        self.assertIn("K8S-PRIVILEGED", rules)


if __name__ == "__main__":
    unittest.main()
