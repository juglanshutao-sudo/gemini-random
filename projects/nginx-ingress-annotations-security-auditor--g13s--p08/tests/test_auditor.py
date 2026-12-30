import unittest
from src.auditor import audit_manifests, to_sarif, main


class TestNginxIngressAuditorV2(unittest.TestCase):
    def test_yaml_unquoted_off_multicors_and_gcp_metadata(self):
        yml = """
apiVersion: v1
kind: ConfigMap
metadata:
  name: ingress-nginx-controller
data:
  allow-snippet-annotations: true
---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: redteam-app
  annotations:
    nginx.ingress.kubernetes.io/proxy-ssl-verify: off
    nginx.ingress.kubernetes.io/ssl-redirect: false
    nginx.ingress.kubernetes.io/enable-cors: true
    nginx.ingress.kubernetes.io/cors-allow-origin: "https://a.com, https://*.evil.com"
    nginx.ingress.kubernetes.io/cors-allow-credentials: true
    nginx.ingress.kubernetes.io/modsecurity-snippet: "include /etc/passwd;"
    nginx.ingress.kubernetes.io/auth-url: "http://metadata.google.internal/computeMetadata/v1/"
spec:
  rules:
    - host: app.example.com
"""
        findings = audit_manifests(yml)
        ids = {f.rule_id for f in findings}
        for r in ("ING-001", "ING-003", "ING-004", "ING-005", "ING-006", "ING-008", "ING-010"):
            self.assertIn(r, ids)
        self.assertEqual(to_sarif(findings)["version"], "2.1.0")

    def test_hardened_and_cli_error(self):
        yml = """
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: secure-app
  annotations:
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
    nginx.ingress.kubernetes.io/proxy-ssl-verify: "on"
spec:
  tls:
    - hosts: [secure.example.com]
      secretName: tls-cert
  rules:
    - host: secure.example.com
"""
        self.assertEqual(audit_manifests(yml), [])
        self.assertEqual(main(["/nonexistent/ingress.yaml"]), 2)


if __name__ == "__main__":
    unittest.main()
