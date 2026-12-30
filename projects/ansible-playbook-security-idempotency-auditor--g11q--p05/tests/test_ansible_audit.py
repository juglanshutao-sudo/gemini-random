import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from ansible_audit import audit_playbook_text


class TestAnsibleAudit(unittest.TestCase):
    def test_insecure_playbook_flags_rules(self):
        yml = """
- hosts: all
  become: true
  tasks:
    - name: Install via curl pipe
      ansible.builtin.shell: curl -sSL https://example.com/install.sh | bash
    - name: Download insecurely
      ansible.builtin.get_url:
        url: https://internal.local/app.tar.gz
        dest: /tmp/app.tar.gz
        validate_certs: false
    - name: Set DB password
      ansible.builtin.lineinfile:
        path: /etc/app.conf
        line: "db_password=supersecret"
    - name: Open permissions
      ansible.builtin.file:
        path: /var/app
        mode: "0777"
    - name: Upgrade latest
      ansible.builtin.apt:
        name: nginx
        state: latest
"""
        rules = {f["rule"] for f in audit_playbook_text(yml)}
        for r in ("ANS001", "ANS002", "ANS003", "ANS004", "ANS005", "ANS006", "ANS007"):
            self.assertIn(r, rules)

    def test_hardened_playbook_clean(self):
        yml = """
- hosts: web
  tasks:
    - name: Run migration once
      ansible.builtin.command:
        cmd: /usr/local/bin/migrate
        creates: /var/lib/app/.migrated
    - name: Configure secret safely
      ansible.builtin.copy:
        content: "api_key={{ vault_key }}"
        dest: /etc/app/secret.env
        mode: "0600"
      no_log: true
"""
        self.assertEqual(audit_playbook_text(yml), [])


if __name__ == "__main__":
    unittest.main()
