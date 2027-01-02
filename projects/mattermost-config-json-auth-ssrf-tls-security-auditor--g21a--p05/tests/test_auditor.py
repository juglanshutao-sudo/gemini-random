import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_mattermost_config


class TestMattermostAuditor(unittest.TestCase):
    def test_detects_bypasses_and_hardened_clean(self):
        bad = {
            "ServiceSettings": {
                "SiteURL": "  http://chat.example.com",
                "AllowedUntrustedInternalConnections": "::1 LOCALHOST 172.16.0.0/12",
                "EnableInsecureOutgoingConnections": "true",
                "AllowCorsFrom": "*",
            },
            "TeamSettings": {"EnableOpenServer": True},
            "PasswordSettings": {"MinimumLength": 6},
        }
        ids = {f["id"] for f in audit_mattermost_config(bad)}
        self.assertTrue({"MM-SSRF-001", "MM-TLS-001", "MM-TLS-002", "MM-CORS-001", "MM-AUTH-001", "MM-AUTH-002"} <= ids)

        clean = {
            "ServiceSettings": {
                "SiteURL": "https://chat.example.com",
                "AllowedUntrustedInternalConnections": "notlocalhost.example.com 110.0.0.0/8",
                "EnableMultifactorAuthentication": True,
            },
            "PasswordSettings": {"MinimumLength": 12},
        }
        self.assertEqual(audit_mattermost_config(clean), [])


if __name__ == "__main__":
    unittest.main()
