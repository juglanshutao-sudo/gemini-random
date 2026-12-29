import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from nginx_auditor import audit_nginx_conf


class TestNginxAuditor(unittest.TestCase):
    def test_detects_inheritance_alias_tls_ssrf(self):
        conf = """
        http {
            server {
                ssl_protocols TLSv1 TLSv1.2;
                add_header Strict-Transport-Security "max-age=31536000";
                add_header X-Content-Type-Options "nosniff";
                location /files {
                    alias /var/www/static/;
                    add_header Cache-Control "public";
                }
                location /proxy {
                    proxy_pass http://$arg_host/api;
                }
            }
        }
        """
        ids = {f.rule_id for f in audit_nginx_conf(conf)}
        for expected in ("NGX001", "NGX002", "NGX003", "NGX004", "NGX006"):
            self.assertIn(expected, ids)


if __name__ == "__main__":
    unittest.main()
