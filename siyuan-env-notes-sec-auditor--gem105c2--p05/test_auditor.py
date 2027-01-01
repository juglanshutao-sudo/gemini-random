import unittest
from auditor import audit_siyuan_env, parse_dotenv

class TestSiYuanAuditor(unittest.TestCase):
    def test_quote_aware_hash_and_escaped_quotes(self):
        env = parse_dotenv('SIYUAN_ACCESS_AUTH_CODE="Abc\\"#1234567890XYZ" # trailing\nPUID=1000\n')
        self.assertEqual(env["SIYUAN_ACCESS_AUTH_CODE"], 'Abc"#1234567890XYZ')
        self.assertEqual(audit_siyuan_env('SIYUAN_ACCESS_AUTH_CODE="Abc\\"#1234567890XYZ"\nPUID=1000\nSIYUAN_BIND_ADDR=127.0.0.1:6806\nSIYUAN_PUBLIC_URL=https://notes.example.com\n'), [])

    def test_vulnerable_config(self):
        cfg = "SIYUAN_ACCESS_AUTH_CODE=123456\nSIYUAN_ACCESS_AUTH_CODE_BYPASS=true\nPUID=0\nSIYUAN_LISTEN=0.0.0.0:6806\nSIYUAN_PUBLIC_URL=http://localhost.evil.com\n"
        ids = {f.rule_id for f in audit_siyuan_env(cfg)}
        self.assertEqual(ids, {"SY-002", "SY-003", "SY-004", "SY-005", "SY-006"})

    def test_invalid_url_and_weak_code(self):
        cfg = "SIYUAN_ACCESS_AUTH_CODE=changeme\nSIYUAN_PUBLIC_URL=not-a-valid-url\n"
        ids = {f.rule_id for f in audit_siyuan_env(cfg)}
        self.assertEqual(ids, {"SY-002", "SY-007"})

if __name__ == "__main__":
    unittest.main()
