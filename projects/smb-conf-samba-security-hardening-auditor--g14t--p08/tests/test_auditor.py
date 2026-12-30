import sys
import tempfile
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_smb_conf, run_cli


class TestSmbAuditor(unittest.TestCase):
    def test_insecure_smb_conf(self):
        cfg = """
        [global]
        server min protocol = NT1
        server signing = disabled
        smb encrypt = off
        ntlm auth = yes
        map to guest = Bad User

        [public]
        path = /srv/public
        guest ok = yes
        writable = yes
        wide links = yes
        """
        ids = {f["rule_id"] for f in audit_smb_conf(cfg)}
        for expected in ("SMB-PROTO-001", "SMB-SIGN-001", "SMB-ENC-001", "SMB-AUTH-001", "SMB-GUEST-001", "SMB-SHARE-001", "SMB-LINK-001"):
            self.assertIn(expected, ids)

    def test_hardened_smb_conf(self):
        cfg = """
        [global]
        server min protocol = SMB3
        server signing = mandatory
        smb encrypt = required
        ntlm auth = ntlmv2-only

        [finance]
        path = /srv/finance
        guest ok = no
        read only = yes
        """
        self.assertEqual(audit_smb_conf(cfg), [])

    def test_cli_exit_codes(self):
        with tempfile.NamedTemporaryFile("w", suffix=".conf", delete=False) as tf:
            tf.write("[global]\nserver min protocol = NT1\n")
            path = tf.name
        self.assertEqual(run_cli("smb-conf-auditor", audit_smb_conf, [path, "--format", "sarif", "--fail-on", "CRITICAL"]), 1)
        self.assertEqual(run_cli("smb-conf-auditor", audit_smb_conf, ["/no/such/smb.conf"]), 2)
        Path(path).unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
