#!/usr/bin/env python3
"""Fail2ban jail.conf / jail.local Security Auditor (Batch 26 P10, V3 hardened)."""
import argparse, json, re, sys
from dataclasses import dataclass, asdict
from typing import Dict, List, Tuple


@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    section: str
    message: str
    remediation: str


def parse_ini(text: str) -> Dict[str, Dict[str, Tuple[int, str]]]:
    sections: Dict[str, Dict[str, Tuple[int, str]]] = {}
    cur = "DEFAULT"
    sections[cur] = {}
    for ln, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        if not s or s.startswith("#") or s.startswith(";"):
            continue
        m_sec = re.match(r"^\[([^\]]+)\]$", s)
        if m_sec:
            cur = m_sec.group(1).strip()
            sections.setdefault(cur, {})
            continue
        if "=" in s:
            k, v = s.split("=", 1)
            for c in ("#", ";"):
                if c in v:
                    v = v.split(c, 1)[0]
            sections[cur][k.strip().lower()] = (ln, v.strip())
    return sections


def parse_duration_sec(val: str) -> int:
    v = val.strip().lower()
    if re.fullmatch(r"-?\d+", v):
        return int(v)
    tokens = re.findall(r"(\d+)\s*([smhdw])", v)
    if not tokens:
        return -999
    # Verify no stray garbage characters outside duration tokens and spaces
    cleaned = re.sub(r"\d+\s*[smhdw]", "", v).strip()
    if cleaned:
        return -999
    mult = {"s": 1, "m": 60, "h": 3600, "d": 86400, "w": 604800}
    return sum(int(n) * mult[u] for n, u in tokens)


def audit_fail2ban(text: str) -> List[Finding]:
    secs = parse_ini(text)
    findings: List[Finding] = []
    default_enabled = secs.get("DEFAULT", {}).get("enabled", (1, "false"))[1].lower()

    for sec, kv in secs.items():
        if sec.lower() == "sshd":
            if "enabled" in kv:
                ln, val = kv["enabled"]
                if val.lower() in ("false", "0", "no"):
                    findings.append(Finding(
                        "F2B-001", "HIGH", ln, sec,
                        "SSH jail [sshd] is explicitly disabled (enabled = false).",
                        "Set enabled = true in [sshd] to protect SSH from brute-force attacks."
                    ))
            elif default_enabled in ("false", "0", "no"):
                ln = secs.get("DEFAULT", {}).get("enabled", (1, "false"))[0]
                findings.append(Finding(
                    "F2B-001", "HIGH", ln, sec,
                    "SSH jail [sshd] inherits enabled = false from [DEFAULT].",
                    "Set enabled = true explicitly under [sshd]."
                ))

        if "ignoreip" in kv:
            ln, val = kv["ignoreip"]
            for tok in re.split(r"[\s,]+", val):
                t = tok.strip()
                if not t:
                    continue
                m_cidr = re.search(r"/(\d+)$", t)
                is_wide = (t in ("0.0.0.0/0", "::/0", "0.0.0.0")) or (m_cidr and int(m_cidr.group(1)) <= 8 and not t.startswith("127."))
                if is_wide:
                    findings.append(Finding(
                        "F2B-002", "CRITICAL", ln, sec,
                        f"Overly broad ignoreip ({t}) whitelists large/all networks from banning.",
                        "Restrict ignoreip to 127.0.0.1/8 ::1 and explicit bastion IPs."
                    ))

        if "bantime" in kv:
            ln, val = kv["bantime"]
            bt = parse_duration_sec(val)
            if 0 <= bt < 300:
                findings.append(Finding(
                    "F2B-003", "MEDIUM", ln, sec,
                    f"Short bantime ({val} = {bt}s < 300s) offers weak brute-force deterrence.",
                    "Use bantime >= 10m (600s) and enable bantime.increment = true."
                ))

        if "maxretry" in kv:
            ln, val = kv["maxretry"]
            try:
                mr = int(val)
                if mr > 10:
                    findings.append(Finding(
                        "F2B-004", "HIGH", ln, sec,
                        f"Excessive maxretry ({mr} > 10) permits high-volume credential stuffing.",
                        "Set maxretry = 3 to 5 for SSH and authentication jails."
                    ))
            except ValueError:
                pass

        if "findtime" in kv:
            ln, val = kv["findtime"]
            ft = parse_duration_sec(val)
            if 0 <= ft < 120:
                findings.append(Finding(
                    "F2B-005", "MEDIUM", ln, sec,
                    f"Very short findtime ({val} = {ft}s < 120s) misses slow brute-force attacks.",
                    "Set findtime >= 10m (600s)."
                ))

        if "action" in kv:
            ln, val = kv["action"]
            if "dummy" in val.lower() or "mail-only" in val.lower():
                findings.append(Finding(
                    "F2B-006", "HIGH", ln, sec,
                    f"Non-blocking action ({val}) does not drop attacker traffic at firewall.",
                    "Use an active firewall action such as nftables or iptables-multiport."
                ))

    return findings


def run_self_test() -> int:
    bad = """
[DEFAULT]
enabled = false
ignoreip = 0.0.0.0/0 10.0.0.0/8
bantime = 1m30s
findtime = 0m30s
maxretry = 25
action = dummy

[sshd]
port = ssh
"""
    good = """
[DEFAULT]
ignoreip = 127.0.0.1/8 ::1
bantime = 1h
findtime = 10m
maxretry = 5
action = %(action_)s

[sshd]
enabled = true
"""
    f_bad = audit_fail2ban(bad)
    f_good = audit_fail2ban(good)
    ids = {f.rule_id for f in f_bad}
    assert {"F2B-001", "F2B-002", "F2B-003", "F2B-004", "F2B-005", "F2B-006"}.issubset(ids), f"Missing: {ids}"
    assert len(f_good) == 0, f"False positives on hardened jail: {f_good}"
    print(f"[PASS] fail2ban_auditor self-test passed ({len(f_bad)} findings on bad incl. compound durations & inherited enabled=false, 0 on hardened).")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Fail2ban jail.conf Security Auditor")
    ap.add_argument("path", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_test()
    if not args.path:
        ap.error("Provide a jail.conf path or --self-test")
    with open(args.path, "r", encoding="utf-8") as fh:
        findings = audit_fail2ban(fh.read())
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} [{f.section}] (line {f.line}): {f.message}")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
