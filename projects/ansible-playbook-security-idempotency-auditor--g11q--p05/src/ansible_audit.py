"""Offline Ansible Playbook Security & Idempotency Auditor CLI."""
import argparse
import json
import re
import sys
from pathlib import Path
import yaml

SECRET_KEY_RE = re.compile(r"(password|passwd|secret|token|api_key|private_key|credential)", re.IGNORECASE)
SHELL_MODS = {"shell", "ansible.builtin.shell", "command", "ansible.builtin.command", "raw", "ansible.builtin.raw"}
HTTP_MODS = {"uri", "ansible.builtin.uri", "get_url", "ansible.builtin.get_url"}
PKG_MODS = {"apt", "ansible.builtin.apt", "yum", "ansible.builtin.yum", "dnf", "ansible.builtin.dnf", "package", "ansible.builtin.package", "pip", "ansible.builtin.pip"}
FILE_MODS = {"file", "ansible.builtin.file", "copy", "ansible.builtin.copy", "template", "ansible.builtin.template"}


def _iter_tasks(doc):
    """Yield (play_idx, task_dict) from a playbook or task-list YAML document."""
    if not isinstance(doc, list):
        return
    for idx, item in enumerate(doc):
        if not isinstance(item, dict):
            continue
        has_play_sections = any(k in item for k in ("tasks", "pre_tasks", "post_tasks", "handlers"))
        if has_play_sections:
            for sec in ("pre_tasks", "tasks", "post_tasks", "handlers"):
                for t in item.get(sec) or []:
                    if isinstance(t, dict):
                        yield idx, t
                        if isinstance(t.get("block"), list):
                            for bt in t["block"]:
                                if isinstance(bt, dict):
                                    yield idx, bt
        else:
            yield 0, item


def audit_playbook_text(text):
    findings = []
    try:
        docs = list(yaml.safe_load_all(text))
    except yaml.YAMLError as exc:
        return [{"rule": "ANS000", "severity": "HIGH", "message": f"Invalid YAML syntax: {exc}"}]

    for doc in docs:
        if not isinstance(doc, list):
            continue
        for play_idx, play in enumerate(doc):
            if isinstance(play, dict) and play.get("become") is True and not play.get("become_user"):
                if "tasks" in play or "hosts" in play:
                    findings.append({
                        "rule": "ANS001",
                        "severity": "MEDIUM",
                        "message": f"Play #{play_idx}: play-level become: true grants root to every task; scope become per-task.",
                    })

        for play_idx, task in _iter_tasks(doc):
            tname = task.get("name", f"unnamed-task-{play_idx}")
            # ANS002: shell/command/raw without creates/removes/changed_when
            for mod in SHELL_MODS:
                if mod in task:
                    args = task.get(mod)
                    cmd_str = args if isinstance(args, str) else json.dumps(args, default=str)
                    has_guard = bool(task.get("changed_when") is not None)
                    if isinstance(args, dict) and (args.get("creates") or args.get("removes")):
                        has_guard = True
                    if isinstance(task.get("args"), dict) and (task["args"].get("creates") or task["args"].get("removes")):
                        has_guard = True
                    if not has_guard:
                        findings.append({
                            "rule": "ANS002",
                            "severity": "MEDIUM",
                            "message": f"Task '{tname}' uses '{mod}' without creates/removes/changed_when (non-idempotent).",
                        })
                    if "curl " in cmd_str and ("| sh" in cmd_str or "| bash" in cmd_str):
                        findings.append({
                            "rule": "ANS003",
                            "severity": "CRITICAL",
                            "message": f"Task '{tname}' pipes remote curl output directly into a shell.",
                        })

            # ANS004: validate_certs: false
            for mod in HTTP_MODS:
                if mod in task and isinstance(task[mod], dict):
                    if task[mod].get("validate_certs") is False:
                        findings.append({
                            "rule": "ANS004",
                            "severity": "HIGH",
                            "message": f"Task '{tname}' disables TLS certificate validation (validate_certs: false).",
                        })

            # ANS005: Secret-like vars/args without no_log: true
            serialized = json.dumps(task, default=str)
            if SECRET_KEY_RE.search(serialized) and task.get("no_log") is not True:
                findings.append({
                    "rule": "ANS005",
                    "severity": "HIGH",
                    "message": f"Task '{tname}' references secret/credential fields without no_log: true.",
                })

            # ANS006: world-writable file mode (0777 / 777 / a+w)
            for mod in FILE_MODS:
                if mod in task and isinstance(task[mod], dict):
                    mode = task[mod].get("mode")
                    if mode is not None:
                        m_str = str(mode).strip()
                        if m_str in ("0777", "777", "0666", "666") or "a+w" in m_str or "o+w" in m_str:
                            findings.append({
                                "rule": "ANS006",
                                "severity": "HIGH",
                                "message": f"Task '{tname}' sets world-writable file mode '{m_str}'.",
                            })

            # ANS007: unpinned package state: latest
            for mod in PKG_MODS:
                if mod in task and isinstance(task[mod], dict):
                    if str(task[mod].get("state", "")).lower() == "latest":
                        findings.append({
                            "rule": "ANS007",
                            "severity": "LOW",
                            "message": f"Task '{tname}' uses state: latest in '{mod}', risking non-reproducible upgrades.",
                        })

    return findings


def main(argv=None):
    parser = argparse.ArgumentParser(description="Ansible Playbook Security & Idempotency Auditor")
    parser.add_argument("file", help="Path to Ansible playbook YAML")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    args = parser.parse_args(argv)
    text = Path(args.file).read_text(encoding="utf-8")
    findings = audit_playbook_text(text)
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']}: {f['message']}")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
