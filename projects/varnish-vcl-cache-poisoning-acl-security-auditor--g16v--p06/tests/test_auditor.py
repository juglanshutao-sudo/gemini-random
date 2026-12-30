import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_varnish_vcl


class TestVarnishAuditor(unittest.TestCase):
    def test_detects_regex_purge_wildcard_acl_cross_header_and_cookie_strip(self):
        vcl = '''
        acl bad_purge { "0.0.0.0"/0; }
        sub vcl_recv {
            if (req.method ~ "^(PURGE|BAN)$") { return (purge); }
            unset req.http.X-Forwarded-Host;
            if (req.http.X-Original-URL) { set req.url = req.http.X-Original-URL; }
            unset req.http.Cookie;
        }
        sub vcl_deliver { set resp.http.X-Cache = "HIT"; }
        '''
        ids = {f["rule_id"] for f in audit_varnish_vcl(vcl)}
        self.assertIn("VARNISH-ACL-001", ids)
        self.assertIn("VARNISH-POISON-001", ids)
        self.assertIn("VARNISH-CACHE-001", ids)
        self.assertIn("VARNISH-INFO-001", ids)

    def test_hardened_vcl_with_nested_braces_and_prefix_acl_clean(self):
        vcl = '''
        acl purge_acl { "127.0.0.1"; }
        sub vcl_recv {
            if (client.ip ~ purge_acl && req.method == "PURGE") { return (purge); }
            unset req.http.X-Forwarded-Host;
            set req.http.X-Forwarded-For = client.ip;
        }
        sub vcl_deliver {
            if (obj.hits > 0) { set resp.http.X-Cache = "HIT"; }
            unset resp.http.X-Varnish;
            unset resp.http.Via;
            unset resp.http.Server;
        }
        '''
        self.assertEqual(audit_varnish_vcl(vcl), [])


if __name__ == "__main__":
    unittest.main()
