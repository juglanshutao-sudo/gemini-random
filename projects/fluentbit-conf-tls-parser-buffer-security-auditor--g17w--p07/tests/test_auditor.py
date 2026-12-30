import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_fluentbit_conf


class TestFluentBitAuditor(unittest.TestCase):
    def test_detects_exposed_http_and_unverified_tls(self):
        cfg = '''
        [SERVICE]
            HTTP_Server On
            HTTP_Listen 0.0.0.0
        [INPUT]
            Name tail
            Path /var/log/app.log
        [OUTPUT]
            Name es
            Host 10.0.0.20
            tls On
            tls.verify Off
            HTTP_Passwd supersecret123
        '''
        ids = {f["rule_id"] for f in audit_fluentbit_conf(cfg)}
        self.assertIn("FLUENTBIT-HTTP-001", ids)
        self.assertIn("FLUENTBIT-BUF-001", ids)
        self.assertIn("FLUENTBIT-TLS-001", ids)
        self.assertIn("FLUENTBIT-CRED-001", ids)

    def test_hardened_fluentbit_clean(self):
        cfg = '''
        [SERVICE]
            HTTP_Server On
            HTTP_Listen 127.0.0.1
        [INPUT]
            Name tail
            Path /var/log/app.log
            Mem_Buf_Limit 10MB
        [OUTPUT]
            Name es
            Host logs.internal
            tls On
            tls.verify On
            HTTP_Passwd ${ES_PASSWORD}
        '''
        self.assertEqual(audit_fluentbit_conf(cfg), [])


if __name__ == "__main__":
    unittest.main()
