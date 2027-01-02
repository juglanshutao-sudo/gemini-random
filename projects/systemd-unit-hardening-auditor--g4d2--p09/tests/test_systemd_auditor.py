import sys, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from systemd_auditor import audit_unit, parse_unit


class TestSystemdAuditorV2(unittest.TestCase):
    def test_uid_zero_flagged_and_backslash_continuation_parsed(self):
        unit = """
[Service]
User=0
NoNewPrivileges=yes
CapabilityBoundingSet= \\
  CAP_SYS_ADMIN \\
  CAP_NET_ADMIN
RestrictNamespaces=yes
ProtectSystem=yes
PrivateTmp=yes
MemoryMax=256M
"""
        parsed = parse_unit(unit)
        self.assertIn("CAP_SYS_ADMIN", parsed["Service"]["CapabilityBoundingSet"])
        res = audit_unit(unit, "root.service")
        self.assertFalse(res["unprivileged_privilege_locked"])
        rules = {f["rule"] for f in res["findings"]}
        self.assertIn("SYS-ROOT-USER", rules)
        self.assertNotIn("SYS-PROTECT-SYSTEM", rules)


if __name__ == "__main__":
    unittest.main()
