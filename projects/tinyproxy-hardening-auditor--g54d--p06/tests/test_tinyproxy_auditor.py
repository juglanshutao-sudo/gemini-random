import io, json, os, sys, unittest
from contextlib import redirect_stdout
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import tinyproxy_auditor as aud


class TestAuditor(unittest.TestCase):
    def setUp(self):
        self.base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.vuln = os.path.join(self.base, "fixtures", "vulnerable.conf")
        self.hard = os.path.join(self.base, "fixtures", "hardened.conf")

    def test_vulnerable_fixture_catches_findings(self):
        with open(self.vuln, encoding="utf-8") as f:
            res = aud.audit_config(f.read())
        self.assertGreaterEqual(len(res), 7)
        self.assertTrue(all("rule_id" in r and "cwe" in r and "remediation" in r for r in res))

    def test_hardened_fixture_clean(self):
        with open(self.hard, encoding="utf-8") as f:
            res = aud.audit_config(f.read())
        self.assertEqual(len(res), 0, msg=f"Unexpected findings: {res}")

    def test_cli_json_and_strict_exit_code(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = aud.main([self.vuln, "--json", "--strict"])
        self.assertEqual(rc, 2)
        payload = json.loads(buf.getvalue())
        self.assertGreaterEqual(payload["count"], 7)

        buf2 = io.StringIO()
        with redirect_stdout(buf2):
            rc2 = aud.main([self.hard, "--json", "--strict"])
        self.assertEqual(rc2, 0)
        self.assertEqual(json.loads(buf2.getvalue())["count"], 0)


if __name__ == "__main__":
    unittest.main()
