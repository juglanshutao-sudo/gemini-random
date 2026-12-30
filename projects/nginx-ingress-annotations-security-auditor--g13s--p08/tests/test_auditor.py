import unittest
from src.auditor import audit_manifests


class TestNginxIngressAuditor(unittest.TestCase):
    def test_insecure_ingress_and_cm(self):
        yml = """
apiVersion: v1
kind: ConfigMap
metadata:
  name: ingress-nginx-controller
data:
  allow-snippet-annotations: "true"
  annotations-risk-level: "Critical"
---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: web-app
  annotations:
    nginx.ingress.kubernetes.io/server-snippet: "ssl_engine /tmp/evil.so;"
    nginx.ingress.kubernetes.io/ssl-redirect: "false"
    nginx.ingress.kubernetes.io/enable-cors: "true"
    nginx.ingress.kubernetes.io/cors-allow-origin: "*"
    nginx.ingress.kubernetes.io/cors-allow-credentials: "true"
    nginx.ingress.kubernetes.io/proxy-ssl-verify: "off"
    nginx.ingress.kubernetes.io/whitelist-source-range: "0.0.0.0/0"
    nginx.ingress.kubernetes.io/auth-url: "http://169.254.169.254/latest/meta-data"
spec:
  rules:
    - host: app.example.com
"""
        ids = {f.rule_id for f in audit_manifests(yml)}
        for r in ("ING-001", "ING-002", "ING-003", "ING-004", "ING-005", "ING-006", "ING-007", "ING-008", "ING-010"):
            self.assertIn(r, ids)

    def test_hardened_ingress(self):
        yml = """
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: secure-app
  annotations:
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
    nginx.ingress.kubernetes.io/proxy-ssl-verify: "on"
    nginx.ingress.kubernetes.io/whitelist-source-range: "10.0.0.0/8"
spec:
  tls:
    - hosts: [secure.example.com]
      secretName: tls-cert
  rules:
    - host: secure.example.com
"""
        self.assertEqual(audit_manifests(yml), [])


if __name__ == "__main__":
    unittest.main()
