import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_ha_yaml


class TestHAAuditor(unittest.TestCase):
    def test_detects_risky_ha(self):
        cfg = """
http:
  use_x_forwarded_for: true
  trusted_proxies:
    - 0.0.0.0/0
  ip_ban_enabled: false
  cors_allowed_origins:
    - "*"
homeassistant:
  auth_providers:
    - type: trusted_networks
      allow_bypass_login: true
"""
        ids = {f["id"] for f in audit_ha_yaml(cfg)}
        self.assertEqual(ids, {"HA-PROXY-001", "HA-AUTH-001", "HA-CORS-001", "HA-AUTH-002"})


if __name__ == "__main__":
    unittest.main()
