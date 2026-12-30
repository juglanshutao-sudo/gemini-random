import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_jellyfin_network_xml


class TestJellyfinAuditor(unittest.TestCase):
    def test_xxe_namespace_and_proxy_checks(self):
        xxe = '<!DOCTYPE foo [<!ENTITY xxe "true">]><NetworkConfiguration><EnableRemoteAccess>&xxe;</EnableRemoteAccess></NetworkConfiguration>'
        self.assertEqual(audit_jellyfin_network_xml(xxe)[0]["id"], "JF-XML-001")
        ns_xml = """<NetworkConfiguration xmlns="http://jellyfin.org/net">
  <enableRemoteAccess>true</enableRemoteAccess>
  <RequireHttps>false</RequireHttps>
  <knownProxies><string>0.0.0.0/1</string><string>10.0.0.0/8</string></knownProxies>
  <RemoteIPFilter><string>   </string></RemoteIPFilter>
</NetworkConfiguration>"""
        ids = {f["id"] for f in audit_jellyfin_network_xml(ns_xml)}
        self.assertTrue({"JF-TLS-001", "JF-PROXY-001", "JF-NET-002"} <= ids)
        hardened_rp = '<NetworkConfiguration><EnableRemoteAccess>true</EnableRemoteAccess><RequireHttps>true</RequireHttps><EnableHttps>false</EnableHttps><KnownProxies><string>127.0.0.1</string></KnownProxies><RemoteIPFilter><string>192.168.1.0/24</string></RemoteIPFilter></NetworkConfiguration>'
        self.assertEqual(audit_jellyfin_network_xml(hardened_rp), [])


if __name__ == "__main__":
    unittest.main()
