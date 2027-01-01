"""Offline FRRouting frr.conf / bgpd Hardening Auditor V2 (CVE-2026-37459 / CVE-2026-129456)."""

import argparse
import json
import re
import sys
from pathlib import Path

import ipaddress
import urllib.parse


def parse_version(v: str) -> tuple[int, int, int, int] | None:
    m = re.match(r"^\s*v?(\d+)\.(\d+)(?:\.(\d+))?(?:[-_~.]?(?:(rc|alpha|beta|m|pre)\.?(\d+)?))?", v.strip(), re.I)
    if not m:
        return None
    maj, mn = int(m.group(1)), int(m.group(2))
    pat = int(m.group(3)) if m.group(3) is not None else 0
    is_pre = 0 if m.group(4) else 1
    return (maj, mn, pat, is_pre)


def ver_lt(v: tuple[int, int, int, int], target: tuple[int, int, int]) -> bool:
    return (v[0], v[1], v[2], v[3]) < (target[0], target[1], target[2], 1)


def is_wildcard_bind(addr: str) -> bool:
    s = addr.strip().strip("\"'[]").split("%")[0].strip()
    s = s.replace("[", "").replace("]", "")
    if s in ("*", "0.0.0.0", "::", "0.0.0.0/0", "::/0"):
        return True
    try:
        if "/" in s:
            net = ipaddress.ip_network(s, strict=False)
            return net.prefixlen == 0
        ip = ipaddress.ip_address(s)
        return ip.is_unspecified
    except ValueError:
        return False


def strip_comment(line: str, marker: str = "#") -> str:
    in_q = None
    out = []
    esc = False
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


def to_sarif(tool_name: str, target_path: str, findings: list[dict]) -> dict:
    seen_rules: dict[str, dict] = {}
    results = []
    uri = urllib.parse.quote(target_path, safe="/:.")
    for f in findings:
        rid = f["rule_id"]
        if rid not in seen_rules:
            seen_rules[rid] = {"id": rid, "name": rid, "shortDescription": {"text": f["title"]}}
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
            "tool": {"driver": {"name": tool_name, "version": "2.0.0", "rules": list(seen_rules.values())}},
            "results": results,
        }],
    }



def audit_frr(text: str, version_override: str | None = None) -> list[dict]:
    findings: list[dict] = []
    ver_str = version_override
    in_bgp = False
    local_as: str | None = None
    has_ebgp_policy = False
    has_pw_enc = False
    neighbors: dict[str, tuple[int, str]] = {}  # peer -> (lineno, remote_as)
    peer_group_of: dict[str, str] = {}
    auth_set: set[str] = set()
    maxpref_set: set[str] = set()

    for lineno, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        if not s:
            continue
        if not version_override:
            m_v = re.match(r"^(?:!\s*)?frr\s+version\s+([0-9]+\.[0-9]+(?:\.[0-9]+)?(?:[-_~]?[A-Za-z0-9.]+)?)", s, re.I)
            if m_v:
                ver_str = m_v.group(1)
        if s.startswith("!") or s.startswith("#"):
            continue
        if re.match(r"^service\s+password-encryption\b", s, re.I):
            has_pw_enc = True
        if re.match(r"^no\s+service\s+password-encryption\b", s, re.I):
            has_pw_enc = False
        m_bgp = re.match(r"^router\s+bgp\s+(\d+)", s, re.I)
        if m_bgp:
            in_bgp = True
            local_as = m_bgp.group(1)
            continue
        if not raw.startswith(" ") and not raw.startswith("\t") and in_bgp and not s.startswith("address-family") and s != "exit-address-family":
            in_bgp = False
        if in_bgp:
            if re.match(r"^bgp\s+ebgp-requires-policy\b", s, re.I):
                has_ebgp_policy = True
            if re.match(r"^no\s+bgp\s+ebgp-requires-policy\b", s, re.I):
                has_ebgp_policy = False
            m_pg = re.match(r"^neighbor\s+(\S+)\s+peer-group\s+(\S+)", s, re.I)
            if m_pg:
                peer_group_of[m_pg.group(1)] = m_pg.group(2)
            m_n = re.match(r"^neighbor\s+(\S+)\s+remote-as\s+(\S+)", s, re.I)
            if m_n:
                neighbors[m_n.group(1)] = (lineno, m_n.group(2))
            m_pw = re.match(r"^neighbor\s+(\S+)\s+(?:password|tcp-ao)\b", s, re.I)
            if m_pw:
                auth_set.add(m_pw.group(1))
            m_nopw = re.match(r"^no\s+neighbor\s+(\S+)\s+(?:password|tcp-ao)\b", s, re.I)
            if m_nopw:
                auth_set.discard(m_nopw.group(1))
            m_mp = re.match(r"^neighbor\s+(\S+)\s+maximum-prefix\b", s, re.I)
            if m_mp:
                maxpref_set.add(m_mp.group(1))
            m_nomp = re.match(r"^no\s+neighbor\s+(\S+)\s+maximum-prefix\b", s, re.I)
            if m_nomp:
                maxpref_set.discard(m_nomp.group(1))

    if ver_str:
        v = parse_version(ver_str)
        if v and (v[0] < 10 or (v[0] == 10 and ver_lt(v, (10, 7, 0)))):
            findings.append({
                "rule_id": "FRR-CVE-2026-37459-BGP-NHC-DOS",
                "severity": "CRITICAL",
                "line": 1,
                "title": "Unpatched FRRouting bgpd (CVE-2026-37459 NHC TLV underflow / CVE-2026-129456)",
                "detail": f"Detected FRR {ver_str}; upgrade to patched FRRouting >= 10.7.0.",
            })
    has_ebgp_peer = any(ras != local_as and ras.lower() != "internal" for _, ras in neighbors.values())
    if has_ebgp_peer and not has_ebgp_policy:
        findings.append({
            "rule_id": "FRR-BGP-NO-EBGP-POLICY",
            "severity": "HIGH",
            "line": 1,
            "title": "RFC 8212 bgp ebgp-requires-policy not enforced",
            "detail": "Enable 'bgp ebgp-requires-policy' to prevent accidental route leaks.",
        })
    if not has_pw_enc:
        findings.append({
            "rule_id": "FRR-NO-PASSWORD-ENCRYPTION",
            "severity": "MEDIUM",
            "line": 1,
            "title": "service password-encryption not enabled",
            "detail": "Add 'service password-encryption' so VTY/BGP secrets are not stored in cleartext.",
        })
    for peer, (ln, _) in neighbors.items():
        pg = peer_group_of.get(peer)
        has_auth = (peer in auth_set) or (pg is not None and pg in auth_set)
        has_mp = (peer in maxpref_set) or (pg is not None and pg in maxpref_set)
        if not has_auth:
            findings.append({
                "rule_id": "FRR-BGP-UNAUTH-PEER",
                "severity": "HIGH",
                "line": ln,
                "title": f"BGP neighbor {peer} lacks MD5 password or TCP-AO authentication",
                "detail": "Authenticate BGP sessions to reduce CVE-2026-37459 spoofed UPDATE risk.",
            })
        if not has_mp:
            findings.append({
                "rule_id": "FRR-BGP-NO-MAX-PREFIX",
                "severity": "MEDIUM",
                "line": ln,
                "title": f"BGP neighbor {peer} lacks maximum-prefix limit",
                "detail": "Configure 'neighbor <peer> maximum-prefix <N>' under address-family.",
            })
    return findings


def main() -> int:
    ap = argparse.ArgumentParser(description="FRRouting frr.conf BGP Hardening Auditor")
    ap.add_argument("config")
    ap.add_argument("--version", default=None)
    ap.add_argument("--format", choices=["json", "sarif"], default="json")
    args = ap.parse_args()
    findings = audit_frr(Path(args.config).read_text(encoding="utf-8"), args.version)
    out = to_sarif("frrouting-bgp-hardening-auditor", args.config, findings) if args.format == "sarif" else {"findings": findings, "count": len(findings)}
    print(json.dumps(out, indent=2))
    return 2 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
