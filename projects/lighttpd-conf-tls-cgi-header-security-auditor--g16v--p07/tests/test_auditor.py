import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_lighttpd_conf


class TestLighttpdAuditor(unittest.TestCase):
    def test_detects_multiline_cipher_protocol_maxage0_and_webdav(self):
        cfg = '''
        dir-listing.activate := "enable"
        webdav.activate = "enable"
        server.tag = "lighttpd"
        ssl.openssl.ssl-conf-cmd = (
            "Protocol" => "-ALL, +TLSv1.0",
            "CipherString" =>
                "ALL:RC4-SHA:@SECLEVEL=0",
        )
        setenv.add-response-header = (
            "Strict-Transport-Security" => "max-age=0",
            "X-Content-Type-Options" => ""
        )
        '''
        ids = {f["rule_id"] for f in audit_lighttpd_conf(cfg)}
        self.assertIn("LIGHTTPD-DIR-001", ids)
        self.assertIn("LIGHTTPD-TLS-001", ids)
        self.assertIn("LIGHTTPD-TLS-002", ids)
        self.assertIn("LIGHTTPD-INFO-001", ids)
        self.assertIn("LIGHTTPD-CGI-001", ids)
        self.assertIn("LIGHTTPD-HDR-001", ids)

    def test_hardened_lighttpd_clean(self):
        cfg = '''
        server.tag = "edge-gw"
        dir-listing.activate = "disable"
        ssl.openssl.ssl-conf-cmd = (
            "MinProtocol" => "TLSv1.3",
            "CipherString" => "HIGH:!aNULL:!MD5:!RC4:!3DES"
        )
        setenv.add-response-header = (
            "Strict-Transport-Security" => "max-age=31536000; includeSubDomains",
            "X-Content-Type-Options" => "nosniff"
        )
        '''
        self.assertEqual(audit_lighttpd_conf(cfg), [])


if __name__ == "__main__":
    unittest.main()
