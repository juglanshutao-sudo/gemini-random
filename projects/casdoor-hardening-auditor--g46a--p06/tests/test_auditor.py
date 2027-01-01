import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.cli import main
from src.rules import audit_directory


class TestCasdoorAuditor(unittest.TestCase):
    def test_insecure_and_hardened(self) -> None:
        root = Path(__file__).resolve().parent.parent
        ids = {f.rule_id for f in audit_directory(root / "examples" / "insecure")}
        self.assertIn("CASDOOR-CVE-2026-52352", ids)
        self.assertIn("CASDOOR-DEV-MODE", ids)
        self.assertEqual(audit_directory(root / "examples" / "hardened"), [])

    def test_semicolon_comment_and_port_boundary(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "app.conf").write_text("runmode = dev ; debug mode\n", encoding="utf-8")
            (p / "docker-compose.yml").write_text("""services:
  casdoor:
    image: casbin/casdoor:v3.128.0
    ports:
      - "0.0.0.0:33060:33060"
  other:
    image: alpine:3.20
    environment:
      - runmode=prod
""", encoding="utf-8")
            ids = {f.rule_id for f in audit_directory(p)}
            self.assertIn("CASDOOR-DEV-MODE", ids)
            self.assertNotIn("CASDOOR-DB-PUBLIC", ids)

    def test_cli_sarif_identity(self) -> None:
        root = Path(__file__).resolve().parent.parent
        buf = io.StringIO()
        with patch("sys.stdout", buf):
            rc = main([str(root / "examples" / "insecure"), "--format", "sarif"])
        self.assertEqual(rc, 2)
        sarif = json.loads(buf.getvalue())
        self.assertEqual(sarif["runs"][0]["tool"]["driver"]["name"], "casdoor-auditor")


if __name__ == "__main__":
    unittest.main()
