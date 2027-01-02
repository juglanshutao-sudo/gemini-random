import argparse
import json
import shlex
import sys
from pathlib import Path

WEAK_KEX = {"diffie-hellman-group1-sha1", "diffie-hellman-group14-sha1", "diffie-hellman-group-exchange-sha1"}
WEAK_CIPHERS = {"3des-cbc", "aes128-cbc", "aes192-cbc", "aes256-cbc", "arcfour", "arcfour128", "arcfour256", "blowfish-cbc", "cast128-cbc"}
WEAK_MACS = {"hmac-md5", "hmac-md5-96", "hmac-sha1", "hmac-sha1-96", "umac-64@openssh.com"}
DEPRECATED_OPTS = {"protocol", "rhostsrsaauthentication", "rsaauthentication", "useprivilegeseparation", "challengeresponseauthentication"}

def parse_ssh_config(text):
    entries = []
    block = "global"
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
        if "=" in tokens[0] and len(tokens) == 1:
            k, v = tokens[0].split("=", 1)
            key, val = k.strip().lower(), v.strip().strip('"').strip("'")
        else:
            key = tokens[0].rstrip("=").lower()
            val = " ".join(tokens[1:]).lstrip("=").strip()
        if key in ("match", "host"):
            block = f"{key} {val}"
        entries.append({"line": lineno, "block": block, "key": key, "val": val})
    return entries

def _enabled_algs(val):
    # OpenSSH algorithm list: '-alg' explicitly removes, '+'/'^' adds/prepends
    if val.startswith("-"):
        return set()  # pure removal directive
    enabled = set()
    for tok in val.split(","):
        t = tok.strip().lower()
        if not t or t.startswith("-"):
            continue
        enabled.add(t.lstrip("+^"))
    return enabled

def audit_sshd_config(text):
    findings = []
    entries = parse_ssh_config(text)
    seen_global = {}
    effective = []
    for e in entries:
        k, blk = e["key"], e["block"]
        if blk == "global" and k not in ("include", "match", "host"):
            if k in seen_global:
                findings.append({"id": "SSH011", "severity": "LOW", "line": e["line"], "block": blk, "msg": f"Duplicate global directive '{k}' shadowed by first occurrence on L{seen_global[k]['line']} (OpenSSH first-match-wins)"})
                continue
            seen_global[k] = e
        effective.append(e)

    for e in effective:
        k, v, ln, blk = e["key"], e["val"], e["line"], e["block"]
        vl = v.lower()
        if k in DEPRECATED_OPTS:
            findings.append({"id": "SSH006", "severity": "LOW", "line": ln, "block": blk, "msg": f"Deprecated OpenSSH directive '{k}'"})
        if k == "permitrootlogin" and vl in ("yes", "without-password"):
            sev = "CRITICAL" if vl == "yes" else "MEDIUM"
            findings.append({"id": "SSH001", "severity": sev, "line": ln, "block": blk, "msg": f"PermitRootLogin is '{v}' (prefer 'no' or 'prohibit-password')"})
        if k == "passwordauthentication" and vl == "yes":
            findings.append({"id": "SSH002", "severity": "HIGH", "line": ln, "block": blk, "msg": "PasswordAuthentication enabled (prefer key-based auth)"})
        if k == "permitemptypasswords" and vl == "yes":
            findings.append({"id": "SSH003", "severity": "CRITICAL", "line": ln, "block": blk, "msg": "PermitEmptyPasswords is enabled"})
        if k == "allowagentforwarding" and vl == "yes":
            findings.append({"id": "SSH004", "severity": "MEDIUM", "line": ln, "block": blk, "msg": "AllowAgentForwarding enabled"})
        if k == "x11forwarding" and vl == "yes":
            findings.append({"id": "SSH005", "severity": "MEDIUM", "line": ln, "block": blk, "msg": "X11Forwarding enabled"})
        if k == "kexalgorithms":
            bad = sorted(_enabled_algs(v) & WEAK_KEX)
            if bad:
                findings.append({"id": "SSH007", "severity": "HIGH", "line": ln, "block": blk, "msg": f"Weak KexAlgorithms: {', '.join(bad)}"})
        if k == "ciphers":
            bad = sorted(_enabled_algs(v) & WEAK_CIPHERS)
            if bad:
                findings.append({"id": "SSH008", "severity": "HIGH", "line": ln, "block": blk, "msg": f"Weak Ciphers: {', '.join(bad)}"})
        if k == "macs":
            bad = sorted(_enabled_algs(v) & WEAK_MACS)
            if bad:
                findings.append({"id": "SSH009", "severity": "MEDIUM", "line": ln, "block": blk, "msg": f"Weak MACs: {', '.join(bad)}"})
        if k == "maxauthtries":
            try:
                iv = int(v)
                if iv < 1 or iv > 4:
                    findings.append({"id": "SSH010", "severity": "MEDIUM", "line": ln, "block": blk, "msg": f"MaxAuthTries={iv} (expected 1..4)"})
            except ValueError:
                findings.append({"id": "SSH010", "severity": "MEDIUM", "line": ln, "block": blk, "msg": f"Invalid MaxAuthTries='{v}'"})
    return findings

def main():
    ap = argparse.ArgumentParser(description="Offline sshd_config hardening auditor")
    ap.add_argument("file")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    res = audit_sshd_config(Path(args.file).read_text())
    print(json.dumps(res, indent=2) if args.json else "\n".join(f"[{f['severity']}] {f['id']} L{f['line']}: {f['msg']}" for f in res))
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res) else 0)

if __name__ == "__main__":
    main()
