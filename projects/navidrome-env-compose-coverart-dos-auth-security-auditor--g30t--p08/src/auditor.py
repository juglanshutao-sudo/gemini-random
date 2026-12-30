"""Offline Security Auditor (V2 Hardened) for Navidrome (.env & docker-compose.yml).
Grounded in CVE-2026-25579 (GHSA-hrr4-3wgr-68x3): https://github.com/advisories/GHSA-hrr4-3wgr-68x3
"""
import argparse
import dataclasses
import ipaddress
import json
import math
import os
import posixpath
import re
import sys
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse

SEVERITY_RANK = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
SEC_SCORE = {"LOW": "3.0", "MEDIUM": "5.5", "HIGH": "8.0", "CRITICAL": "9.8"}
WEAK_SECRETS = {"changeme", "secret", "secret123", "default", "admin", "admin123", "password", "123456", "weak", "short", "test", "example"}
UNPINNED_TAGS = {"latest", "main", "master", "dev", "nightly", "edge", "beta", "next", "canary", "stable"}


@dataclasses.dataclass
class Finding:
    rule_id: str
    severity: str
    message: str
    location: str
    remediation: str


def _shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    freq = {ch: s.count(ch) / len(s) for ch in set(s)}
    return -sum(p * math.log2(p) for p in freq.values())


def _is_weak_secret(val: str, min_len: int = 24) -> bool:
    low = val.strip().lower()
    if not low or len(val) < min_len or low in WEAK_SECRETS:
        return True
    if any(tok in low for tok in ("changeme", "password", "123456", "default")):
        return True
    if len(set(val)) < 6 or _shannon_entropy(val) < 2.6:
        return True
    return False


def _is_insecure_http_url(url: str) -> bool:
    if not url:
        return False
    p = urlparse(url.strip())
    if p.scheme.lower() != "http":
        return False
    host = (p.hostname or "").lower()
    return host not in ("localhost", "127.0.0.1", "::1")


def _parse_size_bytes(val: str) -> Optional[int]:
    s = val.strip().upper()
    if not s or s == "UNLIMITED":
        return None
    m = re.fullmatch(r"(-?\d+(?:\.\d+)?)\s*(B|K|KB|KIB|M|MB|MIB|G|GB|GIB|T|TB|TIB)?", s)
    if not m:
        return None
    num = float(m.group(1))
    unit = m.group(2) or "B"
    mult = {"B": 1, "K": 1024, "KB": 1000, "KIB": 1024, "M": 1024**2, "MB": 1000**2, "MIB": 1024**2, "G": 1024**3, "GB": 1000**3, "GIB": 1024**3, "T": 1024**4, "TB": 1000**4, "TIB": 1024**4}[unit]
    return int(num * mult)


def _strip_unquoted_comment(val: str) -> str:
    in_s, in_d = False, False
    for i, ch in enumerate(val):
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif ch == "#" and not in_s and not in_d and (i == 0 or val[i - 1].isspace()):
            return val[:i].strip()
    return val.strip()


def _unquote(val: str) -> str:
    v = val.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
        return v[1:-1]
    return v


def parse_env_text(text: str) -> Dict[str, str]:
    env: Dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        k, v = line.split("=", 1)
        env[k.strip()] = _unquote(_strip_unquoted_comment(v))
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
    services: Dict[str, dict] = {}
    in_services = False
    cur_svc: Optional[str] = None
    cur_list: Optional[str] = None
    svc_indent = None
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        stripped = _strip_unquoted_comment(raw.strip())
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
                services[cur_svc] = {"image": "", "ports": [], "volumes": [], "environment": {}, "privileged": False, "user": "", "network_mode": ""}
                cur_list = None
                continue
        if cur_svc is None:
            continue
        if stripped.startswith("- "):
            item = _unquote(stripped[2:].strip())
            if cur_list == "ports":
                services[cur_svc]["ports"].append(item)
            elif cur_list == "volumes":
                services[cur_svc]["volumes"].append(item)
            elif cur_list == "environment" and "=" in item:
                ek, ev = item.split("=", 1)
                services[cur_svc]["environment"][ek.strip()] = _unquote(ev)
        elif ":" in stripped:
            key, val = stripped.split(":", 1)
            key = key.strip()
            val = _unquote(val)
            if key in ("ports", "volumes", "environment") and val == "":
                cur_list = key
            else:
                if cur_list == "environment" and indent > (svc_indent or 2) + 2:
                    services[cur_svc]["environment"][key] = val
                else:
                    cur_list = None
                    if key == "image":
                        services[cur_svc]["image"] = val
                    elif key == "privileged":
                        services[cur_svc]["privileged"] = val.lower() == "true"
                    elif key == "user":
                        services[cur_svc]["user"] = val
                    elif key == "network_mode":
                        services[cur_svc]["network_mode"] = val
    return services


def extract_image_tag(img: str) -> Tuple[Optional[str], bool]:
    """Return (tag_or_None, has_digest). Handles registry:port/repo:tag@sha256:... safely."""
    has_digest = "@" in img
    no_digest = img.split("@", 1)[0]
    last_slash = no_digest.rfind("/")
    after_slash = no_digest[last_slash + 1 :]
    if ":" in after_slash:
        return after_slash.rsplit(":", 1)[1], has_digest
    return None, has_digest


def parse_semver(tag: str) -> Optional[Tuple[int, int, int, bool]]:
    """Return (major, minor, patch, is_prerelease)."""
    m = re.search(r"v?(\d+)\.(\d+)(?:\.(\d+))?(-[A-Za-z0-9.]+)?", tag)
    if not m:
        return None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0), bool(m.group(4)))


def is_port_publicly_exposed(port_spec: str) -> bool:
    s = port_spec.strip().split("/", 1)[0]
    if not s:
        return False
    # Bare container port e.g. "3000" or "3000:3000"
    if s.startswith("["):
        end = s.find("]")
        host = s[1:end] if end != -1 else ""
        try:
            return not (host in ("127.0.0.1", "::1"))
        except ValueError:
            return True
    parts = s.split(":")
    if len(parts) <= 2:
        return True
    host = parts[0]
    if not host:
        return True
    try:
        return not (host in ("127.0.0.1", "::1"))
    except ValueError:
        return host.lower() != "localhost"


def audit(env_text: str = "", compose_text: str = "", env_file: str = ".env", compose_file: str = "docker-compose.yml") -> List[Finding]:
    env = parse_env_text(env_text)
    services = parse_compose_services(compose_text)
    image_kws = ['navidrome']
    # Apply Compose inline environment OVER .env (matching Docker Compose runtime precedence)
    for svc_name, svc in services.items():
        if any(kw in svc.get("image", "").lower() or kw in svc_name.lower() for kw in image_kws):
            for ek, ev in svc.get("environment", {}).items():
                env[ek] = resolve_var(ev, env)

    findings: List[Finding] = []
    target_is_patched = False

    for svc_name, svc in services.items():
        img = resolve_var(svc.get("image", ""), env)
        is_target = any(kw in img.lower() or kw in svc_name.lower() for kw in image_kws)
        if img and is_target:
            tag, has_digest = extract_image_tag(img)
            if not tag or tag.lower() in UNPINNED_TAGS:
                findings.append(Finding(
                    "CVE-001", "HIGH",
                    f"Service '{svc_name}' uses unpinned or digest-only image '{img}'; cannot verify fix for CVE-2026-25579 (>= 0.60.0)",
                    compose_file, f"Pin image to explicit semver >= 0.60.0 (https://github.com/advisories/GHSA-hrr4-3wgr-68x3)."
                ))
            else:
                ver = parse_semver(tag)
                if ver is None:
                    findings.append(Finding("CVE-001", "HIGH", f"Service '{svc_name}' image tag '{tag}' is non-semver; cannot verify CVE-2026-25579", compose_file, f"Pin image to >= 0.60.0."))
                else:
                    maj, mn, pat, is_pre = ver
                    if (maj, mn, pat) < (0, 60, 0) or ((maj, mn, pat) == (0, 60, 0) and is_pre):
                        findings.append(Finding(
                            "CVE-001", "CRITICAL",
                            f"Vulnerable Navidrome image '{img}' (< 0.60.0) affected by CVE-2026-25579 (GHSA-hrr4-3wgr-68x3)",
                            compose_file, f"Upgrade Navidrome to >= 0.60.0 (https://github.com/advisories/GHSA-hrr4-3wgr-68x3)."
                        ))
                    else:
                        target_is_patched = True

        if svc.get("network_mode", "").lower() == "host":
            findings.append(Finding("NET-001", "HIGH", f"Service '{svc_name}' uses network_mode: host, bypassing Docker network isolation", compose_file, "Use bridge networking and bind published ports to 127.0.0.1."))
        for p in svc.get("ports", []):
            p_res = resolve_var(p, env)
            if is_port_publicly_exposed(p_res):
                findings.append(Finding("NET-001", "HIGH", f"Service '{svc_name}' exposes port publicly ({p_res}) instead of binding to 127.0.0.1/::1", compose_file, "Bind published ports to 127.0.0.1 and terminate TLS at a reverse proxy."))
        if svc.get("privileged"):
            findings.append(Finding("CTR-001", "CRITICAL", f"Service '{svc_name}' runs with privileged: true", compose_file, "Remove privileged: true and drop Linux capabilities."))
        usr = svc.get("user", "").strip().lower()
        if usr in ("root", "0", "0:0"):
            findings.append(Finding("CTR-002", "HIGH", f"Service '{svc_name}' explicitly runs as root (user: {usr})", compose_file, "Run container as a dedicated non-root UID:GID."))

    for sk in ['ND_PASSWORDENCRYPTIONKEY', 'ND_LASTFM_SECRET']:
        if sk in env:
            if _is_weak_secret(env[sk], min_len=24):
                findings.append(Finding("SEC-001", "CRITICAL", f"Weak, low-entropy, or placeholder secret in {sk} (length={len(env[sk])})", env_file, f"Generate a >=32-byte cryptographically random value for {sk}."))
        elif sk in ['ND_PASSWORDENCRYPTIONKEY'] and env_text.strip():
            findings.append(Finding("SEC-001", "HIGH", f"Required secret {sk} is missing from configuration", env_file, f"Set a >=32-byte cryptographically random value for {sk}."))


    # ND-002: Public sharing enabled (HIGH if vulnerable/unpinned, MEDIUM advisory if patched >=0.60.0)
    if env.get("ND_ENABLESHARING", "").lower() in ("true", "1"):
        sev = "MEDIUM" if target_is_patched else "HIGH"
        findings.append(Finding("ND-002", sev, "ND_ENABLESHARING=true exposes public /share/img/<token> cover-art endpoints", env_file, "Disable ND_ENABLESHARING or enforce reverse-proxy rate limiting on >= 0.60.0."))
    # ND-003: Wide CIDR trusted reverse proxy auth bypass via ipaddress
    trusted = env.get("ND_EXTAUTH_TRUSTEDSOURCES", "").strip()
    if trusted:
        for entry in [x.strip() for x in trusted.split(",") if x.strip()]:
            if entry == "*":
                findings.append(Finding("ND-003", "CRITICAL", "ND_EXTAUTH_TRUSTEDSOURCES uses wildcard '*'", env_file, "Restrict to loopback or exact reverse-proxy CIDR."))
                continue
            try:
                net = ipaddress.ip_network(entry, strict=False)
                if net.prefixlen == 0 or (net.version == 4 and net.prefixlen <= 8) or (net.version == 6 and net.prefixlen <= 16):
                    findings.append(Finding("ND-003", "CRITICAL", f"ND_EXTAUTH_TRUSTEDSOURCES trusts overly broad CIDR ({entry}), enabling header-spoofing auth bypass", env_file, "Restrict ND_EXTAUTH_TRUSTEDSOURCES to loopback or exact reverse-proxy CIDR."))
            except ValueError:
                pass
    # ND-004: Unbounded or excessive ND_IMAGECACHESIZE (> 2GB or <= 0)
    cache_bytes = _parse_size_bytes(env.get("ND_IMAGECACHESIZE", ""))
    if cache_bytes is None or cache_bytes <= 0 or cache_bytes > 2 * 1024 * 1024 * 1024:
        findings.append(Finding("ND-004", "MEDIUM", f"ND_IMAGECACHESIZE is unbounded or excessive ({env.get('ND_IMAGECACHESIZE', 'unset')})", env_file, "Set a bounded cache cap <= 2GB such as ND_IMAGECACHESIZE=100MB."))

    return findings


def to_sarif(findings: List[Finding]) -> dict:
    level_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    rules_seen = {}
    for f in findings:
        if f.rule_id not in rules_seen:
            rules_seen[f.rule_id] = {
                "id": f.rule_id,
                "shortDescription": {"text": f"Navidrome security check {f.rule_id}"},
                "help": {"text": f.remediation},
                "properties": {"security-severity": SEC_SCORE.get(f.severity, "5.5")},
            }
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": "navidrome-env-compose-coverart-dos-auth-security-auditor--g30t--p08", "version": "2.0.0", "informationUri": "https://github.com/advisories/GHSA-hrr4-3wgr-68x3", "rules": list(rules_seen.values())}},
            "results": [{
                "ruleId": f.rule_id,
                "level": level_map.get(f.severity, "warning"),
                "message": {"text": f"{f.message} | Remediation: {f.remediation}"},
                "locations": [{"physicalLocation": {"artifactLocation": {"uri": f.location}}}],
                "properties": {"security-severity": SEC_SCORE.get(f.severity, "5.5")},
            } for f in findings],
        }],
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Navidrome Offline Security Auditor V2 (CVE-2026-25579)")
    ap.add_argument("--env", help="Path to .env file")
    ap.add_argument("--compose", help="Path to docker-compose.yml")
    ap.add_argument("--format", choices=["json", "sarif"], default="json")
    ap.add_argument("--fail-on", choices=["NONE", "LOW", "MEDIUM", "HIGH", "CRITICAL"], default="HIGH")
    args = ap.parse_args(argv)
    if not args.env and not args.compose:
        print("Error: supply at least one of --env or --compose", file=sys.stderr)
        return 1
    env_txt, cmp_txt = "", ""
    if args.env:
        if not os.path.exists(args.env):
            print(f"Error: file not found: {args.env}", file=sys.stderr)
            return 1
        with open(args.env, encoding="utf-8-sig") as ef:
            env_txt = ef.read()
    if args.compose:
        if not os.path.exists(args.compose):
            print(f"Error: file not found: {args.compose}", file=sys.stderr)
            return 1
        with open(args.compose, encoding="utf-8-sig") as cf:
            cmp_txt = cf.read()
    findings = audit(env_txt, cmp_txt, env_file=args.env or ".env", compose_file=args.compose or "docker-compose.yml")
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
