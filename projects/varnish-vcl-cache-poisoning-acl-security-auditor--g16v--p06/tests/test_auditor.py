import json, sys, tempfile
from pathlib import Path
import unittest
from io import StringIO
from contextlib import redirect_stdout

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_varnish_vcl, main


class TestVarnishAuditor(unittest.TestCase):
    def test_detects_purge_poisoning_and_auth_cache(self):
        vcl = """
        vcl 4.1;
        sub vcl_recv {
            if (req.method == "PURGE") { return (purge); }
            set req.http.X-Forwarded-For = req.http.X-Forwarded-For + ", " + client.ip;
            set req.http.Host = req.http.X-Forwarded-Host;
            unset req.http.Authorization;
        }
        """
        rids = {f["rule_id"] for f in audit_varnish_vcl(vcl)}
        for expected in ["VARNISH-ACL-001", "VARNISH-POISON-001", "VARNISH-POISON-002", "VARNISH-CACHE-001", "VARNISH-INFO-001"]:
            self.assertIn(expected, rids)

    def test_hardened_vcl_clean(self):
        vcl = """
        vcl 4.1;
        acl purge_acl { "127.0.0.1"; }
        sub vcl_recv {
            unset req.http.X-Forwarded-Host;
            if (req.method == "PURGE") {
                if (!client.ip ~ purge_acl) { return (synth(405, "Not allowed")); }
                return (purge);
            }
        }
        sub vcl_deliver {
            unset resp.http.X-Varnish;
            unset resp.http.Via;
            unset resp.http.Server;
        }
        """
        self.assertEqual(audit_varnish_vcl(vcl), [])


if __name__ == "__main__":
    unittest.main()
