import os, sys, tempfile, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
import auditor
class TestPB(unittest.TestCase):
    def test_vuln_and_hardened(self):
        with tempfile.TemporaryDirectory() as d:
            e, c = os.path.join(d, ".env"), os.path.join(d, "compose.yml")
            with open(e, "w") as f: f.write("PB_ENCRYPTION_KEY=short\nPB_CORS_ORIGINS=*\nPB_DEV=true\n")
            with open(c, "w") as f: f.write("services:\n  pb:\n    image: pocketbase/pocketbase:0.39.6\n    ports: ['8090:8090']\n")
            ids = {x["rule_id"] for x in auditor.audit(e, c)["findings"]}
            for r in ("PBASE-001", "PBASE-002", "PBASE-004", "PBASE-005", "PBASE-006"): self.assertIn(r, ids)
            with open(e, "w") as f: f.write("PB_ENCRYPTION_KEY=K9x!pQ7#mR2$vL5^wN8&zB4*cF1@hJ6t\nPB_CORS_ORIGINS=https://app.example\n")
            with open(c, "w") as f: f.write("services:\n  pb:\n    image: pocketbase/pocketbase:0.39.7\n    ports: ['127.0.0.1:8090:8090']\n")
            self.assertEqual(auditor.audit(e, c)["findings"], [])
if __name__ == "__main__": unittest.main()
