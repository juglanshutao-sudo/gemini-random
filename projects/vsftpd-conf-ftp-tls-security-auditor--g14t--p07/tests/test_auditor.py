import sys
import tempfile
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_vsftpd, run_cli


class TestVsftpdAuditor(unittest.TestCase):
    def test_insecure_vsftpd_and_bypasses(self):
        cfg = """
        anonymous_enable=YES # inline comment
        anon_upload_enable=YES
        allow_anon_ssl=YES
        ssl_enable=YES
        force_local_logins_ssl=NO
        require_ssl_reuse=NO
        ssl_sslv3=YES
        ssl_tlsv1=YES
        ssl_ciphers=DES-CBC3-SHA:RC4-SHA
        chroot_local_user=NO
        allow_writeable_chroot=YES
        local_root=/
        port_promiscuous=YES
        seccomp_sandbox=NO
        """
        ids = {f["rule_id"] for f in audit_vsftpd(cfg)}
        for expected in ("VSFTPD-ANON-001", "VSFTPD-ANON-002", "VSFTPD-ANON-003", "VSFTPD-TLS-002", "VSFTPD-TLS-003", "VSFTPD-TLS-004", "VSFTPD-TLS-005", "VSFTPD-TLS-006", "VSFTPD-CHROOT-001", "VSFTPD-CHROOT-002", "VSFTPD-ROOT-001", "VSFTPD-NET-001", "VSFTPD-SANDBOX-001", "VSFTPD-LOG-001"):
            self.assertIn(expected, ids)

    def test_hardened_vsftpd_with_negated_ciphers(self):
        cfg = """
        anonymous_enable=NO
        local_enable=YES
        ssl_enable=YES # required
        force_local_logins_ssl=YES
        force_local_data_ssl=YES
        require_ssl_reuse=YES
        ssl_sslv2=NO
        ssl_sslv3=NO
        ssl_tlsv1=NO
        ssl_ciphers=HIGH:!aNULL:!MD5:!RC4
        chroot_local_user=YES
        xferlog_enable=YES
        """
        self.assertEqual(audit_vsftpd(cfg), [])

    def test_cli_exit_codes(self):
        with tempfile.NamedTemporaryFile("w", suffix=".conf", delete=False) as tf:
            tf.write("anonymous_enable=YES\n")
            path = tf.name
        self.assertEqual(run_cli("vsftpd-auditor", audit_vsftpd, [path, "--format", "sarif", "--fail-on", "CRITICAL"]), 1)
        self.assertEqual(run_cli("vsftpd-auditor", audit_vsftpd, ["/no/such/vsftpd.conf"]), 2)
        Path(path).unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
