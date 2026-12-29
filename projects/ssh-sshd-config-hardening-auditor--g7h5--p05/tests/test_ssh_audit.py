import unittest, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from ssh_audit import audit_sshd_config

class TestSSHAudit(unittest.TestCase):
    def test_quoted_yes_and_negated_kex_and_first_match_wins(self):
        cfg = """
        PermitRootLogin "yes"
        PermitRootLogin no
        KexAlgorithms -diffie-hellman-group1-sha1
        MaxAuthTries 0
        """
        res = audit_sshd_config(cfg)
        ids = {f["id"] for f in res}
        self.assertIn("SSH001", ids)  # quoted "yes" caught
        self.assertIn("SSH011", ids)  # shadowed duplicate caught
        self.assertIn("SSH010", ids)  # MaxAuthTries 0 caught
        self.assertNotIn("SSH007", ids)  # -diffie-hellman removal is NOT flagged

    def test_hardened_clean(self):
        cfg = "PermitRootLogin no\nPasswordAuthentication no\nKexAlgorithms curve25519-sha256\nMaxAuthTries 3\n"
        self.assertEqual(audit_sshd_config(cfg), [])

if __name__ == "__main__":
    unittest.main()
