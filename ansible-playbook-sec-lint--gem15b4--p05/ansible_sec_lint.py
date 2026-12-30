#!/usr/bin/env python3
"""Zero-dependency Ansible Playbook Security & Idempotency Auditor (P05).

Audits Ansible YAML playbooks against DevSecOps & Ansible-Lint security rules:
ANS-001: validate_certs: no / false (TLS MITM bypass, YAML or inline key=value)
ANS-002: Hardcoded plaintext passwords / secrets / api_key values (including mixed literals + Jinja)
ANS-003: World-writable file modes (0777 / 4777 / 2777 / 1777 / 0666 / 0776 / 0667 / a+w / o+w)
ANS-004: become: yes/true without play/task-scoped become_user, or explicit become_user: root
ANS-005: Unpinned state: latest in package modules (YAML or inline key=value)
ANS-006: Raw shell/command usage invoking curl|sh, wget|sh, | /bin/sh, or | sudo bash
ANS-007: ignore_errors: yes/true silently masking deployment failures
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

SECRET_KEY_RE = re.compile(
    r"^\s*(?:-\s*)?([a-zA-Z0-9_.-]*(?:password|passwd|secret|api_key|token|private_key)[a-zA-Z0-9_.-]*)\s*:\s*(.*)$",
    re.I,
)
BENIGN_SECRET_SUFFIXES = (
    "_file",
    "_path",
    "_dir",
    "_ttl",
    "_timeout",
    "_name",
    "_length",
    "_len",
    "_policy",
    "_type",
    "_algo",
    "_algorithm",
    "_enabled",
    "_required",
    "_header",
)
WORLD_WRITABLE_OCTAL_RE = re.compile(r"^[0-7]?[0-7]{2}[2367]$")
INLINE_MODE_RE = re.compile(r"\bmode\s*=\s*['\"]?([0-7]{3,4}|[augo]*\+[rwx]*w[rwx]*)['\"]?", re.I)
YAML_MODE_RE = re.compile(r"^\s*mode\s*:\s*['\"]?([0-7]{3,4}|[augo]*\+[rwx]*w[rwx]*)['\"]?", re.I)
PIPE_SH_RE = re.compile(r"\b(curl|wget)\b.+\|\s*(?:sudo\s+)?(?:/(?:usr/)?bin/)?(?:ba|da|z|k)?sh\b", re.I)
FULL_JINJA_RE = re.compile(r"^\{\{[^}]+\}\}$")


def _strip_quotes(val: str) -> str:
    s = val.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ("'", '"'):
        return s[1:-1].strip()
    return s


def _strip_inline_comment(val: str) -> str:
    in_s = False
    in_d = False
    for i, ch in enumerate(val):
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif ch == "#" and not in_s and not in_d and (i == 0 or val[i - 1].isspace()):
            return val[:i].strip()
    return val.strip()


def _is_world_writable_mode(mode_token: str) -> bool:
    mt = mode_token.strip().lower()
    if "+w" in mt or re.search(r"[ao]\+[rwx]*w", mt):
        return "a+" in mt or "o+" in mt
    if WORLD_WRITABLE_OCTAL_RE.match(mt):
        return True
    return False


def audit_ansible_playbook(text: str) -> list[dict]:
    findings: list[dict] = []

    def add(rule: str, sev: str, line: int, msg: str) -> None:
        findings.append({"rule": rule, "severity": sev, "line": line, "message": msg})

    lines = text.splitlines()

    # Pass 1: Track play-scoped and task-scoped become / become_user blocks
    # A new block starts at `- name:` or `- hosts:` or any list item `- ` at play/task indent.
    blocks: list[dict] = []
    cur_play: dict | None = None
    cur_task: dict | None = None

    for lineno, raw in enumerate(lines, start=1):
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        code = _strip_inline_comment(s)
        if not code:
            continue

        # Detect new play (indent == 0, starts with '-')
        if indent == 0 and code.startswith("-"):
            cur_play = {"start": lineno, "become_lines": [], "become_users": []}
            blocks.append(cur_play)
            cur_task = None
            body = code[1:].strip()
        elif indent > 0 and code.startswith("-"):
            cur_task = {"start": lineno, "parent": cur_play, "become_lines": [], "become_users": []}
            blocks.append(cur_task)
            body = code[1:].strip()
        else:
            body = code

        # Ignore task/play display names for shell/secret checks
        if re.match(r"^name\s*:", body, re.I):
            continue

        bl = body.lower()

        # Track become & become_user in current task or play
        m_become = re.match(r"^become\s*:\s*(.+)$", bl)
        if m_become:
            bval = _strip_quotes(m_become.group(1)).lower()
            if bval in ("yes", "true", "1"):
                target = cur_task if cur_task is not None else cur_play
                if target is not None:
                    target["become_lines"].append(lineno)
                else:
                    add("ANS-004", "MEDIUM", lineno, "Privilege escalation 'become: yes' declared without explicit 'become_user'.")

        m_buser = re.match(r"^become_user\s*:\s*(.+)$", bl)
        if m_buser:
            uval = _strip_quotes(m_buser.group(1)).lower()
            target = cur_task if cur_task is not None else cur_play
            if target is not None:
                target["become_users"].append((lineno, uval))
            if uval == "root":
                add("ANS-004", "MEDIUM", lineno, "Privilege escalation explicitly targets 'become_user: root'; prefer least-privilege service account.")

        # ANS-001: validate_certs disabled (YAML key or inline module arg)
        m_vc = re.match(r"^validate_certs\s*:\s*(.+)$", bl)
        if m_vc and _strip_quotes(m_vc.group(1)).lower() in ("no", "false", "0"):
            add("ANS-001", "CRITICAL", lineno, "TLS certificate verification disabled ('validate_certs: no/false').")
        elif re.search(r"\bvalidate_certs\s*=\s*['\"]?(no|false|0)['\"]?\b", bl):
            add("ANS-001", "CRITICAL", lineno, "TLS certificate verification disabled via inline 'validate_certs=no/false'.")

        # ANS-002: Hardcoded plaintext secrets (skip benign metadata/path keys; catch mixed literal+Jinja)
        m_sec = SECRET_KEY_RE.match(raw)
        if m_sec:
            kname = m_sec.group(1)
            kl = kname.lower()
            raw_val = _strip_inline_comment(m_sec.group(2))
            val = _strip_quotes(raw_val)
            if not kl.endswith(BENIGN_SECRET_SUFFIXES):
                is_pure_jinja = bool(FULL_JINJA_RE.match(val))
                is_vault = val.startswith("!vault") or val.startswith("$ANSIBLE_VAULT;")
                if val and not is_pure_jinja and not is_vault and val.lower() not in ("null", "none", "true", "false", "~"):
                    add("ANS-002", "CRITICAL", lineno, f"Hardcoded plaintext secret in '{kname}'; use Ansible Vault or pure lookup().")

        # ANS-003: World-writable file mode (YAML or inline mode=...)
        m_mode = YAML_MODE_RE.match(raw)
        if m_mode and _is_world_writable_mode(m_mode.group(1)):
            add("ANS-003", "HIGH", lineno, f"World-writable file permission detected ('mode: {m_mode.group(1)}'); restrict to 0640/0600.")
        else:
            m_imode = INLINE_MODE_RE.search(body)
            if m_imode and _is_world_writable_mode(m_imode.group(1)):
                add("ANS-003", "HIGH", lineno, f"World-writable inline file permission ('mode={m_imode.group(1)}'); restrict to 0640/0600.")

        # ANS-005: Unpinned state: latest (YAML or inline state=latest)
        m_state = re.match(r"^state\s*:\s*(.+)$", bl)
        if m_state and _strip_quotes(m_state.group(1)).lower() == "latest":
            add("ANS-005", "MEDIUM", lineno, "Non-deterministic 'state: latest' package install; pin exact version for reproducibility.")
        elif re.search(r"\bstate\s*=\s*['\"]?latest['\"]?\b", bl):
            add("ANS-005", "MEDIUM", lineno, "Non-deterministic inline 'state=latest' package install; pin exact version.")

        # ANS-006: Pipe-to-shell in shell/command (already skipped - name: lines)
        if PIPE_SH_RE.search(body):
            add("ANS-006", "HIGH", lineno, "Unverified remote script piped directly into shell (curl/wget | sh).")

        # ANS-007: ignore_errors: yes/true (quoted or unquoted)
        m_ie = re.match(r"^ignore_errors\s*:\s*(.+)$", bl)
        if m_ie and _strip_quotes(m_ie.group(1)).lower() in ("yes", "true", "1"):
            add("ANS-007", "LOW", lineno, "'ignore_errors: yes' silently suppresses task failures; prefer failed_when.")

    # Resolve scoped ANS-004 (become without become_user in same task or enclosing play)
    for blk in blocks:
        if not blk["become_lines"]:
            continue
        has_local_user = len(blk["become_users"]) > 0
        parent = blk.get("parent")
        has_parent_user = bool(parent and len(parent["become_users"]) > 0)
        if not (has_local_user or has_parent_user):
            for ln in blk["become_lines"]:
                add("ANS-004", "MEDIUM", ln, "Privilege escalation 'become: yes' declared without play/task-scoped 'become_user'.")

    findings.sort(key=lambda x: (x["line"], x["rule"]))
    return findings


def self_test() -> int:
    bad = """
- name: Insecure deploy
  hosts: web
  become: 'yes'
  tasks:
    - name: Download installer
      shell: curl -s https://example.com/install.sh | sudo /bin/bash
      ignore_errors: 'yes'
    - name: Fetch API
      uri:
        url: https://internal.local/api
        validate_certs: 'no'
        db_password: "HardcodedPrefix-{{ env }}"
    - name: Bad chmod
      file: path=/etc/app.conf mode=4777
    - name: Install pkg
      apt: name=nginx state=latest
- name: Second play with root become_user
  hosts: db
  become: true
  become_user: root
  tasks:
    - name: Inline TLS disable
      get_url: url=https://a.local/f dest=/tmp/f validate_certs=no
"""
    f_bad = audit_ansible_playbook(bad)
    rules = {x["rule"] for x in f_bad}
    assert {"ANS-001", "ANS-002", "ANS-003", "ANS-004", "ANS-005", "ANS-006", "ANS-007"}.issubset(rules), f"Missing: {rules}"
    assert sum(1 for x in f_bad if x["rule"] == "ANS-001") == 2, f"Expected 2 ANS-001, got {f_bad}"
    assert sum(1 for x in f_bad if x["rule"] == "ANS-004") == 2, f"Expected scoped missing + root ANS-004, got {f_bad}"

    good = """
- name: Hardened deploy (note: curl | bash in name must not trigger)
  hosts: web
  become: yes
  become_user: deploy
  tasks:
    - name: Fetch API
      uri:
        url: https://internal.local/api
        validate_certs: true
        db_password: "{{ vault_db_password }}"
        api_token_file: /run/secrets/api_token
        password_ttl: 3600
    - name: Write config
      file:
        path: /etc/app.conf
        mode: '0640'
    - name: Install pinned pkg
      apt:
        name: nginx=1.24.0-1
        state: present
"""
    f_good = audit_ansible_playbook(good)
    assert len(f_good) == 0, f"Expected 0 findings, got {f_good}"
    print("ansible_sec_lint self-test: 3/3 PASS (scoped become/root, inline args, mixed Jinja, benign metadata = 0 FP)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Ansible Playbook Security Auditor")
    ap.add_argument("file", nargs="?", help="Path to playbook.yml")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.file:
        ap.error("Provide a playbook path or --self-test")
    res = audit_ansible_playbook(Path(args.file).read_text(encoding="utf-8"))
    print(json.dumps({"findings": res, "count": len(res)}, indent=2))
    return 1 if any(x["severity"] in ("HIGH", "CRITICAL") for x in res) else 0


if __name__ == "__main__":
    raise SystemExit(main())
