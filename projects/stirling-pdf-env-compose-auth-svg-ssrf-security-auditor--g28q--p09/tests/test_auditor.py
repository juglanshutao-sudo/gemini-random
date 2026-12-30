import os, sys, tempfile, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
import auditor
class TestSPDF(unittest.TestCase):
    def test_vuln_and_hardened(self):
        with tempfile.TemporaryDirectory() as d:
            e, c = os.path.join(d, ".env"), os.path.join(d, "compose.yml")
            with open(e, "w") as f: f.write("DOCKER_ENABLE_SECURITY=false\nSECURITY_INITIALLOGIN_PASSWORD=admin\n")
            with open(c, "w") as f: f.write("services:\n  s:\n    image: stirlingtools/stirling-pdf:2.13.1\n    ports: ['8080:8080']\n")
            ids = {x["rule_id"] for x in auditor.audit(e, c)["findings"]}
            for r in ("SPDF-001", "SPDF-002", "SPDF-003", "SPDF-004", "SPDF-005"): self.assertIn(r, ids)
            with open(e, "w") as f: f.write("DOCKER_ENABLE_SECURITY=true\nSYSTEM_ENABLEANALYTICS=false\n")
            with open(c, "w") as f: f.write("services:\n  s:\n    image: stirlingtools/stirling-pdf:2.13.2\n    ports: ['127.0.0.1:8080:8080']\n")
            self.assertEqual(auditor.audit(e, c)["findings"], [])
if __name__ == "__main__": unittest.main()
