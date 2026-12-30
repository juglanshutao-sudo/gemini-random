import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_suricata_yaml


class TestSuricataAuditor(unittest.TestCase):
    def test_detects_spaced_home_net_uid0_async_oneside_http2_and_empty_eve(self):
        cfg = '''
        vars:
          address-groups:
            HOME_NET: "[ any ]"
        run-as:
          user: "0"
          group: root
        exception-policy: ignore
        stream:
          checksum-validation: 0
          async-oneside: true
        app-layer:
          protocols:
            tls:
              enabled: 0
            http2:
              enabled: no
        outputs:
          - eve-log:
              enabled: yes
              filename: /dev/null
              types: []
        '''
        ids = {f["rule_id"] for f in audit_suricata_yaml(cfg)}
        self.assertIn("SURICATA-NET-001", ids)
        self.assertIn("SURICATA-PRIV-001", ids)
        self.assertIn("SURICATA-BYPASS-001", ids)
        self.assertIn("SURICATA-PARSER-001", ids)
        self.assertIn("SURICATA-LOG-001", ids)

    def test_hardened_suricata_clean(self):
        cfg = '''
        vars:
          address-groups:
            HOME_NET: "[10.0.0.0/8,192.168.0.0/16]"
        run-as:
          user: suricata
          group: suricata
        stream:
          checksum-validation: yes
          async-oneside: false
        app-layer:
          protocols:
            tls: { enabled: yes }
            http: { enabled: yes }
            http2: { enabled: yes }
            dns: { enabled: yes }
        outputs:
          - eve-log:
              enabled: yes
              filename: eve.json
              types:
                - alert
        '''
        self.assertEqual(audit_suricata_yaml(cfg), [])


if __name__ == "__main__":
    unittest.main()
