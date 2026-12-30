"""Offline Security Auditor for Navidrome (.env & docker-compose.yml).
Grounded in CVE-2026-25579 (GHSA-hrr4-3wgr-68x3): https://github.com/advisories/GHSA-hrr4-3wgr-68x3
"""
import argparse
import dataclasses
import json
import os
import re
import sys
from typing import Dict, List, Optional, Tuple

SEVERITY_RANK = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
WEAK_SECRETS = {"changeme", "secret", "secret123", "default", "admin", "admin123", "password", "123456", "weak", "short", "test", "example"}


@dataclasses.dataclass
class Finding:
    rule_id: str
    severity: str
    message: str
    location: str
    remediation: str


def parse_env_text(text: str) -> Dict[str, str]:
    env: Dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
            v = v[1:-1]
        else:
            if " #" in v:
                v = v.split(" #", 1)[0].strip()
        env[k] = v
    return env


def resolve_var(val: str, env: Dict[str, str]) -> str:
    def _sub(m):
        name, op, default = m.group(1), m.group(2), m.group(3)
        if op == ":-":
            return env.get(name) or default or ""
        if op == "-":
            return env[name] if name in env else (default or "")
        return env.get(name, "")
    return re.sub(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?:(:-|-)([^}]*))?\}", _sub, val)


def parse_compose_services(text: str) -> Dict[str, dict]:
    """Minimal zero-dependency per-service Docker Compose YAML parser."""
    services: Dict[str, dict] = {}
    in_services = False
    cur_svc: Optional[str] = None
    cur_list: Optional[str] = None
    svc_indent = None
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        stripped = raw.strip()
        if indent == 0:
            in_services = stripped.startswith("services:")
            cur_svc = None
            cur_list = None
            svc_indent = None
            continue
        if not in_services:
            continue
        if svc_indent is None or indent == svc_indent:
            if stripped.endswith(":") and not stripped.startswith("-"):
                svc_indent = indent
                cur_svc = stripped[:-1].strip()
                services[cur_svc] = {"image": "", "ports": [], "volumes": [], "environment": {}, "privileged": False, "user": ""}
                cur_list = None
                continue
        if cur_svc is None:
            continue
        if stripped.startswith("- "):
            item = stripped[2:].strip().strip('"').strip("'")
            if cur_list == "ports":
                services[cur_svc]["ports"].append(item)
            elif cur_list == "volumes":
                services[cur_svc]["volumes"].append(item)
            elif cur_list == "environment" and "=" in item:
                ek, ev = item.split("=", 1)
                services[cur_svc]["environment"][ek.strip()] = ev.strip()
        elif ":" in stripped:
            key, val = stripped.split(":", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if " #" in val:
                val = val.split(" #", 1)[0].strip()
            if key in ("ports", "volumes", "environment") and val == "":
                cur_list = key
            else:
                if cur_list == "environment" and indent >= (svc_indent or 2) + 4:
                    services[cur_svc]["environment"][key] = val
                else:
                    cur_list = None
                    if key == "image":
                        services[cur_svc]["image"] = val
                    elif key == "privileged":
                        services[cur_svc]["privileged"] = val.lower() == "true"
                    elif key == "user":
                        services[cur_svc]["user"] = val
    return services


def parse_semver(tag: str) -> Optional[Tuple[int, int, int]]:
    m = re.search(r"v?(\d+)\.(\d+)(?:\.(\d+))?", tag)
    if not m:
        return None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0))


def audit(env_text: str = "", compose_text: str = "") -> List[Finding]:
    env = parse_env_text(env_text)
    services = parse_compose_services(compose_text)
    # Merge inline compose environment for target service
    for svc_name, svc in services.items():
        if "navidrome" in svc.get("image", "").lower() or "navidrome" in svc_name.lower():
            for ek, ev in svc.get("environment", {}).items():
                env.setdefault(ek, resolve_var(ev, env))

    findings: List[Finding] = []
    # Rule 001: CVE version & unpinned tag check
    for svc_name, svc in services.items():
        img = resolve_var(svc.get("image", ""), env)
        if not img:
            continue
        if "navidrome" in img.lower() or "navidrome" in svc_name.lower():
            if ":" not in img or img.endswith(":latest") or img.endswith(":main"):
                findings.append(Finding(
                    "CVE-001", "HIGH",
                    f"Service '{svc_name}' uses unpinned image '{img}'; cannot verify fix for CVE-2026-25579 (>= 0.60.0)",
                    f"services.{svc_name}.image",
                    f"Pin image to >= 0.60.0 (see https://github.com/advisories/GHSA-hrr4-3wgr-68x3)."
                ))
            else:
                tag = img.rsplit(":", 1)[1]
                ver = parse_semver(tag)
                if ver is not None and ver < (0, 60, 0):
                    findings.append(Finding(
                        "CVE-001", "CRITICAL",
                        f"Vulnerable Navidrome image '{img}' (< 0.60.0) affected by CVE-2026-25579 (GHSA-hrr4-3wgr-68x3)",
                        f"services.{svc_name}.image",
                        f"Upgrade Navidrome to >= 0.60.0 (https://github.com/advisories/GHSA-hrr4-3wgr-68x3)."
                    ))
        # Host port exposure check
        for p in svc.get("ports", []):
            p_res = resolve_var(p, env)
            if p_res.startswith("0.0.0.0:") or (p_res.count(":") == 1 and not p_res.startswith("127.0.0.1")):
                findings.append(Finding(
                    "NET-001", "HIGH",
                    f"Service '{svc_name}' exposes port publicly ({p_res}) instead of binding to 127.0.0.1 behind TLS proxy",
                    f"services.{svc_name}.ports",
                    "Bind published ports to 127.0.0.1 and terminate TLS at a reverse proxy."
                ))
        if svc.get("privileged"):
            findings.append(Finding(
                "CTR-001", "CRITICAL",
                f"Service '{svc_name}' runs with privileged: true",
                f"services.{svc_name}.privileged",
                "Remove privileged: true and drop unnecessary Linux capabilities."
            ))

    # Secret strength checks
    for sk in ['ND_PASSWORDENCRYPTIONKEY', 'ND_LASTFM_SECRET']:
        if sk in env:
            val = env[sk]
            if val.lower() in WEAK_SECRETS or len(val) < 24:
                findings.append(Finding(
                    "SEC-001", "CRITICAL",
                    f"Weak or placeholder secret detected in {sk} (length={len(val)})",
                    sk,
                    f"Generate a >=32-byte cryptographically random value for {sk}."
                ))

    # App-specific rules
    # ND-002: Public sharing enabled (expands CVE-2026-25579 unauthenticated /share/img/<token> DoS surface)
    if env.get("ND_ENABLESHARING", "").lower() in ("true", "1"):
        findings.append(Finding("ND-002", "HIGH", "ND_ENABLESHARING=true exposes public /share/img/<token> cover-art endpoints", "ND_ENABLESHARING", "Disable ND_ENABLESHARING or upgrade to >= 0.60.0 and enforce reverse-proxy rate limiting."))
    # ND-003: Wildcard trusted reverse proxy auth bypass
    trusted = env.get("ND_EXTAUTH_TRUSTEDSOURCES", "")
    if "0.0.0.0/0" in trusted or "::/0" in trusted or "*" in trusted:
        findings.append(Finding("ND-003", "CRITICAL", f"ND_EXTAUTH_TRUSTEDSOURCES trusts all IPs ({trusted}), enabling header-spoofing auth bypass", "ND_EXTAUTH_TRUSTEDSOURCES", "Restrict ND_EXTAUTH_TRUSTEDSOURCES to loopback or exact reverse-proxy CIDR."))
    # ND-004: Unbounded or huge ND_IMAGECACHESIZE
    cache_sz = env.get("ND_IMAGECACHESIZE", "").strip().upper()
    if cache_sz in ("", "0", "UNLIMITED"):
        findings.append(Finding("ND-004", "MEDIUM", "ND_IMAGECACHESIZE is not explicitly bounded (amplifies cover-art disk exhaustion risk)", "ND_IMAGECACHESIZE", "Set a bounded cache cap such as ND_IMAGECACHESIZE=100MB."))
    return findings


def to_sarif(findings: List[Finding]) -> dict:
    level_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": "navidrome-env-compose-coverart-dos-auth-security-auditor--g30t--p08", "version": "1.0.0", "informationUri": "https://github.com/advisories/GHSA-hrr4-3wgr-68x3"}},
            "results": [{
                "ruleId": f.rule_id,
                "level": level_map.get(f.severity, "warning"),
                "message": {"text": f"{f.message} | Remediation: {f.remediation}"},
                "locations": [{"physicalLocation": {"artifactLocation": {"uri": f.location}}}],
            } for f in findings],
        }],
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Navidrome Offline Security Auditor (CVE-2026-25579)")
    ap.add_argument("--env", help="Path to .env file")
    ap.add_argument("--compose", help="Path to docker-compose.yml")
    ap.add_argument("--format", choices=["json", "sarif"], default="json")
    ap.add_argument("--fail-on", choices=["NONE", "LOW", "MEDIUM", "HIGH", "CRITICAL"], default="HIGH")
    args = ap.parse_args(argv)
    env_txt = ""
    if args.env and os.path.exists(args.env):
        with open(args.env, encoding="utf-8") as ef:
            env_txt = ef.read()
    cmp_txt = ""
    if args.compose and os.path.exists(args.compose):
        with open(args.compose, encoding="utf-8") as cf:
            cmp_txt = cf.read()
    findings = audit(env_txt, cmp_txt)
    if args.format == "sarif":
        print(json.dumps(to_sarif(findings), indent=2))
    else:
        print(json.dumps([dataclasses.asdict(f) for f in findings], indent=2))
    if args.fail_on != "NONE":
        thresh = SEVERITY_RANK[args.fail_on]
        if any(SEVERITY_RANK.get(f.severity, 0) >= thresh for f in findings):
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
