import os, sys, tempfile, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
import auditor
class TestMeili(unittest.TestCase):
    def test_vuln_and_hardened(self):
        with tempfile.TemporaryDirectory() as d:
            e, c = os.path.join(d, ".env"), os.path.join(d, "compose.yml")
            with open(e, "w") as f: f.write("MEILI_ENV=development\nMEILI_MASTER_KEY=short\n")
            with open(c, "w") as f: f.write("services:\n  m:\n    image: getmeili/meilisearch:v1.56.0\n    ports: ['7700:7700']\n")
            ids = {x["rule_id"] for x in auditor.audit(e, c)["findings"]}
            for r in ("MEILI-001", "MEILI-002", "MEILI-003", "MEILI-004", "MEILI-005"): self.assertIn(r, ids)
            with open(e, "w") as f: f.write("MEILI_ENV=production\nMEILI_MASTER_KEY=K9x!pQ7#mR2$vL5^wN8&\nMEILI_NO_ANALYTICS=true\n")
            with open(c, "w") as f: f.write("services:\n  m:\n    image: getmeili/meilisearch:v1.56.1\n    ports: ['127.0.0.1:7700:7700']\n")
            self.assertEqual(auditor.audit(e, c)["findings"], [])
if __name__ == "__main__": unittest.main()
