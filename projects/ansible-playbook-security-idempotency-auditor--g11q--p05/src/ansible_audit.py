"""Offline Ansible Playbook Security & Idempotency Auditor CLI (V2)."""
import argparse
import json
import re
import sys
from pathlib import Path
import yaml

SECRET_KEY_RE = re.compile(r"(password|passwd|secret|token|api_key|private_key|credential)", re.IGNORECASE)
SECRET_ASSIGN_RE = re.compile(
    r"(?:password|passwd|secret|token|api_key|private_key|credential)\s*[:=]\s*\S+",
    re.IGNORECASE,
)
PIPE_SHELL_RE = re.compile(
    r"\b(curl|wget)\b.*\|\s*(?:/usr)?(?:/bin/)?(sh|bash|zsh|dash|ksh)\b",
    re.IGNORECASE | re.DOTALL,
)
FREEFORM_GUARD_RE = re.compile(r"\b(?:creates|removes)=\S+")
SYMBOLIC_WORLD_W_RE = re.compile(r"(?:^|,)[ugo]*[ao][ugo]*[+=][rwxXst]*w", re.IGNORECASE)

SHELL_MODS = {"shell", "ansible.builtin.shell", "command", "ansible.builtin.command", "raw", "ansible.builtin.raw"}
HTTP_MODS = {"uri", "ansible.builtin.uri", "get_url", "ansible.builtin.get_url"}
PKG_MODS = {
    "apt", "ansible.builtin.apt", "yum", "ansible.builtin.yum", "dnf", "ansible.builtin.dnf",
    "package", "ansible.builtin.package", "pip", "ansible.builtin.pip",
}
FILE_MODS = {"file", "ansible.builtin.file", "copy", "ansible.builtin.copy", "template", "ansible.builtin.template"}
BENIGN_SECRET_SKIP_KEYS = {"name", "path", "dest", "src", "creates", "removes", "register", "tags", "when"}


def _as_bool(val, default=False):
    if val is None:
        return default
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return bool(val)
    s = str(val).strip().lower()
    if s in ("true", "yes", "1", "on"):
        return True
    if s in ("false", "no", "0", "off"):
        return False
    return default


def _is_world_writable_mode(mode):
    if mode is None:
        return False
    if isinstance(mode, bool):
        return False
    if isinstance(mode, int):
        return (mode & 0o002) != 0
    s = str(mode).strip()
    if not s:
        return False
    if SYMBOLIC_WORLD_W_RE.search(s):
        return True
    # Octal string forms: "0777", "777", "1777", "0o777", "0666"
    s_clean = s[2:] if s.lower().startswith("0o") else s
    if re.fullmatch(r"[0-7]{3,4}", s_clean):
        val = int(s_clean, 8)
        return (val & 0o002) != 0
    return False


def _has_secret_exposure(obj, parent_key=None):
    """Inspect task parameters/vars/env for secret fields while ignoring benign names/paths."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            ks = str(k)
            if ks in BENIGN_SECRET_SKIP_KEYS:
                continue
            if SECRET_KEY_RE.search(ks):
                return True
            if _has_secret_exposure(v, ks):
                return True
        return False
    if isinstance(obj, list):
        return any(_has_secret_exposure(item, parent_key) for item in obj)
    if isinstance(obj, str):
        if parent_key in BENIGN_SECRET_SKIP_KEYS:
            return False
        if SECRET_ASSIGN_RE.search(obj):
            return True
        if "{{" in obj and SECRET_KEY_RE.search(obj):
            return True
    return False


def _walk_tasks(task_list, play_idx, inherited_no_log=False):
    """Recursively yield (play_idx, task_dict, effective_no_log) across nested block/rescue/always."""
    if not isinstance(task_list, list):
        return
    for t in task_list:
        if not isinstance(t, dict):
            continue
        if "no_log" in t:
            eff_no_log = _as_bool(t.get("no_log"), default=False)
        else:
            eff_no_log = inherited_no_log
        has_block = any(isinstance(t.get(bk), list) for bk in ("block", "rescue", "always"))
        if has_block:
            for bk in ("block", "rescue", "always"):
                if isinstance(t.get(bk), list):
                    yield from _walk_tasks(t[bk], play_idx, eff_no_log)
        else:
            yield play_idx, t, eff_no_log


def _iter_tasks(doc):
    """Yield (play_idx, task_dict, effective_no_log) from a playbook or task-list YAML document."""
    if not isinstance(doc, list):
        return
    for idx, item in enumerate(doc):
        if not isinstance(item, dict):
            continue
        has_play_sections = any(k in item for k in ("tasks", "pre_tasks", "post_tasks", "handlers"))
        if has_play_sections:
            play_no_log = _as_bool(item.get("no_log"), default=False)
            for sec in ("pre_tasks", "tasks", "post_tasks", "handlers"):
                if isinstance(item.get(sec), list):
                    yield from _walk_tasks(item[sec], idx, play_no_log)
        else:
            yield from _walk_tasks([item], 0, False)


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
            if isinstance(play, dict) and _as_bool(play.get("become")) and not play.get("become_user"):
                if "tasks" in play or "hosts" in play:
                    findings.append({
                        "rule": "ANS001",
                        "severity": "MEDIUM",
                        "message": f"Play #{play_idx}: play-level become: true grants root to every task; scope become per-task.",
                    })

        for play_idx, task, eff_no_log in _iter_tasks(doc):
            tname = task.get("name", f"unnamed-task-{play_idx}")

            # ANS002 & ANS003: shell/command/raw idempotency & remote pipe-to-shell
            for mod in SHELL_MODS:
                if mod in task:
                    args = task.get(mod)
                    cmd_str = args if isinstance(args, str) else json.dumps(args, default=str)
                    has_guard = bool(task.get("changed_when") is not None)
                    if isinstance(args, dict) and (args.get("creates") or args.get("removes")):
                        has_guard = True
                    if isinstance(args, str) and FREEFORM_GUARD_RE.search(args):
                        has_guard = True
                    if isinstance(task.get("args"), dict) and (task["args"].get("creates") or task["args"].get("removes")):
                        has_guard = True
                    if not has_guard:
                        findings.append({
                            "rule": "ANS002",
                            "severity": "MEDIUM",
                            "message": f"Task '{tname}' uses '{mod}' without creates/removes/changed_when (non-idempotent).",
                        })
                    if PIPE_SHELL_RE.search(cmd_str):
                        findings.append({
                            "rule": "ANS003",
                            "severity": "CRITICAL",
                            "message": f"Task '{tname}' pipes remote curl/wget output directly into a shell.",
                        })

            # ANS004: validate_certs: false (coerced bool)
            for mod in HTTP_MODS:
                if mod in task and isinstance(task[mod], dict):
                    if "validate_certs" in task[mod] and _as_bool(task[mod].get("validate_certs"), default=True) is False:
                        findings.append({
                            "rule": "ANS004",
                            "severity": "HIGH",
                            "message": f"Task '{tname}' disables TLS certificate validation (validate_certs: false).",
                        })

            # ANS005: Secret-like vars/args without effective no_log: true
            if _has_secret_exposure(task) and not eff_no_log:
                findings.append({
                    "rule": "ANS005",
                    "severity": "HIGH",
                    "message": f"Task '{tname}' references secret/credential fields without no_log: true.",
                })

            # ANS006: world-writable file mode (int octal, string octal, symbolic)
            for mod in FILE_MODS:
                if mod in task and isinstance(task[mod], dict):
                    mode = task[mod].get("mode")
                    if _is_world_writable_mode(mode):
                        findings.append({
                            "rule": "ANS006",
                            "severity": "HIGH",
                            "message": f"Task '{tname}' sets world-writable file mode '{mode}'.",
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
