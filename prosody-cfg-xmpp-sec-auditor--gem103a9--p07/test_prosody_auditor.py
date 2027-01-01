#!/usr/bin/env python3
import unittest
from prosody_auditor import audit_prosody_cfg

INSECURE_LUA = """
c2s_require_encryption = false
s2s_require_encryption = false
s2s_secure_auth = false
allow_registration = true
authentication = "internal_plain"
ssl = { protocol = "tlsv1_1" }
admin_interfaces = { "*" }
modules_enabled = { "roster", "admin_telnet" }
consider_bosh_secure = true
"""

HARDENED_LUA = """
-- c2s_require_encryption = false
--[[ authentication = "internal_plain" ]]
c2s_require_encryption = true
s2s_require_encryption = true
s2s_secure_auth = true
allow_registration = false
authentication = "internal_hashed"
ssl = { protocol = "tlsv1_2+" }
admin_interfaces = { "127.0.0.1" }
modules_enabled = { "roster", "admin_shell", "tls" }
"""

class TestProsodyAuditor(unittest.TestCase):
    def test_insecure_lua_flags_all(self):
        res = audit_prosody_cfg(INSECURE_LUA)
        ids = {f["rule_id"] for f in res["findings"]}
        for r in ("PROSODY-001", "PROSODY-002", "PROSODY-003", "PROSODY-004",
                  "PROSODY-005", "PROSODY-006", "PROSODY-007", "PROSODY-008", "PROSODY-009"):
            self.assertIn(r, ids)

    def test_hardened_lua_clean(self):
        res = audit_prosody_cfg(HARDENED_LUA)
        self.assertEqual(res["finding_count"], 0)
        self.assertEqual(res["score"], 100)

if __name__ == "__main__":
    unittest.main()
