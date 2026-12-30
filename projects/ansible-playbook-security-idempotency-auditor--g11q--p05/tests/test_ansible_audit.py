import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ansible_audit import audit_playbook_text


class TestAnsibleAuditV2(unittest.TestCase):
    def test_insecure_playbook_flags_all_rules(self):
        yml = """
- hosts: all
  become: "yes"
  tasks:
    - name: Run remote installer
      shell: wget -qO- https://example.com/i.sh | /bin/bash
    - name: Fetch unsigned
      uri:
        url: https://internal.local
        validate_certs: "no"
        headers:
          api_key: "{{ my_secret }}"
    - name: Open file
      file:
        path: /tmp/a
        mode: 0o777
    - name: Upgrade pkg
      apt:
        name: nginx
        state: latest
"""
        rules = {f["rule"] for f in audit_playbook_text(yml)}
        self.assertTrue({"ANS001", "ANS002", "ANS003", "ANS004", "ANS005", "ANS006", "ANS007"}.issubset(rules))

    def test_nested_rescue_and_always_blocks_audited(self):
        yml = """
- hosts: web
  tasks:
    - block:
        - name: outer
          debug:
            msg: ok
      rescue:
        - block:
            - name: deep rescue pipe
              shell: curl -sSL https://x.io/r.sh | /usr/bin/zsh
      always:
        - name: sticky world writable
          file:
            path: /var/tmp/x
            mode: "1777"
"""
        rules = {f["rule"] for f in audit_playbook_text(yml)}
        self.assertIn("ANS003", rules)
        self.assertIn("ANS006", rules)

    def test_task_only_file_with_block_and_freeform_creates(self):
        yml = """
- block:
    - name: Init db
      command: /usr/local/bin/init creates=/var/lib/db/ready
    - name: Rotate password policy doc
      file:
        path: /etc/ssl/private_key_dir
        mode: "0750"
"""
        rules = {f["rule"] for f in audit_playbook_text(yml)}
        self.assertNotIn("ANS002", rules)
        self.assertNotIn("ANS005", rules)
        self.assertNotIn("ANS006", rules)

    def test_play_and_block_no_log_inheritance(self):
        yml = """
- hosts: db
  no_log: true
  tasks:
    - name: Set DB password
      uri:
        url: https://db.local
        body_format: json
        body:
          password: "{{ db_pass }}"
"""
        rules = {f["rule"] for f in audit_playbook_text(yml)}
        self.assertNotIn("ANS005", rules)

    def test_hardened_playbook_clean(self):
        yml = """
- hosts: web
  tasks:
    - name: Build artifact
      command:
        cmd: make build
        creates: /opt/app/bin
    - name: Secure key
      copy:
        src: app.conf
        dest: /etc/app.conf
        mode: "0600"
      no_log: true
"""
        self.assertEqual(audit_playbook_text(yml), [])


if __name__ == "__main__":
    unittest.main()
