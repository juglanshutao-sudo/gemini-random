import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.cli import main
from src.rules import audit_directory


class TestProxmoxVEAuditor(unittest.TestCase):
    def test_insecure_and_hardened(self) -> None:
        root = Path(__file__).resolve().parent.parent
        ids = {f.rule_id for f in audit_directory(root / "examples" / "insecure")}
        self.assertIn("PVE-CVE-2026-157312-SPICETERM", ids)
        self.assertIn("PVE-CVE-2026-137688-QEMU", ids)
        self.assertIn("PVE-CVE-2026-158251-SDN", ids)
        self.assertEqual(audit_directory(root / "examples" / "hardened"), [])

    def test_debian_epoch_tilde_and_filename_discovery(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "pveversion-output.txt").write_text("""pve-manager: 9.1.4
spiceterm: 3.4.3~bpo12+1
vncterm: 1.9.3
pve-qemu-kvm: 1:10.9.9-9
libpve-network-perl: 1.1.2
""", encoding="utf-8")
            (p / "docker-compose.yml").write_text("""services:
  proxy:
    image: nginx:1.27.3
    ports:
      - "0.0.0.0:80060:80060"
""", encoding="utf-8")
            ids = {f.rule_id for f in audit_directory(p)}
            self.assertIn("PVE-CVE-2026-157312-SPICETERM", ids)  # ~bpo < 3.4.3
            self.assertNotIn("PVE-CVE-2026-137688-QEMU", ids)    # epoch 1 > 0
            self.assertNotIn("PVE-CONSOLE-API-PUBLIC", ids)      # 80060 != 8006

    def test_cli_sarif_identity(self) -> None:
        root = Path(__file__).resolve().parent.parent
        buf = io.StringIO()
        with patch("sys.stdout", buf):
            rc = main([str(root / "examples" / "insecure"), "--format", "sarif"])
        self.assertEqual(rc, 2)
        sarif = json.loads(buf.getvalue())
        self.assertEqual(sarif["runs"][0]["tool"]["driver"]["name"], "proxmox-ve-auditor")


if __name__ == "__main__":
    unittest.main()
