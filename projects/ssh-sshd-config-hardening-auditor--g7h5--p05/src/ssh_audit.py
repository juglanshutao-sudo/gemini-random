import argparse
import json
import re
import sys
from pathlib import Path

WEAK_KEX = {"diffie-hellman-group1-sha1", "diffie-hellman-group14-sha1", "diffie-hellman-group-exchange-sha1"}
WEAK_CIPHERS = {"3des-cbc", "aes128-cbc", "aes192-cbc", "aes256-cbc", "arcfour", "arcfour128", "arcfour256", "blowfish-cbc", "cast128-cbc"}
WEAK_MACS = {"hmac-md5", "hmac-md5-96", "hmac-sha1", "hmac-sha1-96", "umac-64@openssh.com"}
DEPRECATED_OPTS = {"protocol", "rhostsrsaauthentication", "rsaauthentication", "useprivilegeseparation", "challengeResponseAuthentication".lower()}

def parse_ssh_config(text):
    entries = []
    block = "global"
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        # strip inline comments outside quotes
        line = re.sub(r"\s+#.*$", "", line)
        parts = re.split(r"[\s=]+", line, maxsplit=1)
        if len(parts) < 2:
            continue
        key, val = parts[0].lower(), parts[1].strip()
        if key in ("match", "host"):
            block = f"{key} {val}"
        entries.append({"line": lineno, "block": block, "key": key, "val": val})
    return entries

def audit_sshd_config(text):
    findings = []
    entries = parse_ssh_config(text)
    seen_global = {}
    for e in entries:
        k, v, ln, blk = e["key"], e["val"], e["line"], e["block"]
        if blk == "global" and k not in seen_global:
            seen_global[k] = e  # OpenSSH first-match-wins
        if k in DEPRECATED_OPTS:
            findings.append({"id": "SSH006", "severity": "LOW", "line": ln, "block": blk, "msg": f"Deprecated OpenSSH directive '{k}'"})
        if k == "permitrootlogin" and v.lower() in ("yes", "without-password"):
            sev = "CRITICAL" if v.lower() == "yes" else "MEDIUM"
            findings.append({"id": "SSH001", "severity": sev, "line": ln, "block": blk, "msg": f"PermitRootLogin is '{v}' (prefer 'no' or 'prohibit-password')"})
        if k == "passwordauthentication" and v.lower() == "yes":
            findings.append({"id": "SSH002", "severity": "HIGH", "line": ln, "block": blk, "msg": "PasswordAuthentication enabled (prefer key-based auth)"})
        if k == "permitemptypasswords" and v.lower() == "yes":
            findings.append({"id": "SSH003", "severity": "CRITICAL", "line": ln, "block": blk, "msg": "PermitEmptyPasswords is enabled"})
        if k == "allowagentforwarding" and v.lower() == "yes":
            findings.append({"id": "SSH004", "severity": "MEDIUM", "line": ln, "block": blk, "msg": "AllowAgentForwarding enabled (risk of agent hijacking)"})
        if k == "x11forwarding" and v.lower() == "yes":
            findings.append({"id": "SSH005", "severity": "MEDIUM", "line": ln, "block": blk, "msg": "X11Forwarding enabled"})
        if k == "kexalgorithms":
            algs = {a.strip().lower().lstrip("+^-") for a in v.split(",")}
            bad = sorted(algs & WEAK_KEX)
            if bad:
                findings.append({"id": "SSH007", "severity": "HIGH", "line": ln, "block": blk, "msg": f"Weak KexAlgorithms: {', '.join(bad)}"})
        if k == "ciphers":
            algs = {a.strip().lower().lstrip("+^-") for a in v.split(",")}
            bad = sorted(algs & WEAK_CIPHERS)
            if bad:
                findings.append({"id": "SSH008", "severity": "HIGH", "line": ln, "block": blk, "msg": f"Weak Ciphers: {', '.join(bad)}"})
        if k == "macs":
            algs = {a.strip().lower().lstrip("+^-") for a in v.split(",")}
            bad = sorted(algs & WEAK_MACS)
            if bad:
                findings.append({"id": "SSH009", "severity": "MEDIUM", "line": ln, "block": blk, "msg": f"Weak MACs: {', '.join(bad)}"})
        if k == "maxauthtries":
            try:
                if int(v) > 4:
                    findings.append({"id": "SSH010", "severity": "MEDIUM", "line": ln, "block": blk, "msg": f"MaxAuthTries={v} (>4)"})
            except ValueError:
                findings.append({"id": "SSH010", "severity": "MEDIUM", "line": ln, "block": blk, "msg": f"Invalid MaxAuthTries='{v}'"})
    return findings

def main():
    ap = argparse.ArgumentParser(description="Offline sshd_config hardening auditor")
    ap.add_argument("file", help="Path to sshd_config")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    res = audit_sshd_config(Path(args.file).read_text())
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        for f in res:
            print(f"[{f['severity']}] {f['id']} L{f['line']} ({f['block']}): {f['msg']}")
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res) else 0)

if __name__ == "__main__":
    main()
