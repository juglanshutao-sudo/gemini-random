import unittest
from openapi_diff import diff_openapi


class TestOpenAPIDiff(unittest.TestCase):
    def test_detects_breaking_changes(self):
        old = {
            "openapi": "3.0.3",
            "paths": {
                "/users": {
                    "get": {
                        "parameters": [{"name": "limit", "in": "query", "required": False}],
                        "responses": {
                            "200": {"content": {"application/json": {"schema": {
                                "type": "object",
                                "properties": {
                                    "id": {"type": "integer"},
                                    "status": {"type": "string", "enum": ["active", "pending", "archived"]},
                                }
                            }}}}
                        }
                    },
                    "delete": {}
                }
            }
        }
        new = {
            "openapi": "3.0.3",
            "paths": {
                "/users": {
                    "get": {
                        "parameters": [{"name": "limit", "in": "query", "required": True}],
                        "responses": {
                            "200": {"content": {"application/json": {"schema": {
                                "type": "object",
                                "properties": {
                                    "id": {"type": "string"},
                                    "status": {"type": "string", "enum": ["active"]},
                                }
                            }}}}
                        }
                    }
                }
            }
        }
        rep = diff_openapi(old, new)
        self.assertEqual(rep["status"], "FAIL")
        kinds = {c["kind"] for c in rep["breaking_changes"]}
        self.assertIn("METHOD_REMOVED", kinds)
        self.assertIn("NEW_REQUIRED_PARAM", kinds)
        self.assertIn("RESPONSE_TYPE_DRIFT", kinds)
        self.assertIn("ENUM_NARROWED", kinds)

    def test_additive_path_passes(self):
        old = {"paths": {"/health": {"get": {}}}}
        new = {"paths": {"/health": {"get": {}}, "/metrics": {"get": {}}}}
        rep = diff_openapi(old, new)
        self.assertEqual(rep["status"], "PASS")
        self.assertEqual(len(rep["non_breaking_changes"]), 1)


if __name__ == "__main__":
    unittest.main()
