import unittest
from pathlib import Path
from src.auditor import audit_config, main

ROOT = Path(__file__).resolve().parents[1]


class TestKnotAuditor(unittest.TestCase):
    def test_insecure_detects_all(self):
        text = (ROOT / "examples/insecure_knot.conf").read_text(encoding="utf-8")
        ids = {x["rule_id"] for x in audit_config(text, version="3.6.1")}
        self.assertIn("KNOT-CVE-2026-156850", ids)
        self.assertIn("KNOT-RUN-AS-ROOT", ids)
        self.assertIn("KNOT-OPEN-ACL", ids)
        self.assertIn("KNOT-NO-RRL", ids)

    def test_hardened_clean(self):
        text = (ROOT / "examples/hardened_knot.conf").read_text(encoding="utf-8")
        self.assertEqual(audit_config(text, version="3.6.2"), [])
        self.assertEqual(main([str(ROOT / "examples/hardened_knot.conf"), "--version", "3.6.2"]), 0)


if __name__ == "__main__":
    unittest.main()
