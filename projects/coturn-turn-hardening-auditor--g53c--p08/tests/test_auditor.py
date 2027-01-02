import unittest
from pathlib import Path
from src.auditor import audit_config, main

ROOT = Path(__file__).resolve().parents[1]


class TestCoturnAuditor(unittest.TestCase):
    def test_insecure_detects_all(self):
        text = (ROOT / "examples/insecure_turnserver.conf").read_text(encoding="utf-8")
        ids = {x["rule_id"] for x in audit_config(text, version="4.15.0")}
        self.assertIn("COTURN-CVE-2026-146839", ids)
        self.assertIn("COTURN-CVE-2026-68555", ids)
        self.assertIn("COTURN-NO-AUTH", ids)
        self.assertIn("COTURN-CLI-EXPOSED", ids)
        self.assertIn("COTURN-LOOPBACK-RELAY", ids)

    def test_hardened_clean(self):
        text = (ROOT / "examples/hardened_turnserver.conf").read_text(encoding="utf-8")
        self.assertEqual(audit_config(text, version="4.19.0"), [])
        self.assertEqual(main([str(ROOT / "examples/hardened_turnserver.conf"), "--version", "4.19.0"]), 0)


if __name__ == "__main__":
    unittest.main()
