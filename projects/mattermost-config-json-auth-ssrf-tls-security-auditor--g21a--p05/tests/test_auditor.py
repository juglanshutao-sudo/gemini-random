import json, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_mattermost_config


class TestMattermostAuditor(unittest.TestCase):
    def test_bad_and_good(self):
        bad = json.dumps({
            "ServiceSettings": {
                "SiteURL": "http://chat.example.com",
                "EnableInsecureOutgoingConnections": True,
                "EnableDeveloper": True,
                "AllowedUntrustedInternalConnections": "169.254.169.254 127.0.0.1",
            },
            "TeamSettings": {"EnableOpenServer": True},
            "PasswordSettings": {"MinimumLength": 6},
        })
        ids = {f["rule_id"] for f in audit_mattermost_config(bad)}
        self.assertTrue({"MM-TLS-001", "MM-TLS-002", "MM-DBG-001", "MM-SSRF-001", "MM-AUTH-001", "MM-AUTH-002"}.issubset(ids))
        good = json.dumps({
            "ServiceSettings": {
                "SiteURL": "https://chat.example.com",
                "EnableInsecureOutgoingConnections": False,
                "EnableDeveloper": False,
                "AllowedUntrustedInternalConnections": "",
            },
            "TeamSettings": {"EnableOpenServer": False},
            "PasswordSettings": {"MinimumLength": 12},
        })
        self.assertEqual(audit_mattermost_config(good), [])


if __name__ == "__main__":
    unittest.main()
