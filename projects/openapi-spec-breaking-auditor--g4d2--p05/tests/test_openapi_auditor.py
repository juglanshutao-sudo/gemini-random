import sys, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from openapi_auditor import audit_single_spec, diff_specs


class TestOpenAPIAuditorV2(unittest.TestCase):
    def test_null_security_and_ref_param_breaking(self):
        old = {"openapi": "3.1.0", "paths": {"/items": {"get": {"security": [{"auth": []}]}}},
               "components": {"securitySchemes": {"auth": {"type": "http", "scheme": "bearer"}}}}
        new = {"openapi": "3.1.0",
               "components": {"securitySchemes": {"auth": {"type": "http", "scheme": "bearer"}},
                              "parameters": {"ReqId": {"name": "x-req-id", "in": "header", "required": True}}},
               "paths": {"/items": {"get": {"security": None, "parameters": [{"$ref": "#/components/parameters/ReqId"}]}}}}
        rules = {f["rule"] for f in diff_specs(old, new)}
        self.assertIn("BRK-NEW-REQUIRED-PARAM", rules)
        self.assertIn("SEC-ANONYMOUS-ADDED", rules)

    def test_nested_components_not_false_positive(self):
        spec = {"openapi": "3.1.0", "components": {"securitySchemes": {"b": {"type": "http", "scheme": "bearer"}},
                "schemas": {"W": {"properties": {"components": {"type": "object"}}}}},
                "paths": {"/ping": {"get": {"security": [{}]}}}}
        self.assertEqual(audit_single_spec(spec), [])


if __name__ == "__main__":
    unittest.main()
