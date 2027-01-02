import argparse
import json
import re
import shlex
import sys
from pathlib import Path

def _parse_bytes(s):
    m = re.fullmatch(r"([0-9]+)(b|k|kb|m|mb|g|gb)?", s.strip().lower())
    if not m:
        return -1
    val = int(m.group(1))
    unit = m.group(2) or "b"
    mult = {"b": 1, "k": 1000, "kb": 1024, "m": 1000**2, "mb": 1024**2, "g": 1000**3, "gb": 1024**3}[unit]
    return val * mult

def audit_redis_conf(text):
    findings = []
    directives = {}
    all_binds = []
    users = []
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        try:
            tokens = shlex.split(line, comments=True)
        except ValueError:
            findings.append({"id": "RED000", "severity": "HIGH", "line": lineno, "msg": "Malformed/unclosed quotes in redis.conf line"})
            continue
        if not tokens:
            continue
        key, args = tokens[0].lower(), tokens[1:]
        directives[key] = (args, lineno)
        if key == "bind":
            all_binds.append((lineno, args))
        elif key == "user" and args:
            users.append((lineno, args))

    for ln, bargs in all_binds:
        for b in bargs:
            host = b.lstrip("-").split(":")[0]
            if host in ("0.0.0.0", "::", "*"):
                findings.append({"id": "RED001", "severity": "HIGH", "line": ln, "msg": f"Redis bound to wildcard interface: {b}"})

    prot_vals, prot_ln = directives.get("protected-mode", (["yes"], 0))
    has_pass = "requirepass" in directives and bool(directives["requirepass"][0]) and directives["requirepass"][0][0] != ""

    default_has_acl_auth = False
    for ln, uargs in users:
        uname = uargs[0]
        lower_toks = [t.lower() for t in uargs[1:]]
        enabled = "off" not in lower_toks
        is_nopass = "nopass" in lower_toks
        has_acl_pw = any(t.startswith((">", "#")) for t in uargs[1:])
        if uname == "default" and (not enabled or (has_acl_pw and not is_nopass)):
            default_has_acl_auth = True
        if enabled and is_nopass:
            findings.append({"id": "RED004", "severity": "CRITICAL", "line": ln, "msg": f"ACL user '{uname}' has nopass enabled"})
        if enabled and ("+@all" in lower_toks or "allcommands" in lower_toks) and (uname == "default" or is_nopass):
            findings.append({"id": "RED005", "severity": "HIGH", "line": ln, "msg": f"ACL user '{uname}' grants +@all commands"})

    if prot_vals and prot_vals[0].lower() == "no":
        sev = "CRITICAL" if not (has_pass or default_has_acl_auth) else "HIGH"
        findings.append({"id": "RED002", "severity": sev, "line": prot_ln, "msg": "protected-mode is disabled"})
    if not has_pass and not default_has_acl_auth:
        findings.append({"id": "RED003", "severity": "CRITICAL", "line": 0, "msg": "No requirepass or ACL password set for default user"})

    if "maxmemory" not in directives or not directives["maxmemory"][0] or _parse_bytes(directives["maxmemory"][0][0]) <= 0:
        findings.append({"id": "RED006", "severity": "MEDIUM", "line": directives.get("maxmemory", ([], 0))[1], "msg": "maxmemory is unset, <=0, or invalid"})
    else:
        mm_pol, mm_ln = directives.get("maxmemory-policy", (["noeviction"], 0))
        if mm_pol and mm_pol[0].lower() == "noeviction":
            findings.append({"id": "RED007", "severity": "LOW", "line": mm_ln, "msg": "maxmemory-policy is noeviction"})

    tls_ok = False
    if "tls-port" in directives and directives["tls-port"][0]:
        try:
            tls_ok = int(directives["tls-port"][0][0]) > 0
        except ValueError:
            tls_ok = False
    if not tls_ok:
        findings.append({"id": "RED008", "severity": "MEDIUM", "line": directives.get("tls-port", ([], 0))[1], "msg": "TLS (tls-port > 0) is not enabled"})
    if "appendonly" in directives and directives["appendonly"][0] and directives["appendonly"][0][0].lower() == "yes":
        fsync = directives.get("appendfsync", (["everysec"], 0))[0]
        if fsync and fsync[0].lower() == "no":
            findings.append({"id": "RED009", "severity": "MEDIUM", "line": directives["appendfsync"][1], "msg": "appendfsync=no risks losing writes on crash"})
    return findings

def main():
    ap = argparse.ArgumentParser(description="Offline redis.conf & ACL security/memory auditor")
    ap.add_argument("file")
    args = ap.parse_args()
    res = audit_redis_conf(Path(args.file).read_text())
    print(json.dumps(res, indent=2))
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res) else 0)

if __name__ == "__main__":
    main()
