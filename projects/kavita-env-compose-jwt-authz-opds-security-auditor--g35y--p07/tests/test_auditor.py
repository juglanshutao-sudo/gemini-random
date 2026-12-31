import tempfile, unittest
from pathlib import Path
from src.cli import main
from src.rules import audit_directory

ROOT = Path(__file__).resolve().parents[1]


class TestKavitaAuditor(unittest.TestCase):
    def test_vulnerable_and_hardened(self):
        ids = {f.rule_id for f in audit_directory(ROOT / "samples/vulnerable")}
        self.assertTrue({"KAV-001", "KAV-002", "KAV-003", "KAV-004"}.issubset(ids))
        self.assertEqual(audit_directory(ROOT / "samples/hardened"), [])
        self.assertEqual(main([str(ROOT / "samples/vulnerable"), "--fail-on", "HIGH"]), 1)
        self.assertEqual(main([str(ROOT / "samples/hardened"), "--fail-on", "LOW"]), 0)

    def test_r4_lsio_tag_and_env_override(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            # Patched LinuxServer -ls123 tag + strong TOKEN_KEY in env with TokenKey omitted from appsettings.json
            (p / "docker-compose.yml").write_text(
                "services:\n  kavita:\n    image: lscr.io/linuxserver/kavita:v0.9.1.5-ls123\n    ports:\n      - '127.0.0.1:5000:5000'\n    environment:\n      TOKEN_KEY: 'P9#xL2$mQ8@vR4!wN7^kT1&bZ5*yC0_fH3+dJ6'\n"
            )
            (p / "appsettings.json").write_text('{"Port": 5000}\n')
            self.assertEqual(audit_directory(p), [])


if __name__ == "__main__":
    unittest.main()
