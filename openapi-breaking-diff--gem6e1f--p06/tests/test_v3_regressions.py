import unittest
from openapi_diff import diff_openapi

class TestOpenAPIDiffV3(unittest.TestCase):
    def test_ref_params_request_body_and_nested_response(self):
        old = {
            "components": {
                "parameters": {"Tenant": {"name": "X-Tenant", "in": "header", "required": False}},
                "schemas": {
                    "Req": {"type": "object", "required": ["name"], "properties": {"name": {"type": "string"}}},
                    "Profile": {"type": "object", "properties": {"email": {"type": "string"}}},
                    "Resp": {"type": "object", "properties": {"profile": {"$ref": "#/components/schemas/Profile"}}},
                },
            },
            "paths": {
                "/users": {
                    "post": {
                        "parameters": [{"$ref": "#/components/parameters/Tenant"}],
                        "requestBody": {"required": False, "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Req"}}}},
                        "responses": {"202": {"content": {"application/json": {"schema": {"$ref": "#/components/schemas/Resp"}}}}},
                    }
                }
            },
        }
        new = {
            "components": {
                "parameters": {"Tenant": {"name": "X-Tenant", "in": "header", "required": True}},
                "schemas": {
                    "Req": {"type": "object", "required": ["name", "org_id"], "properties": {"name": {"type": "string"}, "org_id": {"type": "string"}}},
                    "Profile": {"type": "object", "properties": {}},
                    "Resp": {"type": "object", "properties": {"profile": {"$ref": "#/components/schemas/Profile"}}},
                },
            },
            "paths": {
                "/users": {
                    "post": {
                        "parameters": [{"$ref": "#/components/parameters/Tenant"}],
                        "requestBody": {"required": True, "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Req"}}}},
                        "responses": {"202": {"content": {"application/json": {"schema": {"$ref": "#/components/schemas/Resp"}}}}},
                    }
                }
            },
        }
        rep = diff_openapi(old, new)
        kinds = {c["kind"] for c in rep["breaking_changes"]}
        self.assertIn("NEW_REQUIRED_PARAM", kinds)
        self.assertIn("NEW_REQUIRED_REQUEST_BODY", kinds)
        self.assertIn("NEW_REQUIRED_REQUEST_FIELD", kinds)
        self.assertIn("RESPONSE_PROP_REMOVED", kinds)

if __name__ == "__main__":
    unittest.main()
