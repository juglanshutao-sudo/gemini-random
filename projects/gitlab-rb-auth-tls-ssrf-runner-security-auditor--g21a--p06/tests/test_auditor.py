import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_gitlab_rb


class TestGitLabAuditor(unittest.TestCase):
    def test_bad_and_good(self):
        bad = """
external_url 'http://git.example.com'
nginx['redirect_http_to_https'] = false
nginx['ssl_protocols'] = "TLSv1 TLSv1.1 TLSv1.2"
gitlab_rails['allow_local_requests_from_web_hooks_and_services'] = true
gitlab_rails['gitlab_signup_enabled'] = true
prometheus['listen_address'] = '0.0.0.0:9090'
"""
        ids = {f["rule_id"] for f in audit_gitlab_rb(bad)}
        self.assertTrue({"GL-TLS-001", "GL-TLS-002", "GL-TLS-003", "GL-SSRF-001", "GL-AUTH-001", "GL-NET-001"}.issubset(ids))
        good = """
external_url 'https://git.example.com'
nginx['redirect_http_to_https'] = true
nginx['ssl_protocols'] = "TLSv1.2 TLSv1.3"
gitlab_rails['allow_local_requests_from_web_hooks_and_services'] = false
gitlab_rails['gitlab_signup_enabled'] = false
prometheus['listen_address'] = '127.0.0.1:9090'
"""
        self.assertEqual(audit_gitlab_rb(good), [])


if __name__ == "__main__":
    unittest.main()
