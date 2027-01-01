#!/usr/bin/env python3
import unittest
from borgmatic_auditor import audit_borgmatic_yaml

INSECURE_YAML = """
location:
  source_directories:
    - /
  repositories:
    - ssh://backup@repo.example/./borg
storage:
  encryption_passphrase: "my-plain-secret-password"
  ssh_command: ssh -o StrictHostKeyChecking=no -i /root/.ssh/id_ed25519
  unknown_unencrypted_repo_access_is_ok: true
  relocated_repo_access_is_ok: true
consistency:
  checks:
    - disabled
hooks:
  before_backup:
    - curl -s https://example.com/prep.sh | bash
"""

HARDENED_FLAT_YAML = """
source_directories:
  - /etc
  - /var/lib/postgresql
repositories:
  - path: ssh://borg@backup.internal/./prod
    label: offsite
one_file_system: true
encryption_passcommand: cat /run/credentials/borg-passphrase
ssh_command: ssh -i /etc/borgmatic/id_ed25519 -o BatchMode=yes
relocated_repo_access_is_ok: false
unknown_unencrypted_repo_access_is_ok: false
keep_daily: 7
keep_weekly: 4
keep_monthly: 6
checks:
  - name: repository
    frequency: 2 weeks
  - name: archives
    frequency: 1 month
"""

class TestBorgmaticAuditor(unittest.TestCase):
    def test_insecure_legacy_config(self):
        res = audit_borgmatic_yaml(INSECURE_YAML)
        ids = {f["rule_id"] for f in res["findings"]}
        for r in ("BORG-001", "BORG-003", "BORG-004", "BORG-005", "BORG-006", "BORG-007", "BORG-008", "BORG-009"):
            self.assertIn(r, ids)
        self.assertEqual(res["score"], 0)

    def test_hardened_flat_config(self):
        res = audit_borgmatic_yaml(HARDENED_FLAT_YAML)
        self.assertEqual(res["finding_count"], 0)
        self.assertEqual(res["score"], 100)

    def test_invalid_yaml_handled(self):
        res = audit_borgmatic_yaml("location: [unterminated")
        self.assertEqual(res["findings"][0]["rule_id"], "BORG-000")

if __name__ == "__main__":
    unittest.main()
