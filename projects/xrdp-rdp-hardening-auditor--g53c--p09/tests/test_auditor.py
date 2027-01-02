import unittest
from pathlib import Path
from src.auditor import audit_config, main

ROOT = Path(__file__).resolve().parents[1]


class TestXrdpAuditor(unittest.TestCase):
    def test_insecure_detects_all(self):
        text = (ROOT / "examples/insecure_xrdp.ini").read_text(encoding="utf-8")
        ids = {x["rule_id"] for x in audit_config(text, version="0.10.5")}
        self.assertIn("XRDP-CVE-2026-32107-33516", ids)
        self.assertIn("XRDP-NON-TLS-LAYER", ids)
        self.assertIn("XRDP-WEAK-CRYPT-LEVEL", ids)
        self.assertIn("XRDP-LEGACY-TLS", ids)
        self.assertIn("XRDP-DRIVE-REDIR", ids)

    def test_hardened_clean(self):
        text = (ROOT / "examples/hardened_xrdp.ini").read_text(encoding="utf-8")
        self.assertEqual(audit_config(text, version="0.10.6.1"), [])
        self.assertEqual(main([str(ROOT / "examples/hardened_xrdp.ini"), "--version", "0.10.6.1"]), 0)


if __name__ == "__main__":
    unittest.main()
