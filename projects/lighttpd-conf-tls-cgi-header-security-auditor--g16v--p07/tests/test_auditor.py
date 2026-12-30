import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_lighttpd_conf


class TestLighttpdAuditor(unittest.TestCase):
    def test_detects_insecure_lighttpd(self):
        cfg = """
        server.modules += ( "mod_cgi" )
        dir-listing.activate = "enable"
        ssl.use-sslv3 = "enable"
        ssl.openssl.ssl-conf-cmd = (
            "MinProtocol" => "TLSv1.0",
            "CipherString" => "ALL:RC4-SHA"
        )
        """
        rids = {f["rule_id"] for f in audit_lighttpd_conf(cfg)}
        for expected in ["LIGHTTPD-DIR-001", "LIGHTTPD-TLS-001", "LIGHTTPD-TLS-002", "LIGHTTPD-INFO-001", "LIGHTTPD-CGI-001", "LIGHTTPD-HDR-001"]:
            self.assertIn(expected, rids)

    def test_hardened_lighttpd_clean(self):
        cfg = """
        server.tag = "web"
        dir-listing.activate = "disable"
        ssl.openssl.ssl-conf-cmd = (
            "MinProtocol" => "TLSv1.3",
            "CipherString" => "ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384"
        )
        setenv.add-response-header = (
            "Strict-Transport-Security" => "max-age=63072000; includeSubDomains",
            "X-Content-Type-Options" => "nosniff"
        )
        """
        self.assertEqual(audit_lighttpd_conf(cfg), [])


if __name__ == "__main__":
    unittest.main()
