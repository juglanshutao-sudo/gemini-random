"""Offline strongSwan swanctl.conf Hardening Auditor V2 (CVE-2026-132819 / CVE-2026-35330 / CVE-2026-35334)."""

import argparse
import base64
import json
import re
import sys
from pathlib import Path


import ipaddress
import urllib.parse


def parse_version(raw: str):
    """Parse semver distinguishing true prereleases (rc/alpha/beta/pre/dev/M1) from distro patch suffixes (-1, -1ubuntu1)."""
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?(?:([-_~]?)([A-Za-z0-9.]+))?", raw.strip())
    if not m:
        return None
    maj, mn = int(m.group(1)), int(m.group(2))
    pat = int(m.group(3)) if m.group(3) is not None else 0
    sep, suffix = m.group(4) or "", (m.group(5) or "").lower()
    is_pre = False
    if suffix:
        if sep == "~" or re.match(r"^(rc|alpha|beta|pre|dev|m\d+|snapshot)", suffix):
            is_pre = True
    return (maj, mn, pat, is_pre)


def ver_lt(v, target: tuple[int, int, int]) -> bool:
    maj, mn, pat, is_pre = v
    core = (maj, mn, pat)
    return core < target or (core == target and is_pre)


def strip_inline_comment(line: str, markers: str = "#;") -> str:
    in_sq = False
    in_dq = False
    esc = False
    out = []
    for ch in line:
        if esc:
            out.append(ch)
            esc = False
            continue
        if ch == "\\" and (in_sq or in_dq):
            out.append(ch)
            esc = True
            continue
        if ch == "'" and not in_dq:
            in_sq = not in_sq
        elif ch == '"' and not in_sq:
            in_dq = not in_dq
        elif ch in markers and not in_sq and not in_dq:
            break
        out.append(ch)
    return "".join(out).strip()


def unquote(val: str) -> str:
    s = val.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ("'", '"'):
        return s[1:-1].strip()
    return s


def is_wildcard_bind(val: str) -> bool:
    s = unquote(val).strip().lower()
    if not s:
        return False
    for tok in re.split(r"[\s,]+", s):
        if tok in ("*", "0.0.0.0", "::", "[::]", ":::"):
            return True
        host = tok
        if host.startswith("[") and "]" in host:
            host = host[1:host.index("]")]
        elif host.count(":") == 1 and not host.startswith(":"):
            host = host.split(":", 1)[0]
        if "/" in host:
            try:
                net = ipaddress.ip_network(host, strict=False)
                if net.prefixlen == 0:
                    return True
            except ValueError:
                pass
            continue
        try:
            if ipaddress.ip_address(host).is_unspecified:
                return True
        except ValueError:
            pass
    return False


def to_sarif(tool_name: str, filepath: str, findings: list[dict]) -> dict:
    lvl_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    sev_score = {"CRITICAL": "9.5", "HIGH": "8.0", "MEDIUM": "5.5", "LOW": "3.0"}
    rules_seen = {}
    for f in findings:
        rid = f["rule_id"]
        if rid not in rules_seen:
            rules_seen[rid] = {
                "id": rid,
                "shortDescription": {"text": f["title"]},
                "properties": {"security-severity": sev_score.get(f["severity"], "5.0")},
            }
    uri = urllib.parse.quote(filepath.replace("\\", "/"), safe="/:")
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "2.0.0", "rules": list(rules_seen.values())}},
            "results": [
                {
                    "ruleId": f["rule_id"],
                    "level": lvl_map.get(f["severity"], "warning"),
                    "message": {"text": f"{f['title']}: {f['detail']}"},
                    "locations": [{
                        "physicalLocation": {
                            "artifactLocation": {"uri": uri},
                            "region": {"startLine": max(1, int(f.get("line", 1)))}
                        }
                    }],
                }
                for f in findings
            ],
        }],
    }



def _effective_psk_bytes(raw_secret: str) -> int:
    s = unquote(raw_secret).strip()
    if s.startswith("0s"):
        try:
            return len(base64.b64decode(s[2:], validate=False))
        except Exception:
            return 0
    if s.startswith("0x"):
        return max(0, len(s[2:]) // 2)
    return len(s.encode("utf-8"))


def audit_strongswan(text: str, version_override: str | None = None) -> list[dict]:
    findings: list[dict] = []
    ver_str = version_override
    active_lines: list[tuple[int, str]] = []

    for lineno, raw in enumerate(text.splitlines(), 1):
        if not version_override:
            m = re.match(r"^\s*#\s*strongswan[_-]?version\s*[:=]\s*([0-9]+\.[0-9]+(?:\.[0-9]+)?(?:[-_~]?[A-Za-z0-9.]+)?)", raw, re.I)
            if m:
                ver_str = m.group(1)
        cleaned = strip_inline_comment(raw, "#")
        if cleaned:
            active_lines.append((lineno, cleaned))

    v = parse_version(ver_str) if ver_str else None
    if v and not ver_lt(v, (4, 4, 0)) and ver_lt(v, (6, 2, 0)):
        findings.append({
            "rule_id": "STRONGSWAN-CVE-2026-132819",
            "severity": "HIGH",
            "line": 1,
            "title": "Vulnerable strongSwan release for HA plugin deadlock (CVE-2026-132819)",
            "detail": f"Detected strongSwan {ver_str} (< 6.2.0); upgrade to >= 6.2.0.",
        })
    if v and ver_lt(v, (6, 0, 6)):
        findings.append({
            "rule_id": "STRONGSWAN-CVE-2026-35330-35334",
            "severity": "CRITICAL",
            "line": 1,
            "title": "Vulnerable strongSwan release (CVE-2026-35330 libsimaka RCE & CVE-2026-35334 gmp DoS)",
            "detail": f"Detected strongSwan {ver_str} (< 6.0.6); upgrade immediately.",
        })

    for lineno, line in active_lines:
        low = line.lower()
        if re.search(r"\bauth\s*=\s*[\"']?eap[-_](sim|aka)\b", low):
            findings.append({
                "rule_id": "STRONGSWAN-EAP-SIM-AKA",
                "severity": "HIGH",
                "line": lineno,
                "title": "EAP-SIM/AKA authentication enabled (CVE-2026-35330 attack surface)",
                "detail": f"Line {lineno} enables EAP-SIM/AKA; verify strongSwan >= 6.0.6 or disable libsimaka.",
            })
        if re.search(r"\bversion\s*=\s*[01]\b", low):
            findings.append({
                "rule_id": "STRONGSWAN-IKEV1-LEGACY",
                "severity": "HIGH",
                "line": lineno,
                "title": "Legacy IKEv1 enabled (version = 0 or 1)",
                "detail": "Set version = 2 to disable IKEv1 fallback.",
            })
        if re.search(r"\b(?:esp_)?proposals\s*=", low):
            if re.search(r"(^|[-,\s=])(des|3des|md5|sha1|hmac_md5|sha1_96|des_cbc|3des_cbc|modp768|modp1024)([-,\s_]|$)", low):
                findings.append({
                    "rule_id": "STRONGSWAN-WEAK-PROPOSAL",
                    "severity": "HIGH",
                    "line": lineno,
                    "title": "Weak cryptographic proposal detected",
                    "detail": f"Weak cipher/DH/hash in '{line}'; use AES-GCM / ChaCha20-Poly1305 and ECP/Curve25519.",
                })
        for m_sec in re.finditer(r"\bsecret\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s}]+)", line, re.I):
            nbytes = _effective_psk_bytes(m_sec.group(1))
            if nbytes < 16:
                findings.append({
                    "rule_id": "STRONGSWAN-WEAK-PSK",
                    "severity": "HIGH",
                    "line": lineno,
                    "title": "Weak pre-shared key (PSK)",
                    "detail": f"Decoded PSK length {nbytes} bytes (<16 bytes).",
                })
    return findings


def main() -> int:
    ap = argparse.ArgumentParser(description="strongSwan IPsec Hardening Auditor")
    ap.add_argument("config", help="Path to swanctl.conf")
    ap.add_argument("--version", default=None)
    ap.add_argument("--format", choices=["json", "sarif"], default="json")
    args = ap.parse_args()
    text = Path(args.config).read_text(encoding="utf-8")
    findings = audit_strongswan(text, args.version)
    out = to_sarif("strongswan-ipsec-hardening-auditor", args.config, findings) if args.format == "sarif" else {"findings": findings, "count": len(findings)}
    print(json.dumps(out, indent=2))
    return 2 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
