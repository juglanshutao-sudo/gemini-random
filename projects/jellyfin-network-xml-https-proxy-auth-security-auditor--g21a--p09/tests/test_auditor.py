import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_jellyfin_network_xml


class TestJellyfinAuditor(unittest.TestCase):
    def test_bad_and_good(self):
        bad = """<NetworkConfiguration>
  <EnableRemoteAccess>true</EnableRemoteAccess>
  <RequireHttps>false</RequireHttps>
  <EnableHttps>false</EnableHttps>
  <EnableUPnP>true</EnableUPnP>
  <KnownProxies><string>0.0.0.0/0</string></KnownProxies>
</NetworkConfiguration>"""
        ids = {f["rule_id"] for f in audit_jellyfin_network_xml(bad)}
        self.assertTrue({"JF-TLS-001", "JF-NET-001", "JF-PROXY-001"}.issubset(ids))
        good = """<NetworkConfiguration>
  <EnableRemoteAccess>true</EnableRemoteAccess>
  <RequireHttps>true</RequireHttps>
  <EnableHttps>true</EnableHttps>
  <EnableUPnP>false</EnableUPnP>
  <KnownProxies><string>127.0.0.1</string></KnownProxies>
</NetworkConfiguration>"""
        self.assertEqual(audit_jellyfin_network_xml(good), [])


if __name__ == "__main__":
    unittest.main()
