#!/usr/bin/env python3
"""Linux logrotate.conf Privilege Escalation (Logrotten) Security Auditor (Batch 27 P06, V3)."""
import argparse, json, re, sys
from dataclasses import dataclass, asdict
from typing import List, Optional


@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    message: str
    remediation: str


def audit_logrotate(text: str) -> List[Finding]:
    findings: List[Finding] = []
    global_su_user: Optional[str] = None
    in_block = False
    block_start = 0
    block_path = ""
    block_su_user: Optional[str] = None
    block_su_line = 0
    block_has_create_nonroot = False
    in_script = False

    for ln, raw in enumerate(text.splitlines(), 1):
        s_raw = raw.strip()
        if not s_raw or s_raw.startswith("#"):
            continue
        s = s_raw if in_script else s_raw.split("#", 1)[0].strip()
        if not s:
            continue

        if not in_block:
            m_gsu = re.match(r"^su\s+(\S+)\s+(\S+)", s)
            if m_gsu:
                global_su_user = m_gsu.group(1)
            if s.endswith("{"):
                in_block = True
                block_start = ln
                block_path = s[:-1].strip()
                block_su_user = None
                block_su_line = 0
                block_has_create_nonroot = False
                if "*" in block_path and ("/home/" in block_path or "/tmp/" in block_path or "/var/tmp/" in block_path):
                    findings.append(Finding(
                        "LOGROT-001", "CRITICAL", ln,
                        f"Logrotate block targets user-writable path with wildcard: {block_path}",
                        "Never rotate logs in /tmp or /home as root; enforce explicit su <user> <group>."
                    ))
            continue

        if not in_script and s == "}":
            if block_has_create_nonroot:
                eff_su = block_su_user if block_su_user is not None else global_su_user
                if eff_su is None:
                    findings.append(Finding(
                        "LOGROT-002", "CRITICAL", block_start,
                        f"Block '{block_path}' creates non-root owned logs without 'su <user> <group>' (Logrotten CVE-2019-3462 pattern).",
                        "Add 'su <owner> <group>' inside the logrotate block so rotation drops privileges."
                    ))
                elif eff_su == "root":
                    findings.append(Finding(
                        "LOGROT-002", "HIGH", block_su_line or block_start,
                        f"Block '{block_path}' runs as 'su root' while creating non-root files (still vulnerable to symlink race).",
                        "Set 'su' to the non-root service user owning the log directory."
                    ))
            in_block = False
            in_script = False
            continue

        if re.match(r"^(postrotate|prerotate|firstaction|lastaction)\b", s):
            in_script = True
            continue
        if s == "endscript":
            in_script = False
            continue

        if in_script:
            if re.search(r"(/tmp/|curl\s|wget\s|chmod\s+0?777|chmod\s+0?666|\|\s*sh\b)", s):
                findings.append(Finding(
                    "LOGROT-005", "HIGH", ln,
                    f"Unsafe shell command inside logrotate script hook: {s}",
                    "Use minimal absolute-path reload commands (e.g., /usr/bin/systemctl reload ...)."
                ))
            continue

        m_su = re.match(r"^su\s+(\S+)\s+(\S+)", s)
        if m_su:
            block_su_user = m_su.group(1)
            block_su_line = ln

        m_cr = re.match(r"^create\s+0?([0-7]{3,4})(?:\s+(\S+))?(?:\s+(\S+))?", s)
        if m_cr:
            mode = int(m_cr.group(1), 8)
            owner = m_cr.group(2) or "root"
            if (mode & 0o002) != 0:
                findings.append(Finding(
                    "LOGROT-003", "CRITICAL", ln,
                    f"World-writable log file mode in 'create {m_cr.group(1)}'.",
                    "Restrict create mode to 0640 or 0600."
                ))
            elif (mode & 0o007) != 0:
                findings.append(Finding(
                    "LOGROT-003", "MEDIUM", ln,
                    f"World-readable log file mode in 'create {m_cr.group(1)}'.",
                    "Use mode 0640 or 0600 to prevent local information disclosure."
                ))
            if owner != "root":
                block_has_create_nonroot = True

        if s == "copytruncate":
            findings.append(Finding(
                "LOGROT-004", "LOW", ln,
                f"Block '{block_path}' uses copytruncate, risking log loss/race during truncation.",
                "Prefer create + postrotate reload signal when the daemon supports SIGHUP/USR1."
            ))

    return findings


def run_self_test() -> int:
    bad = """
su root root
/var/log/webapp/*.log {
    daily
    create 0666 www-data www-data
    copytruncate
    postrotate
        chmod 0777 /var/log/webapp/app.log
    endscript
} # trailing comment
/var/log/api/*.log {
    su root root
    create 0640 api api
}
/tmp/app/*.log {
    daily
}
"""
    good = """
/var/log/webapp/*.log {
    daily
    su www-data www-data
    create 0640 www-data adm
    postrotate
        /usr/bin/systemctl reload nginx >/dev/null 2>&1 || true
    endscript
}
"""
    fb = audit_logrotate(bad)
    fg = audit_logrotate(good)
    ids = {f.rule_id for f in fb}
    assert {"LOGROT-001", "LOGROT-002", "LOGROT-003", "LOGROT-004", "LOGROT-005"}.issubset(ids), f"Missing: {ids}"
    assert sum(1 for f in fb if f.rule_id == "LOGROT-002") == 2, f"Expected 2 LOGROT-002 findings: {fb}"
    assert len(fg) == 0, f"False positives on hardened logrotate: {fg}"
    print(f"[PASS] logrotate_auditor self-test passed ({len(fb)} findings on bad, 0 on hardened + su-root order & global-su check).")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="logrotate.conf Security Auditor")
    ap.add_argument("path", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_test()
    if not args.path:
        ap.error("Provide a logrotate.conf path or --self-test")
    with open(args.path, "r", encoding="utf-8") as fh:
        findings = audit_logrotate(fh.read())
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} (line {f.line}): {f.message}")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
