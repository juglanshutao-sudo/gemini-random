import unittest, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from ssh_audit import audit_sshd_config

class TestSSHAudit(unittest.TestCase):
    def test_detects_weak_sshd(self):
        cfg = """
        PermitRootLogin yes
        PasswordAuthentication yes
        PermitEmptyPasswords yes
        KexAlgorithms diffie-hellman-group1-sha1,curve25519-sha256
        Ciphers aes128-cbc,chacha20-poly1305@openssh.com
        MACs hmac-sha1
        MaxAuthTries 10
        """
        ids = {f["id"] for f in audit_sshd_config(cfg)}
        self.assertTrue({"SSH001", "SSH002", "SSH003", "SSH007", "SSH008", "SSH009", "SSH010"}.issubset(ids))

    def test_hardened_config_clean(self):
        cfg = """
        PermitRootLogin no
        PasswordAuthentication no
        PermitEmptyPasswords no
        AllowAgentForwarding no
        X11Forwarding no
        KexAlgorithms curve25519-sha256
        Ciphers chacha20-poly1305@openssh.com,aes256-gcm@openssh.com
        MACs hmac-sha2-512-etm@openssh.com
        MaxAuthTries 3
        """
        self.assertEqual(audit_sshd_config(cfg), [])

if __name__ == "__main__":
    unittest.main()
