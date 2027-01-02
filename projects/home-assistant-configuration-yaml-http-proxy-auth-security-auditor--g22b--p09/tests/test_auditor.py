import unittest, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from auditor import audit_home_assistant_yaml

class TestHomeAssistantV2(unittest.TestCase):
    def test_handles_secret_tag_and_wildcard_cidrs(self):
        yml = """homeassistant:
  latitude: !secret home_lat
  auth_providers:
    - type: trusted_networks
      trusted_networks:
        - 0.0.0.0/0
http:
  use_x_forwarded_for: true
  trusted_proxies:
    - 10.0.0.0/8
  cors_allowed_origins:
    - "https://*"
"""
        ids = {f["id"] for f in audit_home_assistant_yaml(yml)}
        self.assertIn("HA-AUTH-003", ids)
        self.assertIn("HA-AUTH-004", ids)
        self.assertIn("HA-CORS-001", ids)
        self.assertNotIn("HA-PROXY-001", ids)  # 10.0.0.0/8 is RFC1918, not 0.0.0.0/0

if __name__ == "__main__":
    unittest.main()
