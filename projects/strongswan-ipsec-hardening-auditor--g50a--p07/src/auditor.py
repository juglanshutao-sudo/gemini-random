"""Offline strongSwan swanctl.conf / strongswan.conf Hardening Auditor (CVE-2026-132819 / CVE-2026-35330 / CVE-2026-35334)."""

import argparse
import json
import re
import sys
from pathlib import Path


def parse_version(raw: str):
    """Parse semver with prerelease flag: (major, minor, patch, is_prerelease)."""
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?(?:[-_]([A-Za-z0-9.]+))?", raw.strip())
    if not m:
        return None
    maj, mn = int(m.group(1)), int(m.group(2))
    pat = int(m.group(3)) if m.group(3) is not None else 0
    is_pre = bool(m.group(4))
    return (maj, mn, pat, is_pre)


def ver_lt(v, target: tuple[int, int, int]) -> bool:
    """True if v < target; prerelease on exact target (e.g., 3.5.4-rc1) counts as < 3.5.4."""
    maj, mn, pat, is_pre = v
    core = (maj, mn, pat)
    if core < target:
        return True
    if core == target and is_pre:
        return True
    return False


def strip_inline_comment(line: str, markers: str = "#;") -> str:
    in_sq = False
    in_dq = False
    out = []
    for ch in line:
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
    s = unquote(val).lower().strip()
    return bool(re.search(r"(^|[\s,:])(0\.0\.0\.0|\*|\[::\]|\[::0\]|:::|::0?($|[:/\s]))", s))


def to_sarif(tool_name: str, filepath: str, findings: list[dict]) -> dict:
    lvl_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "1.0.0"}},
            "results": [
                {
                    "ruleId": f["rule_id"],
                    "level": lvl_map.get(f["severity"], "warning"),
                    "message": {"text": f"{f['title']}: {f['detail']}"},
                    "locations": [{
                        "physicalLocation": {
                            "artifactLocation": {"uri": filepath},
                            "region": {"startLine": max(1, int(f.get("line", 1)))}
                        }
                    }],
                }
                for f in findings
            ],
        }],
    }



def audit_strongswan(text: str, version_override: str | None = None) -> list[dict]:
    findings: list[dict] = []
    ver_str = version_override
    active_lines: list[tuple[int, str]] = []

    for lineno, raw in enumerate(text.splitlines(), 1):
        if not ver_str:
            m = re.search(r"strongswan[_\s-]*version\s*[:=]\s*([0-9]+\.[0-9]+\.[0-9]+(?:-[A-Za-z0-9.]+)?)", raw, re.I)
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
        if re.search(r"\beap-(sim|aka)\b", low):
            findings.append({
                "rule_id": "STRONGSWAN-EAP-SIM-AKA",
                "severity": "HIGH",
                "line": lineno,
                "title": "EAP-SIM/AKA authentication enabled (CVE-2026-35330 attack surface)",
                "detail": f"Line {lineno} enables EAP-SIM/AKA; verify strongSwan >= 6.0.6 or disable libsimaka.",
            })
        if re.search(r"\bversion\s*=\s*1\b", low):
            findings.append({
                "rule_id": "STRONGSWAN-IKEV1-LEGACY",
                "severity": "HIGH",
                "line": lineno,
                "title": "Legacy IKEv1 enabled",
                "detail": "Migrate to IKEv2 (version = 2).",
            })
        if re.search(r"\b(des|3des|md5|sha1|modp768|modp1024)\b", low):
            findings.append({
                "rule_id": "STRONGSWAN-WEAK-PROPOSAL",
                "severity": "HIGH",
                "line": lineno,
                "title": "Weak cryptographic proposal detected",
                "detail": f"Weak cipher/DH/hash in '{line}'; use AES-GCM / ChaCha20-Poly1305 and ECP/Curve25519.",
            })
        m_sec = re.search(r"\bsecret\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s}]+)", line, re.I)
        if m_sec:
            sec = unquote(m_sec.group(1)).strip()
            if len(sec) < 16:
                findings.append({
                    "rule_id": "STRONGSWAN-WEAK-PSK",
                    "severity": "HIGH",
                    "line": lineno,
                    "title": "Weak pre-shared key (PSK)",
                    "detail": f"PSK length {len(sec)} (<16 characters).",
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
