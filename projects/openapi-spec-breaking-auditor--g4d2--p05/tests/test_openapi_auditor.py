import sys, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from openapi_auditor import audit_single_spec, diff_specs


class TestOpenAPIAuditor(unittest.TestCase):
    def test_security_regression_separated_from_client_breaking(self):
        old = {
            "openapi": "3.1.0",
            "servers": [{"url": "https://api.example.com"}],
            "components": {"securitySchemes": {"oauth": {"type": "oauth2"}, "key": {"type": "apiKey", "in": "header"}}},
            "paths": {"/orders": {"get": {"security": [{"oauth": ["orders:read"]}]}}},
        }
        new = {
            "openapi": "3.1.0",
            "servers": [{"url": "http://api.example.com"}],
            "components": {"securitySchemes": {"oauth": {"type": "oauth2"}, "key": {"type": "apiKey", "in": "query"}}},
            "paths": {"/orders": {"get": {"security": [{}]}}},
        }
        findings = diff_specs(old, new)
        rules = {f["rule"] for f in findings}
        self.assertIn("SEC-DOWNGRADE-HTTP", rules)
        self.assertIn("SEC-APIKEY-HEADER-TO-QUERY", rules)
        self.assertIn("SEC-ANONYMOUS-ADDED", rules)
        anon = next(f for f in findings if f["rule"] == "SEC-ANONYMOUS-ADDED")
        self.assertEqual(anon["breaking_severity"], "info")
        self.assertEqual(anon["security_impact"], "weakens")

    def test_nested_components_property_not_false_positive(self):
        spec = {
            "openapi": "3.1.0",
            "components": {
                "securitySchemes": {"bearerAuth": {"type": "http", "scheme": "bearer"}},
                "schemas": {"Widget": {"properties": {"components": {"type": "object"}}}},
            },
            "paths": {"/ping": {"get": {"security": [{}]}}},
        }
        self.assertEqual(audit_single_spec(spec), [])


if __name__ == "__main__":
    unittest.main()
