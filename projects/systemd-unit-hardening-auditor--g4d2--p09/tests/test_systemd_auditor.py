import sys, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from systemd_auditor import audit_unit


class TestSystemdAuditor(unittest.TestCase):
    def test_suppresses_root_only_noise_for_locked_unpriv_service(self):
        unit = """
[Unit]
Description=Hardened Worker
[Service]
User=appuser
NoNewPrivileges=yes
CapabilityBoundingSet=
RestrictNamespaces=yes
ProtectSystem=strict
PrivateTmp=yes
MemoryMax=256M
"""
        res = audit_unit(unit, "worker.service")
        self.assertTrue(res["unprivileged_privilege_locked"])
        self.assertEqual(res["findings"], [])

    def test_flags_root_service_and_emits_dropin_snippet(self):
        unit = "[Service]\nExecStart=/usr/bin/app\n"
        res = audit_unit(unit, "app.service")
        rules = {f["rule"] for f in res["findings"]}
        self.assertIn("SYS-ROOT-USER", rules)
        self.assertIn("SYS-NO-NEW-PRIVS", rules)
        self.assertIn("SYS-PROTECTCLOCK", rules)
        self.assertIn("NoNewPrivileges=yes", res["suggested_dropin"])


if __name__ == "__main__":
    unittest.main()
