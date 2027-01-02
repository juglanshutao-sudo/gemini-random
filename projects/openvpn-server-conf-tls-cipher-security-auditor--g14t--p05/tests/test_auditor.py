import sys
import tempfile
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from auditor import audit_openvpn, run_cli, to_sarif


class TestOpenVPNAuditor(unittest.TestCase):
    def test_insecure_server_conf_and_bypasses(self):
        cfg = """
        --port 1194
        --server 10.8.0.0 255.255.255.0
        --cipher BF-CBC
        data-ciphers AES-256-GCM:AES-128-CBC ; inline semicolon comment
        ncp-disable
        auth SHA1
        compress
        push "compress lz4-v2"
        tls-version-min 1.0
        --script-security 3
        duplicate-cn
        client-to-client
        """
        ids = {f["rule_id"] for f in audit_openvpn(cfg)}
        for expected in ("OVPN-CIPHER-001", "OVPN-CIPHER-002", "OVPN-CIPHER-004", "OVPN-COMP-001", "OVPN-AUTH-001", "OVPN-TLS-001", "OVPN-TLS-003", "OVPN-SCRIPT-001", "OVPN-ID-001", "OVPN-NET-001", "OVPN-PRIV-001"):
            self.assertIn(expected, ids)

    def test_client_mitm_and_unclosed_tag(self):
        cfg = "client\nremote vpn.example.com 1194\n<ca>\n---CERT---\n"
        ids = {f["rule_id"] for f in audit_openvpn(cfg)}
        self.assertIn("OVPN-MITM-001", ids)
        self.assertIn("OVPN-PARSE-001", ids)

    def test_hardened_server_conf(self):
        cfg = """
        port 1194
        proto udp
        server 10.8.0.0 255.255.255.0
        data-ciphers AES-256-GCM:CHACHA20-POLY1305 ; AEAD only
        auth SHA256
        --tls-crypt ta.key
        tls-version-min 1.3
        user nobody
        group nogroup
        """
        self.assertEqual(audit_openvpn(cfg), [])

    def test_sarif_and_cli_exit_codes(self):
        with tempfile.NamedTemporaryFile("w", suffix=".conf", delete=False) as tf:
            tf.write("--cipher BF-CBC\n")
            path = tf.name
        self.assertEqual(run_cli("openvpn-auditor", audit_openvpn, [path, "--format", "sarif", "--fail-on", "HIGH"]), 1)
        self.assertEqual(run_cli("openvpn-auditor", audit_openvpn, ["/nonexistent/ovpn.conf"]), 2)
        sarif = to_sarif("openvpn-auditor", audit_openvpn("--cipher BF-CBC\n"), path)
        self.assertEqual(sarif["version"], "2.1.0")
        Path(path).unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
