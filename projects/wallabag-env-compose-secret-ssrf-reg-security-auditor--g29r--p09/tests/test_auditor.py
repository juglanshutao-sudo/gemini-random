import os, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from auditor import audit


class TestWallabagAuditor(unittest.TestCase):
    def test_vulnerable_prerelease_and_hardened(self):
        with tempfile.TemporaryDirectory() as td:
            vuln = Path(td) / "vuln.yml"
            vuln.write_text("""services:
  wallabag:
    image: wallabag/wallabag:2.7.0-alpha.1
    ports:
      - "0.0.0.0:8080:80"
    environment:
      - "SYMFONY__ENV__SECRET=ovmpm63_default"
      - "SYMFONY__ENV__DOMAIN_NAME=http://read.example.com"
      - "SYMFONY__ENV__FOSUSER_REGISTRATION=true"
""")
            ids = {f[0] for f in audit(compose_path=vuln)}
            self.assertTrue({"WBAG-001", "WBAG-002", "WBAG-003", "WBAG-004", "WBAG-005", "WBAG-006"}.issubset(ids))

            safe = Path(td) / "safe.yml"
            safe.write_text("""services:
  wallabag:
    image: wallabag/wallabag:2.7.0-alpha.2@sha256:abcdef123456
    ports:
      - "127.0.0.1:8080:80"
    environment:
      SYMFONY__ENV__SECRET: "9aF!kL2#pQ8$vR4@mN7^wX1&zB6*cD3%eG5"
      SYMFONY__ENV__DOMAIN_NAME: "https://read.example.com"
      SYMFONY__ENV__FOSUSER_REGISTRATION: "false"
""")
            self.assertEqual(audit(compose_path=safe), [])


if __name__ == "__main__":
    unittest.main()
