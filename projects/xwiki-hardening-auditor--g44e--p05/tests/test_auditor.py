"""Unit tests for P05 XWiki Hardening Auditor."""
import unittest
from pathlib import Path

from src.cli import main
from src.engine import to_sarif
from src.rules import audit_directory

ROOT = Path(__file__).resolve().parent.parent


class TestXWikiAuditor(unittest.TestCase):
    def test_insecure_example(self):
        findings = audit_directory(ROOT / "examples" / "insecure")
        ids = {f.rule_id for f in findings}
        for expected in ("XWIKI-CVE-001", "XWIKI-NET-002", "XWIKI-PRIV-001", "XWIKI-OIDC-001", "XWIKI-SEC-001", "XWIKI-AUTH-001"):
            self.assertIn(expected, ids)
        sarif = to_sarif("xwiki-auditor", findings)
        self.assertEqual(sarif["version"], "2.1.0")
        self.assertGreaterEqual(len(sarif["runs"][0]["results"]), 6)

    def test_hardened_example(self):
        self.assertEqual(audit_directory(ROOT / "examples" / "hardened"), [])

    def test_cli_exit_codes(self):
        self.assertEqual(main([str(ROOT / "examples" / "hardened"), "--format", "json"]), 0)
        self.assertEqual(main([str(ROOT / "examples" / "insecure"), "--format", "sarif"]), 2)
        self.assertEqual(main([str(ROOT / "nonexistent_dir")]), 1)



    def test_v2_adversarial_regressions(self):
        import tempfile
        from src.engine import is_mutable_tag
        self.assertTrue(is_mutable_tag("latest", "sha256:bad"))
        self.assertFalse(is_mutable_tag("latest", "sha256:" + "a" * 64))
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "docker-compose.yml"
            p.write_text(
                "services:\n"
                "  app:\n"
                "    image: xwiki:18.4.0-rc1\n"
                "    environment:\n"
                '      - "DB_PASSWORD=xwiki"\n',
                encoding="utf-8",
            )
            ids = {f.rule_id for f in audit_directory(Path(td))}
            self.assertIn("XWIKI-CVE-001", ids)
            self.assertGreaterEqual(len(ids), 2)


if __name__ == "__main__":
    unittest.main()
