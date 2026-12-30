import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_suricata_yaml


class TestSuricataAuditor(unittest.TestCase):
    def test_detects_insecure_suricata(self):
        cfg = """%YAML 1.1
vars:
  address-groups:
    HOME_NET: "any"
stream:
  checksum-validation: no
  midstream: true
app-layer:
  protocols:
    tls:
      enabled: no
outputs:
  - eve-log:
      enabled: no
"""
        rids = {f["rule_id"] for f in audit_suricata_yaml(cfg)}
        for expected in ["SURICATA-NET-001", "SURICATA-PRIV-001", "SURICATA-BYPASS-001", "SURICATA-PARSER-001", "SURICATA-LOG-001"]:
            self.assertIn(expected, rids)

    def test_hardened_suricata_clean(self):
        cfg = """%YAML 1.1
vars:
  address-groups:
    HOME_NET: "[10.0.0.0/8,192.168.0.0/16]"
run-as:
  user: suricata
  group: suricata
stream:
  checksum-validation: yes
  midstream: false
app-layer:
  protocols:
    tls:
      enabled: yes
    http:
      enabled: yes
    dns:
      enabled: yes
outputs:
  - eve-log:
      enabled: yes
"""
        self.assertEqual(audit_suricata_yaml(cfg), [])


if __name__ == "__main__":
    unittest.main()
