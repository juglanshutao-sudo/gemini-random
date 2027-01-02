import unittest
from pathlib import Path
from src.auditor import audit_config, main

ROOT = Path(__file__).resolve().parents[1]


class TestKamailioAuditor(unittest.TestCase):
    def test_insecure_detects_all(self):
        text = (ROOT / "examples/insecure_kamailio.cfg").read_text(encoding="utf-8")
        f = audit_config(text, version="6.1.3")
        ids = {x["rule_id"] for x in f}
        self.assertIn("KAM-CVE-2026-159624", ids)
        self.assertIn("KAM-CVE-2026-108822", ids)
        self.assertIn("KAM-SIPT-MODULE", ids)
        self.assertIn("KAM-WILDCARD-LISTEN", ids)
        self.assertIn("KAM-TLS-DISABLED", ids)

    def test_hardened_clean(self):
        text = (ROOT / "examples/hardened_kamailio.cfg").read_text(encoding="utf-8")
        self.assertEqual(audit_config(text, version="6.1.7"), [])

    def test_cli_exit_code(self):
        rc = main([str(ROOT / "examples/hardened_kamailio.cfg"), "--version", "6.1.7"])
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
