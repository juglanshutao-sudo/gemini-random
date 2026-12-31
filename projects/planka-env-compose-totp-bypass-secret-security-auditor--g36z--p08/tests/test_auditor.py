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
        with redirect_stdout(StringIO()):
            self.assertEqual(main([str(self.base / "hardened"), "--fail-on", "low"]), 0)

    def test_redteam_multiservice_reverse_proxy_no_fp(self):
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "docker-compose.yml").write_text("""services:
  planka:
    image: ghcr.io/plankanban/planka:2.2.2
    ports:
      - "127.0.0.1:3000:1337"
    environment:
      - SECRET_KEY=4f8e1a9c7b2d6e0f3a5c8b1d4e7f9a2c6b8d0e3f5a7c9b1d2e4f6a8c0b3d5e7f
      - BASE_URL=https://planka.example.com
      - TRUST_PROXY=true
  caddy:
    image: caddy:2.8.4
    ports:
      - "443:443"
""")
            self.assertEqual(audit_directory(Path(td)), [])

if __name__ == "__main__":
    unittest.main()
