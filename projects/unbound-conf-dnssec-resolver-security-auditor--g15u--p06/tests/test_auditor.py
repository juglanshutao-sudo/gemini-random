import json
import sys
import tempfile
from pathlib import Path
import unittest
from io import StringIO
from contextlib import redirect_stdout

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_unbound_conf, main


class TestUnboundAuditor(unittest.TestCase):
    def test_catches_redteam_bypasses(self):
        cfg = """
server:
    interface: 0.0.0.0
    access-control: 0.0.0.0/0 allow#inline-comment-bypass
    access-control: 0.0.0.0/1 allow
    access-control: 128.0.0.0/1 allow
    val-permissive-mode: yes
    tls-system-cert: no
forward-zone:
    name: "."
    forward-tls-upstream: yes
    forward-addr: 1.1.1.1@853#cloudflare-dns.com
    forward-addr: 8.8.8.8@853
remote-control:
    control-enable: yes
    control-interface: 0.0.0.0@8953
    control-use-cert: no
"""
        rids = {f["rule_id"] for f in audit_unbound_conf(cfg)}
        for expected in [
            "UNBOUND-ACL-001", "UNBOUND-ACL-002", "UNBOUND-DNSSEC-001",
            "UNBOUND-TLS-001", "UNBOUND-TLS-002", "UNBOUND-CTRL-001", "UNBOUND-CTRL-002",
        ]:
            self.assertIn(expected, rids)

    def test_hardened_unbound_clean_and_cli_sarif(self):
        cfg = """
server:
    interface: 127.0.0.1
    access-control: 127.0.0.0/8 allow
    access-control: 0.0.0.0/0 refuse
    hide-identity: yes
    hide-version: yes
    qname-minimisation: yes
    tls-system-cert: yes
forward-zone:
    name: "."
    forward-tls-upstream: yes
    forward-addr: 1.1.1.1@853#cloudflare-dns.com
"""
        self.assertEqual(audit_unbound_conf(cfg), [])
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "unbound.conf"
            p.write_text(cfg, encoding="utf-8")
            buf = StringIO()
            with redirect_stdout(buf):
                rc = main([str(p), "--format", "sarif", "--fail-on", "HIGH"])
            self.assertEqual(rc, 0)
            self.assertEqual(json.loads(buf.getvalue())["version"], "2.1.0")


if __name__ == "__main__":
    unittest.main()
