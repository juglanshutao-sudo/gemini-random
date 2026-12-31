import json, tempfile, unittest
from io import StringIO
from contextlib import redirect_stdout
from pathlib import Path
from src.cli import main
from src.rules import audit_directory

class TestAuditor(unittest.TestCase):
    def setUp(self):
        self.base = Path(__file__).resolve().parent.parent / "samples"

    def test_vulnerable_and_hardened(self):
        buf = StringIO()
        with redirect_stdout(buf):
            rc = main([str(self.base / "vulnerable"), "--format", "sarif", "--fail-on", "high"])
        self.assertEqual(rc, 2)
        self.assertEqual(json.loads(buf.getvalue())["version"], "2.1.0")
        with redirect_stdout(StringIO()):
            self.assertEqual(main([str(self.base / "hardened"), "--fail-on", "low"]), 0)

    def test_redteam_digest_prerelease_and_host_ip(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "docker-compose.yml"
            p.write_text("""services:
  netbox:
    image: netboxcommunity/netbox:v4.7.0-beta.1@sha256:deadbeef
    ports:
      - host_ip: 127.0.0.1
        published: 8000
        target: 8080
    environment:
      "DEBUG": "True" # temp
      SECRET_KEY: ${SECRET_KEY:-changeme}
""")
            fs = audit_directory(Path(td))
            ids = {f.rule_id for f in fs}
            self.assertIn("NBX-001", ids)
            self.assertIn("NBX-003", ids)
            self.assertIn("NBX-004", ids)
            self.assertNotIn("NBX-002", ids)  # loopback host_ip must NOT FP

if __name__ == "__main__":
    unittest.main()
