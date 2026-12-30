import os, sys, tempfile, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
import auditor

class TestListmonkAuditor(unittest.TestCase):
    def test_vulnerable_smtp_cookie_port(self):
        with tempfile.TemporaryDirectory() as d:
            envp = os.path.join(d, ".env")
            compp = os.path.join(d, "docker-compose.yml")
            open(envp, "w").write("LISTMONK_ADMIN_PASSWORD=admin\nLISTMONK_db__password=\nLISTMONK_db__ssl_mode=disable\nLISTMONK_app__public_archive=true\nLISTMONK_smtp__tls_type=NONE\nLISTMONK_app__cookie_secure=false\n")
            open(compp, "w").write("""services:
  listmonk:
    image: listmonk/listmonk:v6.0.0
    ports: ["9000:9000"]
""")
            res = auditor.audit(envp, compp)
            ids = {f["rule_id"] for f in res["findings"]}
            for req in ("LMONK-001", "LMONK-002", "LMONK-003", "LMONK-004", "LMONK-005", "LMONK-006", "LMONK-007", "LMONK-008"):
                self.assertIn(req, ids)

    def test_hardened(self):
        with tempfile.TemporaryDirectory() as d:
            envp = os.path.join(d, ".env")
            compp = os.path.join(d, "docker-compose.yml")
            open(envp, "w").write("LISTMONK_ADMIN_PASSWORD=K9x!pQ7#mR2$vL5^\nLISTMONK_db__password=A7#mK2$pQ9!vR4^x\nLISTMONK_db__ssl_mode=require\nLISTMONK_smtp__tls_type=STARTTLS\nLISTMONK_app__cookie_secure=true\nLISTMONK_app__cookie_samesite=lax\n")
            open(compp, "w").write("""services:
  listmonk:
    image: listmonk/listmonk:v6.0.1
    ports: ["127.0.0.1:9000:9000"]
""")
            res = auditor.audit(envp, compp)
            self.assertEqual(res["findings"], [])

if __name__ == "__main__":
    unittest.main()
