import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import io

from src.cli import main
from src.rules import audit_directory


class TestCollaboraAuditor(unittest.TestCase):
    def test_insecure_and_hardened(self) -> None:
        root = Path(__file__).resolve().parent.parent
        ins = audit_directory(root / "examples" / "insecure")
        ids = {f.rule_id for f in ins}
        self.assertIn("COLLABORA-CVE-2026-110447", ids)
        self.assertIn("COLLABORA-PORT-9980-PUBLIC", ids)
        self.assertEqual(audit_directory(root / "examples" / "hardened"), [])

    def test_adversarial_bypasses_and_false_positives(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            # VS Code server must not trigger Collabora CVE; port 99800 must not trigger 9980; IPv6 ::1 must not trigger public
            (p / "docker-compose.yml").write_text("""services:
  vscode:
    image: codercom/code-server:4.96.2
    ports:
      - "0.0.0.0:99800:8080"
  collabora:
    image: collabora/code:26.4.303
    ports:
      - host_ip: "::1"
        published: 9980
        target: 9980
    environment:
      - "PASSWORD=changeme" # inline comment
  db:
    image: postgres:16.4
    environment:
      - PASSWORD=VeryStrongUniqueValue98765!
""", encoding="utf-8")
            findings = audit_directory(p)
            ids = {f.rule_id for f in findings}
            self.assertNotIn("COLLABORA-CVE-2026-110447", ids)
            self.assertNotIn("COLLABORA-PORT-9980-PUBLIC", ids)
            self.assertIn("COLLABORA-WEAK-ADMIN-PASS", ids)

    def test_cli_sarif_identity(self) -> None:
        root = Path(__file__).resolve().parent.parent
        buf = io.StringIO()
        with patch("sys.stdout", buf):
            rc = main([str(root / "examples" / "insecure"), "--format", "sarif"])
        self.assertEqual(rc, 2)
        sarif = json.loads(buf.getvalue())
        self.assertEqual(sarif["runs"][0]["tool"]["driver"]["name"], "collabora-code-auditor")


if __name__ == "__main__":
    unittest.main()
