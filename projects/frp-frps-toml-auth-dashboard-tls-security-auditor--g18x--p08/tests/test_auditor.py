import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_frps_toml, to_sarif


class TestFrpsAuditorV2(unittest.TestCase):
    def test_red_team_bypasses_caught(self):
        cfg = """
bindPort = 7000
allowPorts = [{ start = 1, end = 65535 }]
[auth]
method = "oidc"
[webServer]
addr = "0.0.0.0:7500"
password = "Str0ng!Dashboard#Password99"
[sshTunnelGateway]
bindPort = 2200
authorizedKeysFile = "   "
"""
        ids = {f["rule_id"] for f in audit_frps_toml(cfg)}
        self.assertEqual(ids, {"FRP-AUTH-001", "FRP-TLS-001", "FRP-DASH-001", "FRP-PORT-001", "FRP-SSH-001"})
        self.assertEqual(to_sarif(audit_frps_toml(cfg), "frps.toml")["version"], "2.1.0")

    def test_hardened_clean(self):
        cfg = """
bindPort = 7000
allowPorts = [{ start = 10000, end = 10050 }]
[auth]
method = "token"
token = "S3cur3_Frp_Token_AtLeast_24Chars!"
[transport.tls]
force = true
[webServer]
addr = "127.0.0.1"
port = 7500
user = "ops_admin"
password = "Str0ng!Dashboard#Password99"
[webServer.tls]
certFile = "/etc/frp/tls.crt"
keyFile = "/etc/frp/tls.key"
"""
        self.assertEqual(audit_frps_toml(cfg), [])


if __name__ == "__main__":
    unittest.main()
