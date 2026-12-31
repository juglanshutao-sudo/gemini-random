APP_NAME = 'Karakeep'
APP_IMAGE_HINT = 'karakeep'
CVE_ID = 'CVE-2026-75774'
CVE_SUMMARY = 'OAuth Sign-In improper authentication in apps/web/server/auth.ts (GHSA-g3wj-5278-jq3m, <= 0.32.0)'
FIXED_VERSION_TUPLE = (0, 32, 1)
FIXED_VERSION_STR = '0.32.1'


import argparse
import ipaddress
import json
import os
import posixpath
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse


@dataclass
class Finding:
    rule_id: str
    severity: str
    title: str
    message: str
    file: str
    cve: Optional[str] = None
    remediation: str = ""


SEV_RANK = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
SARIF_LEVEL = {"LOW": "note", "MEDIUM": "warning", "HIGH": "error", "CRITICAL": "error"}
SARIF_SCORE = {"LOW": "3.5", "MEDIUM": "5.5", "HIGH": "7.8", "CRITICAL": "9.4"}


def parse_env_file(path: Path) -> Dict[str, str]:
    env: Dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip()
        if (len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"')):
            v = v[1:-1]
        env[k] = v
    return env


def parse_compose_basic(path: Path) -> Dict[str, object]:
    lines = path.read_text(encoding="utf-8").splitlines()
    images: List[str] = []
    ports: List[str] = []
    volumes: List[str] = []
    users: List[str] = []
    network_modes: List[str] = []
    env_vars: Dict[str, str] = {}
    section = None
    section_indent = -1

    for raw in lines:
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        if section and indent <= section_indent and not stripped.startswith("-"):
            section = None
            section_indent = -1

        m_img = re.match(r"^image\s*:\s*(.+)$", stripped)
        if m_img:
            images.append(m_img.group(1).strip().strip("'\""))
            continue
        m_usr = re.match(r"^user\s*:\s*(.+)$", stripped)
        if m_usr:
            users.append(m_usr.group(1).strip().strip("'\""))
            continue
        m_net = re.match(r"^network_mode\s*:\s*(.+)$", stripped)
        if m_net:
            network_modes.append(m_net.group(1).strip().strip("'\""))
            continue

        if re.match(r"^(ports|volumes|environment)\s*:\s*$", stripped):
            section = stripped.split(":")[0].strip()
            section_indent = indent
            continue

        if section == "ports" and stripped.startswith("-"):
            ports.append(stripped[1:].strip().strip("'\""))
        elif section == "volumes" and stripped.startswith("-"):
            volumes.append(stripped[1:].strip().strip("'\""))
        elif section == "environment":
            item = stripped[1:].strip() if stripped.startswith("-") else stripped
            if "=" in item:
                k, v = item.split("=", 1)
                env_vars[k.strip()] = v.strip().strip("'\"")
            elif ":" in item:
                k, v = item.split(":", 1)
                env_vars[k.strip()] = v.strip().strip("'\"")

    return {
        "images": images,
        "ports": ports,
        "volumes": volumes,
        "users": users,
        "network_modes": network_modes,
        "environment": env_vars,
    }


def extract_image_tag(image: str) -> str:
    # Strip @sha256:... digest while keeping tag if present
    base = image.split("@", 1)[0]
    last_slash = base.rfind("/")
    colon = base.rfind(":")
    if colon > last_slash:
        return base[colon + 1:]
    return ""


def parse_semver(tag: str) -> Optional[Tuple[int, int, int, bool]]:
    if not tag:
        return None
    t = tag.strip().lower()
    if t.startswith("v"):
        t = t[1:]
    m = re.match(r"^(\d+)\.(\d+)(?:\.(\d+))?(.*)$", t)
    if not m:
        return None
    maj, mn, pat = int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)
    is_pre = bool(m.group(4) and re.match(r"^[-.]?(rc|alpha|beta|pre|dev)", m.group(4)))
    return (maj, mn, pat, is_pre)


def is_version_vulnerable(tag: str, fixed: Tuple[int, int, int], inclusive_max: bool = False) -> bool:
    sv = parse_semver(tag)
    if sv is None:
        return False
    ver = (sv[0], sv[1], sv[2])
    is_pre = sv[3]
    if inclusive_max:
        return ver <= fixed
    if ver < fixed:
        return True
    if ver == fixed and is_pre:
        return True
    return False


def is_port_publicly_exposed(port_spec: str) -> bool:
    spec = port_spec.strip().strip("'\"").split("/")[0]
    if not spec:
        return False
    # IPv6 bracketed host
    m_v6 = re.match(r"^\[([^\]]+)\]:\d+:\d+$", spec)
    if m_v6:
        host = m_v6.group(1).strip().lower()
        return host not in ("::1",)
    parts = spec.split(":")
    if len(parts) == 1:
        return True  # bare container port or implicit publish
    if len(parts) == 2:
        return True  # host_port:container_port binds 0.0.0.0
    host = parts[0].strip().lower()
    if host in ("127.0.0.1", "localhost", "::1"):
        return False
    return True


def is_weak_secret(val: str, min_len: int = 24) -> bool:
    if not val or len(val) < min_len:
        return True
    low = val.lower()
    if any(tok in low for tok in ("changeme", "secret", "password", "default", "example", "test", "123456")):
        return True
    if len(set(val)) < 6:
        return True
    return False


def audit_deployment(compose_path: Optional[Path], env_path: Optional[Path]) -> List[Finding]:
    findings: List[Finding] = []
    env: Dict[str, str] = {}
    if env_path is not None:
        env.update(parse_env_file(env_path))

    compose_data: Dict[str, object] = {}
    if compose_path is not None:
        compose_data = parse_compose_basic(compose_path)
        # Docker Compose environment overrides .env
        env.update(compose_data.get("environment", {}))

    src_compose = str(compose_path) if compose_path else "<none>"
    src_env = str(env_path) if env_path else src_compose

    # 1. Image & CVE check
    for img in compose_data.get("images", []):
        if APP_IMAGE_HINT in img.lower():
            tag = extract_image_tag(img)
            if not tag or tag.lower() in ("latest", "stable", "main", "edge"):
                findings.append(Finding(
                    rule_id="IMG-001", severity="MEDIUM",
                    title="Unpinned floating container tag",
                    message=f"Image '{img}' uses a mutable/unpinned tag.",
                    file=src_compose,
                    remediation=f"Pin image to >= {FIXED_VERSION_STR} with an immutable digest."
                ))
            elif is_version_vulnerable(tag, FIXED_VERSION_TUPLE, inclusive_max=False):
                findings.append(Finding(
                    rule_id="CVE-001", severity="CRITICAL",
                    title=f"Vulnerable {APP_NAME} image ({CVE_ID})",
                    message=f"Image '{img}' (tag '{tag}') is vulnerable to {CVE_ID} ({CVE_SUMMARY}).",
                    file=src_compose, cve=CVE_ID,
                    remediation=f"Upgrade {APP_NAME} image to >= {FIXED_VERSION_STR}."
                ))

    # 2. Network & port exposure
    for nm in compose_data.get("network_modes", []):
        if nm.lower() == "host":
            findings.append(Finding(
                rule_id="NET-002", severity="HIGH",
                title="Host network mode enabled",
                message="Service uses network_mode: host, bypassing container network isolation.",
                file=src_compose,
                remediation="Use an isolated Docker bridge network behind a TLS reverse proxy."
            ))
    for p in compose_data.get("ports", []):
        if is_port_publicly_exposed(p):
            findings.append(Finding(
                rule_id="NET-001", severity="HIGH",
                title="Public port binding without loopback restriction",
                message=f"Port mapping '{p}' exposes service on all interfaces.",
                file=src_compose,
                remediation="Bind ports to 127.0.0.1:<port>:<port> behind a TLS reverse proxy."
            ))

    # 3. Root container execution & dangerous mounts
    for u in compose_data.get("users", []):
        if u.strip().lower() in ("root", "0", "0:0"):
            findings.append(Finding(
                rule_id="CTR-001", severity="MEDIUM",
                title="Container runs as root user",
                message=f"Explicit root execution configured via user: '{u}'.",
                file=src_compose,
                remediation="Run the container as a dedicated non-root UID/GID."
            ))
    for vol in compose_data.get("volumes", []):
        host_part = vol.split(":", 1)[0].strip()
        if host_part.startswith("/"):
            norm = posixpath.normpath(host_part)
            if norm in ("/", "/var/run/docker.sock", "/run/docker.sock", "/etc"):
                findings.append(Finding(
                    rule_id="CTR-002", severity="CRITICAL",
                    title="Dangerous host filesystem or Docker socket mount",
                    message=f"Volume '{vol}' mounts sensitive host path '{norm}'.",
                    file=src_compose,
                    remediation="Mount only dedicated application data directories."
                ))

    # 4. App-specific secret & security checks
    findings.extend(audit_app_specific(env, compose_data, src_env, src_compose))
    return findings



def audit_app_specific(env, compose_data, src_env, src_compose):
    out = []
    if is_weak_secret(env.get("NEXTAUTH_SECRET", ""), 32):
        out.append(Finding("AUTH-001", "CRITICAL", "Weak or missing NEXTAUTH_SECRET",
                           "Karakeep NEXTAUTH_SECRET must be >= 32 random chars.",
                           src_env, remediation="Generate with `openssl rand -base64 36`."))
    if env.get("DISABLE_SIGNUPS", "").lower() != "true":
        out.append(Finding("AUTH-002", "HIGH", "Open public signups enabled",
                           "DISABLE_SIGNUPS is not set to true; unauthorized users may register.",
                           src_env, remediation="Set DISABLE_SIGNUPS=true for private instances."))
    if env.get("OAUTH_ALLOW_DANGEROUS_EMAIL_ACCOUNT_LINKING", "").lower() == "true":
        out.append(Finding("AUTH-003", "HIGH", "Dangerous OAuth email account linking enabled",
                           "OAUTH_ALLOW_DANGEROUS_EMAIL_ACCOUNT_LINKING=true allows pre-hijacking/takeover.",
                           src_env, remediation="Disable OAUTH_ALLOW_DANGEROUS_EMAIL_ACCOUNT_LINKING."))
    if env.get("CRAWLER_ENABLE_ADBLOCKER", "").lower() == "false" and env.get("CRAWLER_ALLOWED_INTERNAL_HOSTNAMES", ""):
        out.append(Finding("SSRF-001", "HIGH", "Crawler internal hostnames allowlisted",
                           "CRAWLER_ALLOWED_INTERNAL_HOSTNAMES expands SSRF surface.",
                           src_env, remediation="Clear CRAWLER_ALLOWED_INTERNAL_HOSTNAMES."))
    return out


def to_sarif(findings: List[Finding]) -> Dict[str, object]:
    rules_map = {}
    results = []
    for f in findings:
        if f.rule_id not in rules_map:
            rules_map[f.rule_id] = {
                "id": f.rule_id,
                "name": f.rule_id,
                "shortDescription": {"text": f.title},
                "help": {"text": f.remediation or f.message},
                "properties": {"security-severity": SARIF_SCORE.get(f.severity, "5.0")},
            }
        results.append({
            "ruleId": f.rule_id,
            "level": SARIF_LEVEL.get(f.severity, "warning"),
            "message": {"text": f.message},
            "locations": [{"physicalLocation": {"artifactLocation": {"uri": f.file}}}],
            "properties": {"severity": f.severity, "cve": f.cve},
        })
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {"driver": {"name": f"{APP_NAME.lower().replace(' ', '-')}-auditor", "version": "1.0.0", "rules": list(rules_map.values())}},
            "results": results,
        }],
    }


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=f"Offline {APP_NAME} Compose/.env Security Auditor")
    ap.add_argument("--compose", type=str, default=None)
    ap.add_argument("--env", type=str, default=None)
    ap.add_argument("--format", choices=["json", "sarif", "text"], default="text")
    ap.add_argument("--fail-on", choices=["LOW", "MEDIUM", "HIGH", "CRITICAL"], default=None)
    args = ap.parse_args(argv)

    cp = Path(args.compose) if args.compose else None
    ep = Path(args.env) if args.env else None
    if cp is not None and not cp.exists():
        print(f"Error: compose file not found: {cp}", file=sys.stderr)
        return 2
    if ep is not None and not ep.exists():
        print(f"Error: env file not found: {ep}", file=sys.stderr)
        return 2
    if cp is None and ep is None:
        print("Error: specify --compose and/or --env", file=sys.stderr)
        return 2

    findings = audit_deployment(cp, ep)
    if args.format == "sarif":
        print(json.dumps(to_sarif(findings), indent=2))
    elif args.format == "json":
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id}: {f.title} ({f.file}) - {f.message}")
        if not findings:
            print("No security findings detected.")

    if args.fail_on:
        thresh = SEV_RANK[args.fail_on]
        if any(SEV_RANK.get(f.severity, 0) >= thresh for f in findings):
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
