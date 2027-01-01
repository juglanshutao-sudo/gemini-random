import json, os, subprocess, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDITOR = os.path.join(ROOT, "src", "auditor.py")
sys.path.insert(0, os.path.join(ROOT, "src"))
from auditor import audit_config


class TestOpenBaoAuditor(unittest.TestCase):
    def test_insecure_and_hardened_cli(self):
        p = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "insecure_openbao.hcl"), "--sarif"],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        sarif = json.loads(p.stdout)
        self.assertEqual(sarif["runs"][0]["tool"]["driver"]["name"], "openbao-auditor")
        self.assertEqual(len(sarif["runs"][0]["results"]), 5)

        p2 = subprocess.run([sys.executable, AUDITOR, os.path.join(ROOT, "examples", "hardened_openbao.hcl"), "--sarif"],
                            capture_output=True, text=True)
        self.assertEqual(p2.returncode, 0)

    def test_r4_hcl_comments_urls_and_json(self):
        # Block comment must not fire; unrelated exporter must not fire
        clean = '/*\ntls_disable = 1\nopenbao_version = "2.6.1"\n*/\nimage: "my-openbao-exporter:0.1.0"\n'
        self.assertEqual(audit_config(clean), [])
        # URL with // and JSON/quoted booleans and prerelease must fire
        bad = (
            'image: "https://registry.example.com/openbao:2.6.1"\n'
            'listener "tcp" { "tls_disable": true }\n'
            'command: ["bao", "server", "--dev"]\n'
        )
        rids = {f["rule_id"] for f in audit_config(bad)}
        self.assertEqual(rids, {"BAO-001", "BAO-002", "BAO-005"})

    def test_missing_file_graceful(self):
        p = subprocess.run([sys.executable, AUDITOR, "/nonexistent/bao.hcl"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 1)


if __name__ == "__main__":
    unittest.main()
