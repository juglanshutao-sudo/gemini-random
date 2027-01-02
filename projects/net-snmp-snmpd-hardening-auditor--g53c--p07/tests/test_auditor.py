import unittest
from pathlib import Path
from src.auditor import audit_config, main

ROOT = Path(__file__).resolve().parents[1]


class TestSnmpdAuditor(unittest.TestCase):
    def test_insecure_detects_all(self):
        text = (ROOT / "examples/insecure_snmpd.conf").read_text(encoding="utf-8")
        ids = {x["rule_id"] for x in audit_config(text, version="5.10.pre2")}
        self.assertIn("SNMP-CVE-2026-151973-151974", ids)
        self.assertIn("SNMP-RWCOMMUNITY", ids)
        self.assertIn("SNMP-WEAK-ROCOMMUNITY", ids)
        self.assertIn("SNMP-V3-WEAK-CRYPTO", ids)

    def test_hardened_clean(self):
        text = (ROOT / "examples/hardened_snmpd.conf").read_text(encoding="utf-8")
        self.assertEqual(audit_config(text, version="5.10.rc2"), [])
        self.assertEqual(main([str(ROOT / "examples/hardened_snmpd.conf"), "--version", "5.10.rc2"]), 0)


if __name__ == "__main__":
    unittest.main()
