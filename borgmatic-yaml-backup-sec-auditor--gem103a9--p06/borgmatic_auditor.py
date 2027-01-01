#!/usr/bin/env python3
"""Borgmatic YAML Backup Security & Reliability Auditor."""
import argparse, json, re, sys
from dataclasses import dataclass, asdict
from typing import List, Dict
import yaml

@dataclass
class Finding:
    rule_id: str
    severity: str
    section: str
    message: str
    remediation: str

def _flatten_config(cfg: dict) -> dict:
    """Support both legacy sectioned (location/storage/retention/consistency/hooks) and modern flat Borgmatic >=1.8 configs."""
    flat = {}
    if not isinstance(cfg, dict):
        return flat
    for sec in ("location", "storage", "retention", "consistency", "hooks"):
        if isinstance(cfg.get(sec), dict):
            flat.update(cfg[sec])
    for k, v in cfg.items():
        if k not in ("location", "storage", "retention", "consistency", "hooks"):
            flat[k] = v
    return flat

def audit_borgmatic_yaml(content: str) -> Dict:
    findings: List[Finding] = []
    try:
        raw = yaml.safe_load(content) or {}
    except yaml.YAMLError as exc:
        return {"score": 0, "risk_score": 100, "finding_count": 1, "findings": [asdict(Finding(
            "BORG-000", "CRITICAL", "yaml", f"Invalid YAML syntax: {exc}", "Fix YAML syntax errors."
        ))]}
    cfg = _flatten_config(raw)

    # BORG-001: Plaintext encryption_passphrase
    if cfg.get("encryption_passphrase"):
        findings.append(Finding(
            "BORG-001", "CRITICAL", "storage",
            "Plaintext 'encryption_passphrase' stored directly in Borgmatic YAML.",
            "Replace with 'encryption_passcommand' reading from a root-only secret file or credential manager."
        ))
    elif not cfg.get("encryption_passcommand"):
        findings.append(Finding(
            "BORG-002", "HIGH", "storage",
            "Neither 'encryption_passcommand' nor passphrase credential source is configured.",
            "Configure 'encryption_passcommand' and initialize repo with repokey-blake2 or repokey-aes-ocb."
        ))

    # BORG-003: SSH StrictHostKeyChecking=no or UserKnownHostsFile=/dev/null
    ssh_cmd = str(cfg.get("ssh_command", ""))
    if re.search(r"StrictHostKeyChecking\s*=\s*(no|off)", ssh_cmd, re.I) or "/dev/null" in ssh_cmd:
        findings.append(Finding(
            "BORG-003", "CRITICAL", "storage",
            f"Insecure SSH host key verification disabled in ssh_command: '{ssh_cmd}'.",
            "Remove StrictHostKeyChecking=no and pin repository SSH host keys in known_hosts."
        ))

    # BORG-004: unknown_unencrypted_repo_access_is_ok
    if cfg.get("unknown_unencrypted_repo_access_is_ok") is True:
        findings.append(Finding(
            "BORG-004", "CRITICAL", "storage",
            "unknown_unencrypted_repo_access_is_ok is true, allowing silent unencrypted repo substitution.",
            "Set unknown_unencrypted_repo_access_is_ok: false (or remove it)."
        ))

    # BORG-005: relocated_repo_access_is_ok
    if cfg.get("relocated_repo_access_is_ok") is True:
        findings.append(Finding(
            "BORG-005", "HIGH", "storage",
            "relocated_repo_access_is_ok is true, bypassing Borg repository relocation MITM protection.",
            "Set relocated_repo_access_is_ok: false."
        ))

    # BORG-006: Missing retention policy
    ret_keys = ("keep_hourly", "keep_daily", "keep_weekly", "keep_monthly", "keep_yearly", "keep_within")
    if not any(cfg.get(k) for k in ret_keys):
        findings.append(Finding(
            "BORG-006", "MEDIUM", "retention",
            "No retention policy (keep_daily/keep_weekly/keep_monthly) configured; unbounded storage growth risk.",
            "Define explicit retention rules such as keep_daily: 7, keep_weekly: 4, keep_monthly: 6."
        ))

    # BORG-007: Missing or disabled consistency checks
    checks = cfg.get("checks")
    if not checks or (isinstance(checks, list) and any(
        (isinstance(c, dict) and c.get("name") == "disabled") or c == "disabled" for c in checks
    )):
        findings.append(Finding(
            "BORG-007", "HIGH", "consistency",
            "Repository consistency checks are missing or disabled; silent backup corruption will go undetected.",
            "Configure checks with repository, archives, and data/extract verification schedules."
        ))

    # BORG-008: Overly broad source_directories (root '/')
    srcs = cfg.get("source_directories") or []
    if "/" in srcs:
        findings.append(Finding(
            "BORG-008", "MEDIUM", "location",
            "Root directory '/' included in source_directories; risks backing up /proc, /sys, /dev, and secrets.",
            "Enumerate explicit data directories (e.g., /etc, /var/lib, /home) and set one_file_system: true."
        ))

    # BORG-009: Dangerous shell hook patterns (curl|sh, chmod 777, eval)
    hook_entries = []
    for hk in ("before_backup", "after_backup", "before_everything", "after_everything", "on_error"):
        cmds = cfg.get(hk)
        if isinstance(cmds, str):
            hook_entries.append((hk, cmds))
        elif isinstance(cmds, list):
            for c in cmds:
                hook_entries.append((hk, str(c)))
    for item in (cfg.get("commands") or []):
        if isinstance(item, dict):
            run_val = item.get("run")
            label = f"commands({item.get('before') or item.get('after') or 'hook'})"
            if isinstance(run_val, str):
                hook_entries.append((label, run_val))
            elif isinstance(run_val, list):
                for c in run_val:
                    hook_entries.append((label, str(c)))
    for hk, cs in hook_entries:
        if re.search(r"(curl|wget).*\|\s*(sh|bash)|chmod\s+777|\beval\b", cs, re.I):
            findings.append(Finding(
                "BORG-009", "HIGH", "hooks",
                f"Risky shell command in {hk}: '{cs}'.",
                "Avoid piped remote execution, eval, or world-writable chmod 777 in backup hooks."
            ))

    # BORG-010: Missing repositories
    if not cfg.get("repositories"):
        findings.append(Finding(
            "BORG-010", "HIGH", "location",
            "No backup 'repositories' configured.",
            "Specify at least one encrypted local or remote Borg repository."
        ))

    weights = {"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 5}
    risk = min(100, sum(weights[f.severity] for f in findings))
    return {
        "score": max(0, 100 - risk),
        "risk_score": risk,
        "finding_count": len(findings),
        "findings": [asdict(f) for f in findings],
    }

def main():
    ap = argparse.ArgumentParser(description="Audit Borgmatic YAML backup config.")
    ap.add_argument("file", help="Path to borgmatic config.yaml")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    res = audit_borgmatic_yaml(open(args.file, encoding="utf-8").read())
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"Borgmatic Security Score: {res['score']}/100 ({res['finding_count']} findings)")
        for f in res["findings"]:
            print(f"  [{f['severity']}] {f['rule_id']} ({f['section']}): {f['message']}")
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res["findings"]) else 0)

if __name__ == "__main__":
    main()
