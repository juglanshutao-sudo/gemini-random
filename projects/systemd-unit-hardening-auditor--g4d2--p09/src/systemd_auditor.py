#!/usr/bin/env python3
"""Linux systemd .service Unit Hardening & Sandboxing Auditor CLI (V2)."""
from __future__ import annotations
import argparse
import json
import pathlib
from typing import Any

ROOT_ONLY_DIRECTIVES = {"ProtectClock", "ProtectKernelModules", "ProtectKernelTunables", "ProtectKernelLogs"}


def parse_unit(text: str) -> dict[str, dict[str, str]]:
    sections: dict[str, dict[str, str]] = {}
    cur = ""
    # Join backslash line continuations (skipping comment lines inside continuations)
    logical_lines: list[str] = []
    buf = ""
    continuing = False
    for raw in text.splitlines():
        s = raw.strip()
        if not s or s.startswith("#") or s.startswith(";"):
            continue
        if continuing:
            if s.endswith("\\"):
                buf += " " + s[:-1].strip()
            else:
                buf += " " + s
                logical_lines.append(buf)
                buf = ""
                continuing = False
        else:
            if s.endswith("\\"):
                buf = s[:-1].strip()
                continuing = True
            else:
                logical_lines.append(s)
    if buf:
        logical_lines.append(buf)

    for line in logical_lines:
        if line.startswith("[") and line.endswith("]"):
            cur = line[1:-1].strip()
            sections.setdefault(cur, {})
        elif "=" in line and cur:
            k, v = line.split("=", 1)
            sections[cur][k.strip()] = v.strip()
    return sections


def audit_unit(text: str, unit_name: str = "service.service", dropins: list[str] | None = None) -> dict[str, Any]:
    parsed = parse_unit(text)
    for d in dropins or []:
        for sec, kv in parse_unit(d).items():
            parsed.setdefault(sec, {}).update(kv)

    svc = parsed.get("Service") or {}
    findings: dict[tuple[str, str, str], dict[str, Any]] = {}

    def add(rule: str, directive: str, severity: str, msg: str, tier: str, suggestion: str):
        key = (rule, unit_name, directive)
        if key not in findings:
            findings[key] = {"rule": rule, "unit": unit_name, "directive": directive,
                             "severity": severity, "tier": tier, "message": msg, "suggestion": suggestion}

    user = svc.get("User", "").strip().strip('"')
    dyn_user = svc.get("DynamicUser", "").lower() in {"yes", "true", "1"}
    is_non_root = (bool(user) and user.lower() not in {"root", "0"}) or dyn_user
    no_new_privs = svc.get("NoNewPrivileges", "").lower() in {"yes", "true", "1"}
    empty_caps = "CapabilityBoundingSet" in svc and svc["CapabilityBoundingSet"] == ""
    restrict_ns = svc.get("RestrictNamespaces", "").lower() in {"yes", "true", "1"}
    unpriv_locked = is_non_root and no_new_privs and empty_caps and restrict_ns

    if not is_non_root:
        add("SYS-ROOT-USER", "User", "high", "Service runs as root (User=root/0 or omitted)", "low-risk", "DynamicUser=yes")
    if not no_new_privs:
        add("SYS-NO-NEW-PRIVS", "NoNewPrivileges", "high", "Missing NoNewPrivileges=yes", "low-risk", "NoNewPrivileges=yes")
    ps = svc.get("ProtectSystem", "").lower()
    if ps not in {"strict", "full", "yes", "true", "1"}:
        add("SYS-PROTECT-SYSTEM", "ProtectSystem", "medium", "ProtectSystem not enabled (recommend strict or full)", "low-risk", "ProtectSystem=strict")
    if svc.get("PrivateTmp", "").lower() not in {"yes", "true", "1"}:
        add("SYS-PRIVATE-TMP", "PrivateTmp", "medium", "Missing PrivateTmp=yes", "low-risk", "PrivateTmp=yes")
    if not svc.get("MemoryMax"):
        add("SYS-MEMORY-MAX", "MemoryMax", "low", "Missing MemoryMax= resource ceiling", "strict", "MemoryMax=512M")

    if not unpriv_locked:
        for d in sorted(ROOT_ONLY_DIRECTIVES):
            if svc.get(d, "").lower() not in {"yes", "true", "1"}:
                add(f"SYS-{d.upper()}", d, "medium", f"Missing {d}=yes", "strict", f"{d}=yes")

    ordered = list(findings.values())
    return {
        "unit": unit_name,
        "unprivileged_privilege_locked": unpriv_locked,
        "findings": ordered,
        "suggested_dropin": "[Service]\n" + "\n".join(f["suggestion"] for f in ordered),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Linux systemd Unit Hardening Auditor")
    parser.add_argument("unit_file")
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)
    p = pathlib.Path(args.unit_file)
    res = audit_unit(p.read_text(encoding="utf-8"), p.name)
    if args.as_json: print(json.dumps(res, indent=2))
    else:
        for f in res["findings"]:
            print(f"[{f['severity'].upper()}|{f['tier']}] {f['rule']} {f['directive']}: {f['message']}")
    return 1 if any(f["severity"] == "high" for f in res["findings"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
