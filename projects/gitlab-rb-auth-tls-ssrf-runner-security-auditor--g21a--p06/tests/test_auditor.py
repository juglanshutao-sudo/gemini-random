import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_gitlab_rb


class TestGitlabAuditor(unittest.TestCase):
    def test_detects_ruby_variants_and_ignores_block_comments(self):
        cfg = """
=begin
external_url 'http://commented.example.com'
=end
external_url('http://git.example.com')
gitlab_rails['allow_local_requests_from_web_hooks_and_services'] = True
nginx[ 'redirect_http_to_https' ] = false
nginx['ssl_protocols'] = 'TLSv1,TLSv1.1'
prometheus['listen_address'] = '*:9090'
gitlab_runner['privileged'] = true
"""
        ids = {f["id"] for f in audit_gitlab_rb(cfg)}
        self.assertEqual(ids, {"GL-TLS-001", "GL-SSRF-001", "GL-TLS-002", "GL-TLS-003", "GL-NET-001", "GL-RUNNER-001"})
        clean = "external_url 'https://git.example.com'\nnginx['ssl_protocols'] = 'TLSv1.2 TLSv1.3'\n"
        self.assertEqual(audit_gitlab_rb(clean), [])


if __name__ == "__main__":
    unittest.main()
