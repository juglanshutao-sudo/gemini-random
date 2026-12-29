import argparse
import json
import shlex
import sys
from pathlib import Path

DANGEROUS_CMDS = {"flushall", "flushdb", "config", "debug", "eval", "evalsha", "shutdown", "module", "save", "bgsave"}

def audit_redis_conf(text):
    findings = []
    directives = {}
    renamed = set()
    users = []
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        try:
            tokens = shlex.split(line, comments=True)
        except ValueError:
            tokens = line.split()
        if not tokens:
            continue
        key = tokens[0].lower()
        args = tokens[1:]
        directives[key] = (args, lineno)
        if key == "rename-command" and len(args) >= 2:
            renamed.add(args[0].lower())
        if key == "user" and args:
            users.append((lineno, args))

    bind_vals, bind_ln = directives.get("bind", ([], 0))
    prot_vals, prot_ln = directives.get("protected-mode", (["yes"], 0))
    has_pass = "requirepass" in directives and bool(directives["requirepass"][0]) and directives["requirepass"][0][0] != ""

    if any(b in ("0.0.0.0", "::", "*") for b in bind_vals):
        findings.append({"id": "RED001", "severity": "HIGH", "line": bind_ln, "msg": f"Redis bound to all interfaces: {' '.join(bind_vals)}"})
    if prot_vals and prot_vals[0].lower() == "no":
        sev = "CRITICAL" if not has_pass else "HIGH"
        findings.append({"id": "RED002", "severity": sev, "line": prot_ln, "msg": "protected-mode is disabled"})
    if not has_pass and not any(u[1][0] == "default" and ("off" in u[1] or any(t.startswith(">") or t.startswith("#") for t in u[1])) for u in users):
        findings.append({"id": "RED003", "severity": "CRITICAL", "line": 0, "msg": "No requirepass or ACL password set for default user"})

    for ln, uargs in users:
        uname = uargs[0]
        if uname == "default" and "nopass" in uargs and "off" not in uargs:
            findings.append({"id": "RED004", "severity": "CRITICAL", "line": ln, "msg": "ACL default user has nopass enabled"})
        if "+@all" in uargs or "allcommands" in uargs:
            if uname == "default" or "nopass" in uargs:
                findings.append({"id": "RED005", "severity": "HIGH", "line": ln, "msg": f"ACL user '{uname}' grants +@all commands"})

    if "maxmemory" not in directives or (directives["maxmemory"][0] and directives["maxmemory"][0][0] == "0"):
        findings.append({"id": "RED006", "severity": "MEDIUM", "line": directives.get("maxmemory", ([], 0))[1], "msg": "maxmemory is unset or 0 (unbounded RAM / OOM killer risk)"})
    mm_pol, mm_ln = directives.get("maxmemory-policy", (["noeviction"], 0))
    if mm_pol and mm_pol[0].lower() == "noeviction" and "maxmemory" in directives:
        findings.append({"id": "RED007", "severity": "LOW", "line": mm_ln, "msg": "maxmemory-policy is noeviction (writes fail once maxmemory reached)"})
    if "tls-port" not in directives:
        findings.append({"id": "RED008", "severity": "MEDIUM", "line": 0, "msg": "TLS (tls-port) is not configured"})
    if "appendonly" in directives and directives["appendonly"][0] and directives["appendonly"][0][0].lower() == "yes":
        fsync = directives.get("appendfsync", (["everysec"], 0))[0]
        if fsync and fsync[0].lower() == "no":
            findings.append({"id": "RED009", "severity": "MEDIUM", "line": directives["appendfsync"][1], "msg": "appendfsync=no risks losing up to 30s of writes on crash"})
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
