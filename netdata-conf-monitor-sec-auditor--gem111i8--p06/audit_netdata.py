#!/usr/bin/env python3
"""Netdata netdata.conf Monitoring Security Auditor (P06 / gem111i8).

Audits Netdata INI configuration files (`netdata.conf`) for exposure and hardening defects:
- Wildcard web listener (`bind to = *` / `0.0.0.0` / `::`)
- Unrestricted ACLs (`allow connections from = *`, `allow management from = *`, `allow netdata.conf from = *`)
- Missing TLS certificate/key when listening on non-loopback interfaces
- Disabled idle client disconnect timeout (`disconnect idle clients after seconds`)
- Running agent as `root` (`[global] run as user = root`)
- Disabled Do-Not-Track privacy policy (`respect do not track policy = no`)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple


LOOPBACK_TOKENS = {"localhost", "127.0.0.1", "::1", "unix:", "lo"}


@dataclass
class Finding:
    rule_id: str
    severity: str
    section: str
    key: str
    line: int
    message: str
    remediation: str


def parse_netdata_conf(text: str) -> Dict[str, Dict[str, Tuple[str, int]]]:
    """Parse Netdata INI config preserving sections, normalized keys, values, and line numbers."""
    sections: Dict[str, Dict[str, Tuple[str, int]]] = {}
    current = "global"
    sections[current] = {}
    for idx, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith(";"):
            continue
        sec_m = re.match(r"^\[([^\]]+)\]\s*(?:[#;].*)?$", line)
        if sec_m:
            current = sec_m.group(1).strip().lower()
            sections.setdefault(current, {})
            continue
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        key = re.sub(r"\s+", " ", k.strip().lower())
        # Strip trailing comment if preceded by whitespace
        cm = re.search(r"\s+[#;]", v)
        if cm:
            v = v[: cm.start()]
        sections[current][key] = (v.strip(), idx)
    return sections


def _has_wildcard_acl(val: str) -> bool:
    tokens = [t.strip() for t in re.split(r"[\s,]+", val) if t.strip()]
    return any(t == "*" or t == "0.0.0.0/0" or t == "::/0" for t in tokens)


def _bind_exposes_non_loopback(val: str) -> bool:
    tokens = [t.strip().lower() for t in re.split(r"[\s,]+", val) if t.strip()]
    for tok in tokens:
        if tok.startswith("unix:"):
            continue
        # Strip optional =dashboard|management|... suffix and ^SSL=... suffix
        base = tok.split("=", 1)[0].split("^", 1)[0]
        if base in {"*", "*:19999", "0.0.0.0", "::", "[::]"} or base.startswith("*:") or base.startswith("0.0.0.0:") or base.startswith("[::]:"):
            return True
        if base.startswith("["):
            host = base[1:].split("]", 1)[0]
        elif base.count(":") == 1:
            host = base.rsplit(":", 1)[0]
        else:
            host = base
        if host and host not in {"localhost", "127.0.0.1", "::1"}:
            return True
    return False


def audit_netdata_conf(text: str) -> Dict[str, object]:
    cfg = parse_netdata_conf(text)
    findings: List[Finding] = []
    web = cfg.get("web", {})
    glb = cfg.get("global", {})

    # NETDATA001: bind to wildcard / non-loopback
    exposed_network = False
    if "bind to" in web:
        val, ln = web["bind to"]
        if _bind_exposes_non_loopback(val):
            exposed_network = True
            is_wild = any(tok.split("=", 1)[0].split("^", 1)[0] in {"*", "*:19999", "0.0.0.0", "::", "[::]"} or tok.startswith(("*:", "0.0.0.0:", "[::]:")) for tok in re.split(r"[\s,]+", val.lower()) if tok)
            findings.append(
                Finding(
                    rule_id="NETDATA001",
                    severity="HIGH" if is_wild else "MEDIUM",
                    section="web",
                    key="bind to",
                    line=ln,
                    message=f"Netdata web server binds to non-loopback address '{val}'.",
                    remediation="Bind to 'localhost:19999' behind an authenticated reverse proxy, or enforce TLS + strict IP ACLs.",
                )
            )

    # NETDATA002: allow connections from wildcard
    if "allow connections from" in web:
        val, ln = web["allow connections from"]
        if _has_wildcard_acl(val):
            findings.append(
                Finding(
                    rule_id="NETDATA002",
                    severity="HIGH" if exposed_network else "MEDIUM",
                    section="web",
                    key="allow connections from",
                    line=ln,
                    message="Web connections are allowed from '*' (any client IP).",
                    remediation="Restrict 'allow connections from' to 'localhost' or trusted CIDR ranges.",
                )
            )

    # NETDATA003: allow management from wildcard / remote
    if "allow management from" in web:
        val, ln = web["allow management from"]
        if _has_wildcard_acl(val):
            findings.append(
                Finding(
                    rule_id="NETDATA003",
                    severity="CRITICAL",
                    section="web",
                    key="allow management from",
                    line=ln,
                    message="Management API (health silencers/reloads) allows '*' (any IP).",
                    remediation="Set 'allow management from = localhost' and protect management API key.",
                )
            )

    # NETDATA004: allow netdata.conf from wildcard
    if "allow netdata.conf from" in web:
        val, ln = web["allow netdata.conf from"]
        if _has_wildcard_acl(val):
            findings.append(
                Finding(
                    rule_id="NETDATA004",
                    severity="HIGH",
                    section="web",
                    key="allow netdata.conf from",
                    line=ln,
                    message="Full runtime netdata.conf disclosure allowed from '*' (any IP).",
                    remediation="Set 'allow netdata.conf from = localhost'.",
                )
            )

    # NETDATA005: Missing TLS cert/key when network-exposed
    if exposed_network:
        has_key = "ssl key" in web and bool(web["ssl key"][0])
        has_cert = "ssl certificate" in web and bool(web["ssl certificate"][0])
        if not (has_key and has_cert):
            findings.append(
                Finding(
                    rule_id="NETDATA005",
                    severity="HIGH",
                    section="web",
                    key="ssl certificate / ssl key",
                    line=web.get("bind to", ("", 0))[1],
                    message="Non-loopback web listener lacks both 'ssl certificate' and 'ssl key'.",
                    remediation="Configure 'ssl certificate' and 'ssl key' with valid PEM files or bind to localhost only.",
                )
            )

    # NETDATA006: Idle client disconnect timeout
    if "disconnect idle clients after seconds" in web:
        val, ln = web["disconnect idle clients after seconds"]
        try:
            secs = int(val)
        except ValueError:
            secs = -1
        if secs <= 0 or secs > 300:
            findings.append(
                Finding(
                    rule_id="NETDATA006",
                    severity="MEDIUM",
                    section="web",
                    key="disconnect idle clients after seconds",
                    line=ln,
                    message=f"Idle client timeout '{val}' is disabled or overly permissive (>300s).",
                    remediation="Set 'disconnect idle clients after seconds = 60'.",
                )
            )

    # NETDATA007: Running as root
    if "run as user" in glb:
        val, ln = glb["run as user"]
        if val.strip().lower() == "root":
            findings.append(
                Finding(
                    rule_id="NETDATA007",
                    severity="CRITICAL",
                    section="global",
                    key="run as user",
                    line=ln,
                    message="Netdata daemon is configured to run as 'root'.",
                    remediation="Set 'run as user = netdata' to enforce least privilege.",
                )
            )

    # NETDATA008: Do-Not-Track privacy
    if "respect do not track policy" in web:
        val, ln = web["respect do not track policy"]
        if val.strip().lower() in {"no", "false", "0"}:
            findings.append(
                Finding(
                    rule_id="NETDATA008",
                    severity="LOW",
                    section="web",
                    key="respect do not track policy",
                    line=ln,
                    message="Do-Not-Track browser privacy header is ignored.",
                    remediation="Set 'respect do not track policy = yes'.",
                )
            )

    sev_rank = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
    findings.sort(key=lambda f: (sev_rank.get(f.severity, 9), f.line, f.rule_id))
    counts = {s: sum(1 for f in findings if f.severity == s) for s in ("CRITICAL", "HIGH", "MEDIUM", "LOW")}
    score = max(0, 100 - counts["CRITICAL"] * 30 - counts["HIGH"] * 18 - counts["MEDIUM"] * 10 - counts["LOW"] * 4)
    return {
        "auditor": "netdata-conf-monitor-sec-auditor",
        "sections_parsed": len(cfg),
        "security_score": score,
        "severity_counts": counts,
        "passed": counts["CRITICAL"] == 0 and counts["HIGH"] == 0,
        "findings": [asdict(f) for f in findings],
    }


def run_self_test() -> None:
    hardened = """
[global]
    run as user = netdata

[web]
    bind to = localhost:19999
    allow connections from = localhost 127.0.0.1
    allow management from = localhost
    allow netdata.conf from = localhost
    disconnect idle clients after seconds = 60
    respect do not track policy = yes
"""
    r_ok = audit_netdata_conf(hardened)
    assert r_ok["passed"] is True and r_ok["security_score"] == 100 and not r_ok["findings"], r_ok

    exposed = """
[global]
    run as user = root

[web]
    bind to = *:19999 # public wildcard
    allow connections from = *
    allow management from = *
    allow netdata.conf from = *
    disconnect idle clients after seconds = 0
    respect do not track policy = no
"""
    r_bad = audit_netdata_conf(exposed)
    ids = {f["rule_id"] for f in r_bad["findings"]}
    for expected in ("NETDATA001", "NETDATA002", "NETDATA003", "NETDATA004", "NETDATA005", "NETDATA006", "NETDATA007", "NETDATA008"):
        assert expected in ids, f"Missing {expected} in {ids}"
    assert r_bad["passed"] is False

    # Network bind WITH TLS should not trigger NETDATA005
    tls_net = """
[web]
    bind to = 10.0.0.5:19999
    ssl certificate = /etc/netdata/ssl/cert.pem
    ssl key = /etc/netdata/ssl/key.pem
    allow connections from = 10.0.0.0/24
"""
    r_tls = audit_netdata_conf(tls_net)
    assert not any(f["rule_id"] == "NETDATA005" for f in r_tls["findings"])

    print(
        json.dumps(
            {
                "self_test": "PASS",
                "hardened_score": r_ok["security_score"],
                "exposed_findings": len(r_bad["findings"]),
                "tls_net_findings": len(r_tls["findings"]),
            },
            indent=2,
        )
    )


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Audit Netdata netdata.conf files for security issues.")
    parser.add_argument("conf_file", nargs="?", help="Path to netdata.conf")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on any finding")
    parser.add_argument("--self-test", action="store_true", help="Run built-in unit tests")
    args = parser.parse_args(argv)

    if args.self_test:
        run_self_test()
        return 0
    if not args.conf_file:
        parser.error("Provide a netdata.conf path or --self-test.")

    text = Path(args.conf_file).read_text(encoding="utf-8")
    report = audit_netdata_conf(text)
    if args.as_json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Netdata Security Score: {report['security_score']}/100 ({len(report['findings'])} findings)")
        for f in report["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} [{f['section']}] {f['key']} (line {f['line']}): {f['message']}")
    if args.strict and report["findings"]:
        return 2
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
