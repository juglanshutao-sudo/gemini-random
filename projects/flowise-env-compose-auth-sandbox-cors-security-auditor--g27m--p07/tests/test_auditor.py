import os, sys, tempfile, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
import auditor

class TestFlowiseAuditor(unittest.TestCase):
    def test_vulnerable_and_builtin_dep(self):
        with tempfile.TemporaryDirectory() as d:
            envp = os.path.join(d, ".env")
            compp = os.path.join(d, "docker-compose.yml")
            open(envp, "w").write("FLOWISE_USERNAME=ops\nFLOWISE_PASSWORD=123456\nTOOL_FUNCTION_BUILTIN_DEP=fs,os # escape\nCORS_ORIGINS=https://x.io, *\n")
            open(compp, "w").write("""services:
  flowise:
    image: flowiseai/flowise:3.1.4
    ports: ["3000:3000"]
""")
            res = auditor.audit(envp, compp)
            ids = {f["rule_id"] for f in res["findings"]}
            for req in ("FLOW-001", "FLOW-002", "FLOW-003", "FLOW-004", "FLOW-005", "FLOW-006"):
                self.assertIn(req, ids)

    def test_hardened(self):
        with tempfile.TemporaryDirectory() as d:
            envp = os.path.join(d, ".env")
            compp = os.path.join(d, "docker-compose.yml")
            open(envp, "w").write("FLOWISE_USERNAME=ops\nFLOWISE_PASSWORD=K9x!pQ7#mR2$vL5^\nFLOWISE_SECRETKEY_OVERWRITE=A7#mK2$pQ9!vR4^xL8&zB3*cF6@hJ1nW\nCORS_ORIGINS=https://flow.example.com\n")
            open(compp, "w").write("""services:
  flowise:
    image: flowiseai/flowise:3.1.5
    ports:
      - "127.0.0.1:3000:3000"
""")
            res = auditor.audit(envp, compp)
            self.assertEqual(res["findings"], [])

if __name__ == "__main__":
    unittest.main()
