import os, sys, tempfile, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
import auditor
class TestUmami(unittest.TestCase):
    def test_vuln_and_hardened(self):
        with tempfile.TemporaryDirectory() as d:
            e, c = os.path.join(d, ".env"), os.path.join(d, "compose.yml")
            with open(e, "w") as f: f.write("APP_SECRET=weak\nDATABASE_URL=postgres://u:umami@db/u?sslmode=disable\nALLOWED_ORIGINS=*\nDISABLE_LOGIN=1\n")
            with open(c, "w") as f: f.write("services:\n  u:\n    image: ghcr.io/umami-software/umami:3.5.0\n    ports: ['3000:3000']\n")
            ids = {x["rule_id"] for x in auditor.audit(e, c)["findings"]}
            for r in ("UMAMI-001", "UMAMI-002", "UMAMI-003", "UMAMI-004", "UMAMI-005", "UMAMI-006"): self.assertIn(r, ids)
            with open(e, "w") as f: f.write("APP_SECRET=K9x!pQ7#mR2$vL5^wN8&zB4*cF1@hJ6t\nDATABASE_URL=postgres://u:S7r0ng#Pass@db/u?sslmode=require\nALLOWED_ORIGINS=https://a.example\n")
            with open(c, "w") as f: f.write("services:\n  u:\n    image: ghcr.io/umami-software/umami:3.5.1\n    ports: ['127.0.0.1:3000:3000']\n")
            self.assertEqual(auditor.audit(e, c)["findings"], [])
if __name__ == "__main__": unittest.main()
