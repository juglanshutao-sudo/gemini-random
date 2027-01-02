import unittest
from src.auditor import audit_tomcat


class TestTomcatAuditor(unittest.TestCase):
    def test_insecure_sample(self):
        xml = """<!-- tomcat_version: 11.0.29 -->
<Server port="8005" shutdown="SHUTDOWN">
  <Service name="Catalina">
    <Connector port="8009" protocol="AJP/1.3" address="0.0.0.0" secretRequired="false" />
    <Engine name="Catalina">
      <Realm className="org.apache.catalina.realm.JNDIRealm" authentication="CRAM-MD5" />
    </Engine>
  </Service>
</Server>"""
        ids = {f["rule_id"] for f in audit_tomcat(xml)}
        self.assertIn("TOMCAT-CVE-2026-136824", ids)
        self.assertIn("TOMCAT-SHUTDOWN-WEAK", ids)
        self.assertIn("TOMCAT-CVE-2026-103119-AJP", ids)
        self.assertIn("TOMCAT-CVE-2026-101296-JNDI", ids)

    def test_prerelease_boundary(self):
        xml = '<Server port="-1"><Service name="C"></Service></Server>'
        ids = {f["rule_id"] for f in audit_tomcat(xml, version_override="11.0.30-M1")}
        self.assertIn("TOMCAT-CVE-2026-136824", ids)

    def test_hardened(self):
        xml = """<!-- tomcat_version: 11.0.30 -->
<Server port="-1" shutdown="Disabled">
  <Service name="Catalina">
    <Connector port="8443" protocol="org.apache.coyote.http11.Http11NioProtocol" address="127.0.0.1" SSLEnabled="true" scheme="https" />
  </Service>
</Server>"""
        self.assertEqual(audit_tomcat(xml), [])


    def test_v2_ajp_default_loopback_and_whitespace_secretreq(self):
        # Default AJP address is 127.0.0.1 in Tomcat 10/11, so secure secret + omitted address should pass
        ok_xml = '<!-- tomcat_version: 11.0.30 --><Server port="-1"><Service name="C"><Connector port="8009" protocol="AJP/1.3" secretRequired="true" secret="VeryLongAjpSecret2026" /></Service></Server>'
        self.assertEqual(audit_tomcat(ok_xml), [])
        bad_xml = '<!-- tomcat_version: 11.0.30 --><Server port="-1"><Service name="C"><Connector port="8009" protocol="AJP/1.3" secretRequired=" false " /></Service></Server>'
        self.assertIn("TOMCAT-CVE-2026-103119-AJP", {f["rule_id"] for f in audit_tomcat(bad_xml)})


if __name__ == "__main__":
    unittest.main()
