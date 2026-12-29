#!/usr/bin/env python3
"""Offline Linux systemd .service Unit Security & Reliability Auditor CLI."""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List

CHMOD_777_RE = re.compile(r"\bchmod\s+(?:-[A-Za-z]+\s+)*0?777\b")


def _join_continuations(text: str) -> List[str]:
    """Join systemd backslash-continued lines (ignoring comment lines)."""
    joined: List[str] = []
    buf = ""
    for raw in text.splitlines():
        s = raw.strip()
        if not buf and (not s or s.startswith(("#", ";"))):
            continue
        if raw.rstrip().endswith("\\"):
            buf += raw.rstrip()[:-1].strip() + " "
        else:
            buf += s
            joined.append(buf.strip())
            buf = ""
    if buf.strip():
        joined.append(buf.strip())
    return joined


def parse_systemd_unit(text: str) -> Dict[str, Dict[str, List[str]]]:
    sections: Dict[str, Dict[str, List[str]]] = {}
    cur_sec = ""
    for line in _join_continuations(text):
        if line.startswith("[") and line.endswith("]"):
            cur_sec = line[1:-1].strip()
            sections.setdefault(cur_sec, {})
            continue
        if "=" in line and cur_sec:
            k, _, v = line.partition("=")
            k, v = k.strip(), v.strip()
            # systemd drop-in reset semantics: empty value clears previous list for that directive
            if v == "":
                sections[cur_sec][k] = []
            else:
                sections[cur_sec].setdefault(k, []).append(v)
    return sections


def _last(sec: Dict[str, List[str]], key: str, default: str = "") -> str:
    vals = sec.get(key)
    return vals[-1] if vals else default


def audit_systemd_unit(text: str) -> Dict:
    parsed = parse_systemd_unit(text)
    svc = parsed.get("Service", {})
    findings: List[Dict] = []
    exposure = 0.0

    user = _last(svc, "User")
    dyn_user = _last(svc, "DynamicUser").lower() in ("yes", "true", "1")
    if (not user or user == "root") and not dyn_user:
        exposure += 2.5
        findings.append({"rule": "SYS001", "severity": "HIGH", "message": "Service runs as root (set non-root User= or DynamicUser=yes)."})

    if _last(svc, "NoNewPrivileges").lower() not in ("yes", "true", "1"):
        exposure += 1.5
        findings.append({"rule": "SYS002", "severity": "MEDIUM", "message": "Missing NoNewPrivileges=yes (allows setuid privilege escalation)."})

    psys = _last(svc, "ProtectSystem").lower()
    if psys not in ("strict", "full"):
        exposure += 1.5
        findings.append({"rule": "SYS003", "severity": "MEDIUM", "message": "ProtectSystem should be set to 'strict' or 'full'."})

    if _last(svc, "ProtectHome").lower() not in ("yes", "true", "read-only", "tmpfs"):
        exposure += 1.0
        findings.append({"rule": "SYS004", "severity": "LOW", "message": "ProtectHome=yes is recommended to isolate /home and /root."})

    if _last(svc, "PrivateTmp").lower() not in ("yes", "true", "1"):
        exposure += 1.0
        findings.append({"rule": "SYS005", "severity": "LOW", "message": "PrivateTmp=yes is recommended to isolate /tmp."})

    svc_type = _last(svc, "Type", "simple").lower()
    if svc_type != "oneshot" and (not _last(svc, "Restart") or _last(svc, "Restart").lower() == "no"):
        findings.append({"rule": "SYS006", "severity": "LOW", "message": "Restart=on-failure is recommended for production daemons."})

    for directive in ("ExecStartPre", "ExecStart", "ExecStartPost"):
        for cmd in svc.get(directive, []):
            c = cmd.lstrip("-+@!:")
            if c and not c.startswith("/"):
                exposure += 0.5
                findings.append({"rule": "SYS007", "severity": "HIGH", "message": f"{directive} uses non-absolute path '{cmd}'."})
            if CHMOD_777_RE.search(c):
                exposure += 2.0
                findings.append({"rule": "SYS008", "severity": "CRITICAL", "message": f"Unsafe world-writable chmod 777 in {directive}: '{cmd}'."})

    return {"exposure_score": round(min(10.0, exposure), 1), "findings": findings}


def run_self_tests() -> int:
    bad = """
[Unit]
Description=Insecure API
[Service]
ExecStartPre=/bin/chmod -r 0777 /var/tmp/app
ExecStart=python3 app.py
"""
    r1 = audit_systemd_unit(bad)
    rules = {x["rule"] for x in r1["findings"]}
    assert {"SYS001", "SYS002", "SYS003", "SYS004", "SYS005", "SYS006", "SYS007", "SYS008"}.issubset(rules), f"Missing: {rules}"
    assert r1["exposure_score"] == 10.0, f"Expected 10.0, got {r1['exposure_score']}"

    good_dropin = """
[Unit]
Description=Hardened Oneshot with Drop-in Reset & Line Continuation
[Service]
Type=oneshot
DynamicUser=yes
ExecStart=relative_ignored
ExecStart=
ExecStart=/usr/bin/python3 \\
  /opt/api/migrate.py
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
"""
    r2 = audit_systemd_unit(good_dropin)
    assert r2["findings"] == [] and r2["exposure_score"] == 0.0, f"Unexpected: {r2}"
    print("systemd_audit self-test: 3/3 PASS (incl. V3 drop-in reset, continuation & oneshot regression)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline systemd .service security & reliability auditor.")
    ap.add_argument("files", nargs="*")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_tests()
    if not args.files:
        ap.print_usage(sys.stderr)
        return 2
    results = []
    for f in args.files:
        res = audit_systemd_unit(Path(f).read_text(encoding="utf-8"))
        res["file"] = f
        results.append(res)
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        for r in results:
            print(f"=== {r['file']} (Exposure: {r['exposure_score']}/10.0) ===")
            for item in r["findings"]:
                print(f"  [{item['severity']}] {item['rule']}: {item['message']}")
    return 1 if any(x["severity"] in {"CRITICAL", "HIGH"} for r in results for x in r["findings"]) else 0


if __name__ == "__main__":
    sys.exit(main())
