import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from auditor import audit_fluentbit_conf


class TestFluentBitAuditorV2(unittest.TestCase):
    def test_red_team_quoted_ipv6_in_forward_out_file_and_cred(self):
        cfg = """
        [SERVICE]
            HTTP_Server "On"
            HTTP_Listen "[::]"
        [INPUT]
            Name forward
            Listen 0.0.0.0
        [OUTPUT]
            Name http
            tls On
            tls.verify "Off"
            HTTP_Passwd ${VAR:-hardcoded_secret}
        [OUTPUT]
            Name file
            Path /etc/cron.d
        """
        ids = {f["rule_id"] for f in audit_fluentbit_conf(cfg)}
        self.assertEqual(
            ids,
            {
                "FLUENTBIT-HTTP-001",
                "FLUENTBIT-BUF-001",
                "FLUENTBIT-INPUT-001",
                "FLUENTBIT-TLS-001",
                "FLUENTBIT-CRED-001",
                "FLUENTBIT-FILE-001",
            },
        )

    def test_hardened_fluentbit_clean(self):
        cfg = """
        [SERVICE]
            HTTP_Server On
            HTTP_Listen 127.0.0.1
        [INPUT]
            Name forward
            Listen 10.0.0.5
            tls On
            Shared_Key ${FORWARD_KEY}
            Mem_Buf_Limit 50MB
        [OUTPUT]
            Name http
            tls On
            tls.verify On
            HTTP_Passwd ${FB_PASS}
        [OUTPUT]
            Name file
            Path /var/log/fluentbit
            File app.log
        """
        self.assertEqual(audit_fluentbit_conf(cfg), [])


if __name__ == "__main__":
    unittest.main()
