import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.cli import main
from src.rules import audit_directory


class TestTeleportAuditor(unittest.TestCase):
    def test_insecure_and_hardened(self) -> None:
        root = Path(__file__).resolve().parent.parent
        ids = {f.rule_id for f in audit_directory(root / "examples" / "insecure")}
        self.assertIn("TELEPORT-CVE-2026-150024", ids)
        self.assertIn("TELEPORT-AUTH-PORT-PUBLIC", ids)
        self.assertEqual(audit_directory(root / "examples" / "hardened"), [])

    def test_tmpdir_subdir_and_cross_service_isolation(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "docker-compose.yml").write_text("""services:
  teleport:
    image: public.ecr.aws/gravitational/teleport:19.0.3-rc1
    ports:
      - "0.0.0.0:30250:30250"
    environment:
      - TMPDIR=/tmp/teleport/
  sidecar:
    image: alpine:3.20
    environment:
      - TMPDIR=/var/cache/private
""", encoding="utf-8")
            ids = {f.rule_id for f in audit_directory(p)}
            self.assertIn("TELEPORT-CVE-2026-150024", ids)
            self.assertIn("TELEPORT-SHARED-TMPDIR", ids)
            self.assertNotIn("TELEPORT-AUTH-PORT-PUBLIC", ids)

    def test_cli_sarif_identity(self) -> None:
        root = Path(__file__).resolve().parent.parent
        buf = io.StringIO()
        with patch("sys.stdout", buf):
            rc = main([str(root / "examples" / "insecure"), "--format", "sarif"])
        self.assertEqual(rc, 2)
        sarif = json.loads(buf.getvalue())
        self.assertEqual(sarif["runs"][0]["tool"]["driver"]["name"], "teleport-auditor")


if __name__ == "__main__":
    unittest.main()
