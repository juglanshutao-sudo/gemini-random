import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.cli import main
from src.rules import audit_directory


class TestFleetDMAuditor(unittest.TestCase):
    def test_insecure_and_hardened(self) -> None:
        root = Path(__file__).resolve().parent.parent
        ids = {f.rule_id for f in audit_directory(root / "examples" / "insecure")}
        self.assertIn("FLEET-CVE-2026-130762", ids)
        self.assertIn("FLEET-WEAK-JWT-KEY", ids)
        self.assertEqual(audit_directory(root / "examples" / "hardened"), [])

    def test_tls_off_and_fleet_server_name(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "docker-compose.yml").write_text("""services:
  fleet-server:
    image: mycorp/custom:4.91.0
    ports:
      - "0.0.0.0:63790:63790"
    environment:
      - FLEET_SERVER_TLS=off
""", encoding="utf-8")
            ids = {f.rule_id for f in audit_directory(p)}
            self.assertIn("FLEET-CVE-2026-130762", ids)
            self.assertIn("FLEET-TLS-DISABLED", ids)
            self.assertNotIn("FLEET-BACKEND-PUBLIC", ids)

    def test_cli_sarif_identity(self) -> None:
        root = Path(__file__).resolve().parent.parent
        buf = io.StringIO()
        with patch("sys.stdout", buf):
            rc = main([str(root / "examples" / "insecure"), "--format", "sarif"])
        self.assertEqual(rc, 2)
        sarif = json.loads(buf.getvalue())
        self.assertEqual(sarif["runs"][0]["tool"]["driver"]["name"], "fleetdm-auditor")


if __name__ == "__main__":
    unittest.main()
