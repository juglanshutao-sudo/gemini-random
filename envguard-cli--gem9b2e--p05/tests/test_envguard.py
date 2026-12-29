import unittest
import envguard


class TestEnvGuard(unittest.TestCase):
    def test_missing_and_secret_detection(self):
        ex = "DB_URL=\nAPI_KEY=\nPORT=8080\n"
        tg = "DB_URL=postgres://localhost/app\nAPI_KEY=sk_live_99aBcDeFgHiJkLmNoPqR12\nEXTRA=1\n"
        rep = envguard.audit_env(ex, tg)
        self.assertEqual(rep["status"], "FAIL")
        self.assertEqual(rep["missing_keys"], ["PORT"])
        self.assertEqual(rep["extra_keys"], ["EXTRA"])
        self.assertEqual(len(rep["secret_leaks"]), 1)

    def test_clean_pass_and_url_no_false_positive(self):
        ex = "PORT=8080\nMODE=dev\nAUTH_CALLBACK_URL=\n"
        tg = "PORT=8080 # prod port\nMODE=prod\nAUTH_CALLBACK_URL=https://prod.example.com/oauth/callback/v2/return\n"
        rep = envguard.audit_env(ex, tg)
        self.assertEqual(rep["status"], "PASS")
        self.assertEqual(rep["secret_leaks"], [])
        self.assertEqual(envguard.parse_env(tg)["PORT"], "8080")

    def test_fail_on_placeholder_flag(self):
        ex = "API_KEY=changeme\n"
        tg = "API_KEY=changeme\n"
        rep_soft = envguard.audit_env(ex, tg, fail_on_placeholder=False)
        rep_strict = envguard.audit_env(ex, tg, fail_on_placeholder=True)
        self.assertEqual(rep_soft["status"], "PASS")
        self.assertEqual(rep_strict["status"], "FAIL")
        self.assertIn("EnvGuard Audit Report", envguard.format_markdown(rep_strict))


if __name__ == "__main__":
    unittest.main()
