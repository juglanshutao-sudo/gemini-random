#!/usr/bin/env python3
"""Sudoers Policy Security Auditor (Batch 26 P05, V3 hardened)."""
import argparse, json, re, sys
from dataclasses import dataclass, asdict
from typing import List, Dict, Set

GTFOBINS = {
    "vim", "vi", "nano", "less", "more", "awk", "gawk", "python", "python3",
    "perl", "ruby", "bash", "sh", "zsh", "find", "tar", "zip", "env", "tee",
    "nmap", "gdb", "node", "php", "lua", "ed", "man", "git", "ftp", "ssh",
    "docker", "kubectl", "systemctl", "journalctl", "mount", "dd", "cp", "mv",
}
DANGEROUS_ENV = {"LD_PRELOAD", "LD_LIBRARY_PATH", "PYTHONPATH", "PERL5OPT", "RUBYOPT", "BASH_ENV", "ENV"}


@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    message: str
    remediation: str


def join_continuations(text: str) -> List[tuple]:
    """Join backslash-continued logical lines while preserving the starting 1-based line number."""
    raw_lines = text.splitlines()
    logical = []
    i = 0
    while i < len(raw_lines):
        start_ln = i + 1
        buf = raw_lines[i]
        while buf.rstrip().endswith("\\") and i + 1 < len(raw_lines):
            buf = buf.rstrip()[:-1] + " " + raw_lines[i + 1].lstrip()
            i += 1
        logical.append((start_ln, buf))
        i += 1
    return logical


def strip_comment(line: str) -> str:
    s = line.strip()
    if s.startswith("#includedir") or s.startswith("#include") or s.startswith("@includedir") or s.startswith("@include"):
        return s
    if "#" in s:
        s = s.split("#", 1)[0].strip()
    return s


def audit_sudoers(text: str) -> List[Finding]:
    findings: List[Finding] = []
    cmnd_aliases: Dict[str, List[str]] = {}
    logical_lines = join_continuations(text)

    # First pass: collect Cmnd_Alias definitions
    for _, raw in logical_lines:
        s = strip_comment(raw)
        if not s:
            continue
        m_alias = re.match(r"^Cmnd_Alias\s+([A-Z0-9_]+)\s*=\s*(.+)$", s)
        if m_alias:
            name = m_alias.group(1)
            cmds = [c.strip() for c in m_alias.group(2).split(",") if c.strip()]
            cmnd_aliases[name] = cmds

    for ln, raw in logical_lines:
        s = strip_comment(raw)
        if not s:
            continue
        if s.startswith("#includedir") or s.startswith("@includedir") or s.startswith("#include") or s.startswith("@include"):
            if "/tmp" in s or "/var/tmp" in s or "/home/" in s:
                findings.append(Finding(
                    "SUDO-007", "HIGH", ln,
                    f"Includedir/include references untrusted or user-writable path: {s}",
                    "Restrict #includedir to root-owned 0750 directories like /etc/sudoers.d."
                ))
            continue
        if re.match(r"^(User_Alias|Runas_Alias|Host_Alias|Cmnd_Alias)\b", s):
            continue
        if re.match(r"^Defaults\b", s):
            if re.search(r"(!env_reset|env_reset\s*=\s*false)", s, re.I):
                findings.append(Finding(
                    "SUDO-001", "HIGH", ln,
                    "Defaults disables env_reset, allowing caller environment injection.",
                    "Remove !env_reset and enforce Defaults env_reset."
                ))
            # Only flag dangerous env vars when added/assigned (not removed via -= or env_delete)
            if not re.search(r"\b(env_keep\s*-=|env_delete\b)", s):
                for ev in DANGEROUS_ENV:
                    if re.search(rf"\b{ev}\b", s):
                        findings.append(Finding(
                            "SUDO-002", "CRITICAL", ln,
                            f"Defaults preserves dangerous environment variable {ev} via env_keep.",
                            f"Remove {ev} from env_keep to prevent shared-library or interpreter hijacking."
                        ))
            if re.search(r"!authenticate\b", s):
                findings.append(Finding(
                    "SUDO-003", "CRITICAL", ln,
                    "Defaults !authenticate disables password verification globally.",
                    "Remove !authenticate; require authentication for privilege escalation."
                ))
            continue

        # Parse User_Spec: user host = [(runas)] [tags:] cmd_list
        m = re.match(r"^([^=]+)=\s*(.+)$", s)
        if not m:
            continue
        rhs = m.group(2).strip()
        is_nopasswd = bool(re.search(r"\bNOPASSWD\s*:", rhs))
        is_all_cmd = bool(re.search(r"(:|,|\)|^|\s)ALL(\s*,|\s*$)", rhs))
        if is_nopasswd and is_all_cmd:
            findings.append(Finding(
                "SUDO-004", "CRITICAL", ln,
                f"Passwordless full root command execution (NOPASSWD: ALL): {s}",
                "Scope commands to minimal explicit absolute paths and require password authentication."
            ))
        if re.search(r"\*\s*(,|$|\s)", rhs) and not is_all_cmd:
            findings.append(Finding(
                "SUDO-005", "HIGH", ln,
                f"Wildcard glob in sudoers command arguments enables argument/path traversal: {s}",
                "Avoid shell globs (*) in sudoers; wrap allowed operations in a root-owned validation script."
            ))

        # Per-segment tag tracking (NOEXEC / EXEC persist across comma-separated commands until overridden)
        cmd_part = re.sub(r"^\([^)]*\)\s*", "", rhs)
        noexec_active = False
        for seg in cmd_part.split(","):
            seg_s = seg.strip()
            if not seg_s:
                continue
            # Extract leading tag prefixes (e.g. NOPASSWD:, NOEXEC:, EXEC:, SETENV:)
            while True:
                tm = re.match(r"^(NOPASSWD|PASSWD|NOEXEC|EXEC|SETENV|NOSETENV|LOG_INPUT|LOG_OUTPUT)\s*:\s*(.*)$", seg_s)
                if not tm:
                    break
                tag = tm.group(1)
                if tag == "NOEXEC":
                    noexec_active = True
                elif tag == "EXEC":
                    noexec_active = False
                seg_s = tm.group(2).strip()
            if not seg_s:
                continue
            # Expand Cmnd_Alias if declared
            expanded = cmnd_aliases.get(seg_s, [seg_s])
            for item in expanded:
                token = item.split()[0] if item.split() else ""
                if not token or token == "ALL":
                    continue
                if token.startswith("!"):
                    token = token[1:]
                base = token.rsplit("/", 1)[-1]
                if base in GTFOBINS and not noexec_active:
                    findings.append(Finding(
                        "SUDO-006", "HIGH", ln,
                        f"GTFOBins-capable binary ({base}) permitted without NOEXEC: {item}",
                        f"Remove {base} from sudoers or enforce NOEXEC: and strict argument restrictions."
                    ))
                if not token.startswith("/") and token not in cmnd_aliases:
                    findings.append(Finding(
                        "SUDO-008", "MEDIUM", ln,
                        f"Non-absolute command path ({token}) in sudoers rule.",
                        "Always specify canonical absolute paths (e.g., /usr/bin/...) in sudoers."
                    ))
    return findings


def run_self_test() -> int:
    bad = """
Defaults !env_reset
Defaults env_keep += "LD_PRELOAD"
%ops ALL=(ALL) \
    NOPASSWD: ALL
dev ALL=(root) /usr/bin/vim /var/log/*
#includedir /tmp/sudoers.d
"""
    good = """
Defaults env_reset
Defaults env_keep -= "LD_PRELOAD"
Defaults secure_path="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
Cmnd_Alias APP_RELOAD = /usr/bin/systemctl reload nginx
%web ALL=(root) NOEXEC: /usr/bin/less /var/log/nginx/error.log
%web ALL=(root) NOEXEC: APP_RELOAD
#includedir /etc/sudoers.d
"""
    f_bad = audit_sudoers(bad)
    f_good = audit_sudoers(good)
    ids = {f.rule_id for f in f_bad}
    assert {"SUDO-001", "SUDO-002", "SUDO-004", "SUDO-005", "SUDO-006", "SUDO-007"}.issubset(ids), f"Missing rules: {ids}"
    assert len(f_good) == 0, f"False positives on hardened sudoers: {f_good}"
    # Verify per-segment NOEXEC: placing NOEXEC after vim must still catch vim
    f_order = audit_sudoers("dev ALL=(root) /usr/bin/vim /etc/hosts, NOEXEC: /usr/bin/less /var/log/a\n")
    assert any(f.rule_id == "SUDO-006" and "vim" in f.message for f in f_order), f"Missed vim before NOEXEC: {f_order}"
    print(f"[PASS] sudoers_auditor self-test passed ({len(f_bad)} findings on bad, 0 on hardened, continuation & env_keep-= verified).")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Sudoers Security Policy Auditor")
    ap.add_argument("path", nargs="?", help="Path to sudoers file")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    ap.add_argument("--self-test", action="store_true", help="Run built-in tests")
    args = ap.parse_args()
    if args.self_test:
        return run_self_test()
    if not args.path:
        ap.error("Provide a sudoers file path or --self-test")
    with open(args.path, "r", encoding="utf-8") as fh:
        findings = audit_sudoers(fh.read())
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} (line {f.line}): {f.message}")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
