import os, sys, tempfile, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
import auditor
class TestForgejo(unittest.TestCase):
    def test_vuln_and_hardened(self):
        with tempfile.TemporaryDirectory() as d:
            e, c = os.path.join(d, ".env"), os.path.join(d, "compose.yml")
            with open(e, "w") as f: f.write("FORGEJO__actions__ENABLED=true\nFORGEJO__service__DISABLE_REGISTRATION=false\nFORGEJO__webhook__ALLOWED_HOST_LIST=*\n")
            with open(c, "w") as f: f.write("services:\n  fg:\n    image: codeberg.org/forgejo/forgejo:17.0.4\n    ports: ['3000:3000']\n")
            ids = {x["rule_id"] for x in auditor.audit(e, c)["findings"]}
            for r in ("FORGE-001", "FORGE-002", "FORGE-003", "FORGE-004", "FORGE-005", "FORGE-006"): self.assertIn(r, ids)
            with open(e, "w") as f: f.write("FORGEJO__actions__ENABLED=false\nFORGEJO__service__DISABLE_REGISTRATION=true\nFORGEJO__security__SECRET_KEY=K9x!pQ7#mR2$vL5^wN8&zB4*cF1@hJ6t\nFORGEJO__security__INTERNAL_TOKEN=A7#mK2$pQ9!vR4^xL8&zB3*cF6@hJ1nW\n")
            with open(c, "w") as f: f.write("services:\n  fg:\n    image: codeberg.org/forgejo/forgejo:17.0.5\n    ports: ['127.0.0.1:3000:3000']\n")
            self.assertEqual(auditor.audit(e, c)["findings"], [])
if __name__ == "__main__": unittest.main()
