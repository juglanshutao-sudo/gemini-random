#!/usr/bin/env python3
"""Zero-dependency static security auditor for Verdaccio config.yaml (npm private registry)."""
from __future__ import annotations
import argparse, json, re
from dataclasses import dataclass, asdict

@dataclass
class Finding:
    rule_id: str
    severity: str
    title: str
    evidence: str
    remediation: str

def strip_yaml_comment(line: str) -> str:
    """Strip inline # comments outside single/double quotes."""
    in_sq = False
    in_dq = False
    esc = False
    for i, ch in enumerate(line):
        if esc:
            esc = False
            continue
        if in_dq:
            if ch == "\\":
                esc = True
            elif ch == '"':
                in_dq = False
        elif in_sq:
            if ch == "'":
                in_sq = False
        else:
            if ch == '"':
                in_dq = True
            elif ch == "'":
                in_sq = True
            elif ch == "#" and (i == 0 or line[i - 1].isspace()):
                return line[:i].rstrip()
    return line.rstrip()

def unquote(val: str) -> str:
    v = val.strip()
    if len(v) >= 2 and ((v[0] == '"' and v[-1] == '"') or (v[0] == "'" and v[-1] == "'")):
        return v[1:-1]
    return v

def parse_packages_blocks(lines: list[str]) -> list[tuple[str, dict[str, str]]]:
    """Extract per-package indentation-scoped rules under top-level `packages:`."""
    blocks: list[tuple[str, dict[str, str]]] = []
    in_pkgs = False
    pkg_indent = None
    cur_pkg: str | None = None
    cur_map: dict[str, str] = {}

    for raw in lines:
        clean = strip_yaml_comment(raw)
        if not clean.strip():
            continue
        indent = len(clean) - len(clean.lstrip(" "))
        stripped = clean.strip()
        if indent == 0:
            if cur_pkg is not None:
                blocks.append((cur_pkg, cur_map))
                cur_pkg, cur_map = None, {}
            in_pkgs = stripped.startswith("packages:")
            pkg_indent = None
            continue
        if not in_pkgs:
            continue
        if pkg_indent is None:
            pkg_indent = indent
        if indent == pkg_indent and stripped.endswith(":"):
            if cur_pkg is not None:
                blocks.append((cur_pkg, cur_map))
            cur_pkg = unquote(stripped[:-1].strip())
            cur_map = {}
        elif cur_pkg is not None and indent > pkg_indent and ":" in stripped:
            k, v = stripped.split(":", 1)
            cur_map[k.strip()] = unquote(v.strip())
    if cur_pkg is not None:
        blocks.append((cur_pkg, cur_map))
    return blocks

def parse_https_section(lines: list[str]) -> dict[str, str]:
    in_https = False
    https_cfg: dict[str, str] = {}
    for raw in lines:
        clean = strip_yaml_comment(raw)
        if not clean.strip():
            continue
        indent = len(clean) - len(clean.lstrip(" "))
        stripped = clean.strip()
        if indent == 0:
            in_https = stripped.startswith("https:")
            continue
        if in_https and ":" in stripped:
            k, v = stripped.split(":", 1)
            https_cfg[k.strip()] = unquote(v.strip())
    return https_cfg

def audit_verdaccio_yaml(text: str) -> dict:
    raw_lines = text.splitlines()
    clean_lines = [strip_yaml_comment(l) for l in raw_lines]
    clean_text = "\n".join(clean_lines)
    findings: list[Finding] = []

    pkg_blocks = parse_packages_blocks(raw_lines)
    wildcard_access = [p for p, m in pkg_blocks if p in {"**", "*"} and "$all" in m.get("access", "")]
    if wildcard_access:
        findings.append(Finding(
            "VRD-001", "HIGH", "Wildcard package allows unauthenticated access ($all)",
            f"packages.{wildcard_access[0]}.access permits $all",
            "Restrict packages.'**'.access to $authenticated or explicit user/group roles."
        ))

    wildcard_publish = [
        p for p, m in pkg_blocks
        if p in {"**", "*"} and ("$all" in m.get("publish", "") or "$all" in m.get("unpublish", ""))
    ]
    if wildcard_publish:
        findings.append(Finding(
            "VRD-003", "CRITICAL", "Wildcard package allows anonymous publish/unpublish ($all)",
            f"packages.{wildcard_publish[0]} permits $all for publish/unpublish",
            "Restrict publish/unpublish to $authenticated or designated release maintainers."
        ))

    if re.search(r"^\s*max_users\s*:\s*(?!-1\b)\d+", clean_text, re.M):
        findings.append(Finding(
            "VRD-002", "HIGH", "Open self-registration enabled (htpasswd max_users != -1)",
            "htpasswd max_users allows arbitrary users to run npm adduser",
            "Set auth.htpasswd.max_users: -1 to disable self-registration."
        ))

    https_cfg = parse_https_section(raw_lines)
    has_https = bool(https_cfg.get("key") and https_cfg.get("cert"))
    listen_m = re.search(r"^\s*listen\s*:\s*(.+)$", clean_text, re.M)
    if listen_m:
        listen_val = unquote(listen_m.group(1).strip())
        exposed_all = (
            "0.0.0.0" in listen_val
            or "[::]" in listen_val
            or re.fullmatch(r":?\d+", listen_val) is not None
        )
        if exposed_all and not has_https:
            findings.append(Finding(
                "VRD-004", "HIGH", "Registry bound to all interfaces without HTTPS",
                f"listen: {listen_val} without valid https.key & https.cert",
                "Bind listen: 127.0.0.1:4873 behind a TLS reverse proxy or configure https.key and https.cert."
            ))

    if re.search(r"^\s*url_prefix\s*:\s*['\"]?http://", clean_text, re.M):
        findings.append(Finding(
            "VRD-005", "MEDIUM", "Insecure plaintext http:// url_prefix",
            "Tarball download URLs advertised over cleartext HTTP",
            "Set url_prefix to https://..."
        ))

    sec_m = re.search(r"^\s*secret\s*:\s*(.+)$", clean_text, re.M)
    if sec_m:
        val = unquote(sec_m.group(1).strip())
        is_env_ref = bool(re.fullmatch(r"\$\{[A-Za-z_][A-Za-z0-9_]*\}|\$[A-Za-z_][A-Za-z0-9_]*", val))
        if not is_env_ref and (len(val) < 32 or val.lower() in {"secret", "changeme", "verdaccio", "mysecret"}):
            findings.append(Finding(
                "VRD-006", "HIGH", "Weak or short JWT signing secret",
                f"secret length={len(val)} (<32 chars)",
                "Provide a >=32-byte random secret or inject via environment variable (e.g. ${VERDACCIO_SECRET})."
            ))

    if re.search(r"^\s*strict_ssl\s*:\s*false\b", clean_text, re.M | re.I):
        findings.append(Finding(
            "VRD-007", "HIGH", "Upstream uplink TLS verification disabled (strict_ssl: false)",
            "strict_ssl: false enables MITM on upstream npm packages",
            "Remove strict_ssl: false or set strict_ssl: true."
        ))

    weights = {"CRITICAL": 35, "HIGH": 20, "MEDIUM": 10, "LOW": 5}
    score = max(0, 100 - sum(weights[f.severity] for f in findings))
    return {"score": score, "count": len(findings), "findings": [asdict(f) for f in findings]}

INSECURE_SAMPLE = """
storage: ./storage
auth:
  htpasswd:
    file: ./htpasswd
    max_users: 1000
uplinks:
  npmjs:
    url: https://registry.npmjs.org/
    strict_ssl: false
packages:
  '**':
    access: $all
    publish: $all
listen: 0.0.0.0:4873
url_prefix: http://npm.internal.local/
security:
  api:
    jwt:
      secret: changeme
"""

HARDENED_SAMPLE = """
storage: ./storage
auth:
  htpasswd:
    file: ./htpasswd
    max_users: -1
uplinks:
  npmjs:
    url: https://registry.npmjs.org/
    strict_ssl: true
packages:
  '@public/*':
    access: $all
    publish: $authenticated
  '**':
    access: $authenticated
    publish: $authenticated
    unpublish: $authenticated
listen: 127.0.0.1:4873
url_prefix: https://npm.internal.local/
security:
  api:
    jwt:
      secret: ${VERDACCIO_JWT_SECRET}
"""

IPV6_SAMPLE = """
listen: "[::]:4873"
https:
  key: ""
  cert: ""
"""

def self_test() -> None:
    r_bad = audit_verdaccio_yaml(INSECURE_SAMPLE)
    ids = {f["rule_id"] for f in r_bad["findings"]}
    expected = {"VRD-001", "VRD-002", "VRD-003", "VRD-004", "VRD-005", "VRD-006", "VRD-007"}
    assert ids == expected, f"Expected {expected}, got {ids}"
    r_good = audit_verdaccio_yaml(HARDENED_SAMPLE)
    assert r_good["count"] == 0 and r_good["score"] == 100, f"Hardened failed: {r_good}"
    r_v6 = audit_verdaccio_yaml(IPV6_SAMPLE)
    assert any(f["rule_id"] == "VRD-004" for f in r_v6["findings"]), f"IPv6 bare listener missed: {r_v6}"
    print(f"[PASS] P05 Verdaccio self-test: insecure={r_bad['count']} findings (score={r_bad['score']}), hardened=0 findings (score=100), ipv6_check=PASS")

def main() -> None:
    ap = argparse.ArgumentParser(description="Verdaccio config.yaml static security auditor")
    ap.add_argument("file", nargs="?", help="Path to config.yaml")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-test")
    args = ap.parse_args()
    if args.self_test:
        self_test(); return
    if not args.file:
        ap.error("Provide config.yaml path or --self-test")
    with open(args.file, "r", encoding="utf-8") as f:
        res = audit_verdaccio_yaml(f.read())
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"Verdaccio Security Score: {res['score']}/100 ({res['count']} findings)")
        for item in res["findings"]:
            print(f"  [{item['severity']}] {item['rule_id']}: {item['title']} — {item['evidence']}")

if __name__ == "__main__":
    main()
