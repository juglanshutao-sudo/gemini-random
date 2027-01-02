import argparse
import json
import re
import sys
import urllib.parse


def strip_inline_comment(line: str, marker: str = "#") -> str:
    out, in_q, esc = [], None, False
    for ch in line:
        if esc:
            out.append(ch)
            esc = False
            continue
        if ch == "\\":
            out.append(ch)
            esc = True
            continue
        if ch in ("\"", "'") and in_q is None:
            in_q = ch
        elif ch == in_q:
            in_q = None
        elif ch == marker and in_q is None:
            break
        out.append(ch)
    return "".join(out).strip()


def unquote(val: str) -> str:
    s = val.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ("\"", "'"):
        return s[1:-1].strip()
    return s


def parse_version(s: str) -> tuple[int, int, int, int] | None:
    m = re.match(r"\s*v?(\d+)\.(\d+)(?:\.(\d+))?(?:[-_~]?(rc|alpha|beta|pre|dev)(\d*))?", s.strip(), re.I)
    if not m:
        return None
    maj, mn, pat = int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)
    tag = (m.group(4) or "").lower()
    is_rel = 0 if tag in ("rc", "alpha", "beta", "pre", "dev") else 1
    return (maj, mn, pat, is_rel)


def ver_lt(v: tuple[int, int, int, int], target: tuple[int, int, int]) -> bool:
    return v < (target[0], target[1], target[2], 1)


def is_wildcard_bind(val: str) -> bool:
    s = unquote(val).replace("[", "").replace("]", "").lower()
    return s in ("*", "0.0.0.0", "0.0.0.0/0", "::", "::/0", "all", "any")


def to_sarif(tool_name: str, target_path: str, findings: list[dict]) -> dict:
    seen: dict[str, dict] = {}
    results = []
    uri = urllib.parse.quote(target_path, safe="/:.")
    for f in findings:
        rid = f["rule_id"]
        if rid not in seen:
            seen[rid] = {"id": rid, "name": rid, "shortDescription": {"text": f["title"]}}
        lvl = "error" if f["severity"] in ("CRITICAL", "HIGH") else "warning"
        results.append({
            "ruleId": rid,
            "level": lvl,
            "message": {"text": f"{f['title']}: {f['detail']}"},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": uri},
                    "region": {"startLine": max(1, int(f.get("line", 1)))},
                }
            }],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "2.0.0", "rules": list(seen.values())}},
            "results": results,
        }],
    }

import shlex


def audit_dropbear(text: str, version_override: str | None = None) -> list[dict]:
    findings: list[dict] = []
    ver_str = version_override
    for ln, raw in enumerate(text.splitlines(), 1):
        s_raw = raw.strip()
        if not s_raw:
            continue
        if s_raw.startswith("#"):
            m = re.match(r"^#\s*dropbear[_-]?version\s*[:=]\s*(\S+)", s_raw, re.I)
            if m and not version_override:
                ver_str = m.group(1)
            continue
        s = strip_inline_comment(s_raw, "#")
        if not s:
            continue
        low = s.lower()
        # Parse KEY=VALUE style configs
        m_kv = re.match(r"^([a-z0-9_]+)\s*[:=]\s*(.+)$", s, re.I)
        if m_kv:
            k = m_kv.group(1).lower()
            v = unquote(m_kv.group(2))
            vl = v.lower()
            if k in ("passwordauth", "allow_password_auth") and vl in ("1", "yes", "true"):
                findings.append({"rule_id": "DROPBEAR-PASSWORD-AUTH", "severity": "MEDIUM", "line": ln,
                                 "title": "Password authentication enabled (missing -s)", "detail": "Pass -s to enforce public-key auth only."})
            elif k in ("rootpasswordauth", "permitrootlogin") and vl in ("1", "yes", "true"):
                findings.append({"rule_id": "DROPBEAR-ROOT-PASSWORD", "severity": "CRITICAL", "line": ln,
                                 "title": "Root password login enabled (missing -g/-w)", "detail": "Pass -w or -g to block root password logins."})
            elif k == "gatewayports" and vl in ("1", "yes", "true"):
                findings.append({"rule_id": "DROPBEAR-REMOTE-PORT-FWD", "severity": "HIGH", "line": ln,
                                 "title": "Remote port forwarding bound to wildcard", "detail": "Disable GatewayPorts."})
            elif k == "dropbear_extra_args":
                try:
                    toks = shlex.split(v)
                except ValueError:
                    toks = v.split()
                i = 0
                while i < len(toks):
                    tok = toks[i]
                    if tok in ("-r", "-b", "-P", "-I", "-K", "-W") and i + 1 < len(toks):
                        arg = toks[i + 1].lower()
                        if tok == "-r" and "ecdsa" in arg:
                            findings.append({"rule_id": "DROPBEAR-ECDSA-TIMING-RISK", "severity": "HIGH", "line": ln,
                                             "title": "ECDSA host key exposed to libtomcrypt timing side-channel (CVE-2026-146431)",
                                             "detail": "Prefer Ed25519 host keys and upgrade Dropbear + libtomcrypt >= 2026.95."})
                        i += 2
                        continue
                    if tok == "-p" and i + 1 < len(toks):
                        bind = toks[i + 1].lower()
                        if bind.isdigit() or bind.startswith(("0.0.0.0:", "*:", ":::", "[::]:")):
                            findings.append({"rule_id": "DROPBEAR-WILDCARD-LISTEN", "severity": "MEDIUM", "line": ln,
                                             "title": "Dropbear listening on wildcard interface", "detail": f"-p {toks[i+1]} binds all interfaces."})
                        i += 2
                        continue
                    if tok.startswith("-p") and len(tok) > 2:
                        bind = tok[2:].lstrip("=").lower()
                        if bind.isdigit() or bind.startswith(("0.0.0.0:", "*:", ":::", "[::]:")):
                            findings.append({"rule_id": "DROPBEAR-WILDCARD-LISTEN", "severity": "MEDIUM", "line": ln,
                                             "title": "Dropbear listening on wildcard interface", "detail": f"{tok} binds all interfaces."})
                        i += 1
                        continue
                    if tok.startswith("-") and not tok.startswith("--") and "a" in tok[1:]:
                        findings.append({"rule_id": "DROPBEAR-REMOTE-PORT-FWD", "severity": "HIGH", "line": ln,
                                         "title": "Remote port forwarding bound to wildcard (-a)", "detail": "Remove -a flag."})
                    i += 1

    if ver_str:
        v = parse_version(ver_str)
        if v and ver_lt(v, (2026, 95, 0)):
            findings.append({"rule_id": "DROPBEAR-CVE-2026-146431-159628", "severity": "CRITICAL", "line": 1,
                             "title": "Unpatched Dropbear < 2026.95 (CVE-2026-146431 ECDSA timing & CVE-2026-159628 auth)",
                             "detail": f"Detected Dropbear {ver_str}; upgrade to >= 2026.95 with patched libtomcrypt."})
    return findings


def main():
    ap = argparse.ArgumentParser(description="Dropbear SSH Configuration Hardening Auditor")
    ap.add_argument("config")
    ap.add_argument("--version", dest="ver")
    ap.add_argument("--format", choices=("json", "sarif"), default="json")
    args = ap.parse_args()
    with open(args.config, encoding="utf-8") as fh:
        text = fh.read()
    findings = audit_dropbear(text, args.ver)
    out = to_sarif("dropbear-ssh-hardening-auditor", args.config, findings) if args.format == "sarif" else {"findings": findings}
    print(json.dumps(out, indent=2))
    sys.exit(2 if findings else 0)


if __name__ == "__main__":
    main()
