import argparse
import json
import math
import re
import sys
from collections import Counter
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.parse import parse_qs, unquote, urlparse


@dataclass
class Finding:
    rule_id: str
    severity: str  # CRITICAL, HIGH, MEDIUM, LOW
    title: str
    evidence: str
    remediation: str
    cve: Optional[str] = None


SEVERITY_ORDER = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
SENSITIVE_HOST_PATHS = (
    "/", "/var/run/docker.sock", "/run/docker.sock", "/var/run",
    "/etc", "/etc/shadow", "/etc/passwd", "/proc", "/sys", "/root/.ssh",
)
DANGEROUS_CAPS = {"SYS_ADMIN", "ALL", "NET_ADMIN", "SYS_PTRACE", "DAC_OVERRIDE", "SYS_MODULE"}
FLOATING_TAGS = {"", "latest", "stable", "main", "edge", "nightly", "dev", "canary", "rc", "beta", "master", "develop", "alpine"}


def strip_inline_comment(val: str) -> str:
    """V2 fix (R4): strip unquoted inline # comments while preserving quoted # characters."""
    s = val.strip()
    if not s:
        return s
    in_single = False
    in_double = False
    out: List[str] = []
    for idx, ch in enumerate(s):
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            if idx == 0 or s[idx - 1].isspace():
                break
        out.append(ch)
    res = "".join(out).strip()
    if (res.startswith('"') and res.endswith('"')) or (res.startswith("'") and res.endswith("'")):
        res = res[1:-1]
    return res.strip()


def is_truthy(val: Optional[str]) -> bool:
    return (val or "").strip().lower() in ("true", "1", "yes", "on")


def parse_env_file(path: Path) -> Dict[str, str]:
    env: Dict[str, str] = {}
    if not path.exists():
        return env
    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        env[k.strip()] = strip_inline_comment(v)
    return env


def expand_env_vars(val: str, env: Dict[str, str]) -> str:
    """Expand ${VAR:-default} and ${VAR} references using merged env."""
    def _repl(m: re.Match) -> str:
        expr = m.group(1)
        if ":-" in expr:
            var, default = expr.split(":-", 1)
            return env.get(var.strip()) or default
        if "-" in expr:
            var, default = expr.split("-", 1)
            return env.get(var.strip(), default)
        return env.get(expr.strip(), m.group(0))
    return re.sub(r"\$\{([^}]+)\}", _repl, val)


def parse_compose_basic(path: Path) -> Dict:
    """V2 fix (R4): strip inline comments, parse flow lists, long-syntax ports/volumes, privileged, cap_add."""
    data = {
        "images": [],
        "ports": [],
        "env": {},
        "volumes": [],
        "users": [],
        "network_modes": [],
        "privileged": False,
        "cap_add": [],
        "raw": "",
    }
    if not path.exists():
        return data
    text = path.read_text(encoding="utf-8", errors="ignore")
    data["raw"] = text
    lines = text.splitlines()
    section: Optional[str] = None
    section_indent = -1
    cur_port_obj: Optional[Dict[str, str]] = None
    cur_vol_obj: Optional[Dict[str, str]] = None

    def flush_port():
        nonlocal cur_port_obj
        if cur_port_obj:
            host_ip = cur_port_obj.get("host_ip", "0.0.0.0")
            pub = cur_port_obj.get("published", "")
            tgt = cur_port_obj.get("target", "")
            if pub or tgt:
                data["ports"].append(f"{host_ip}:{pub}:{tgt}")
            cur_port_obj = None

    def flush_vol():
        nonlocal cur_vol_obj
        if cur_vol_obj:
            src = cur_vol_obj.get("source", "")
            tgt = cur_vol_obj.get("target", "")
            if src:
                data["volumes"].append(f"{src}:{tgt}")
            cur_vol_obj = None

    for raw in lines:
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        stripped = strip_inline_comment(raw)
        if not stripped:
            continue
        if section and indent <= section_indent and not stripped.startswith("-"):
            flush_port()
            flush_vol()
            section = None

        m_img = re.match(r"^image:\s*(.+)$", stripped)
        if m_img:
            data["images"].append(strip_inline_comment(m_img.group(1)))
            continue
        m_usr = re.match(r"^user:\s*(.+)$", stripped)
        if m_usr:
            data["users"].append(strip_inline_comment(m_usr.group(1)))
            continue
        m_net = re.match(r"^network_mode:\s*(.+)$", stripped)
        if m_net:
            data["network_modes"].append(strip_inline_comment(m_net.group(1)))
            continue
        m_priv = re.match(r"^privileged:\s*(.+)$", stripped)
        if m_priv and is_truthy(strip_inline_comment(m_priv.group(1))):
            data["privileged"] = True
            continue

        # Flow-style lists on same line
        m_ports_flow = re.match(r"^ports:\s*\[(.+)\]$", stripped)
        if m_ports_flow:
            for item in m_ports_flow.group(1).split(","):
                v = strip_inline_comment(item)
                if v:
                    data["ports"].append(v)
            continue
        m_caps_flow = re.match(r"^cap_add:\s*\[(.+)\]$", stripped)
        if m_caps_flow:
            for item in m_caps_flow.group(1).split(","):
                v = strip_inline_comment(item).upper()
                if v:
                    data["cap_add"].append(v)
            continue

        if stripped == "ports:":
            flush_port(); flush_vol()
            section, section_indent = "ports", indent
            continue
        if stripped == "environment:":
            flush_port(); flush_vol()
            section, section_indent = "environment", indent
            continue
        if stripped == "volumes:":
            flush_port(); flush_vol()
            section, section_indent = "volumes", indent
            continue
        if stripped == "cap_add:":
            flush_port(); flush_vol()
            section, section_indent = "cap_add", indent
            continue

        if section == "ports":
            if stripped.startswith("- "):
                flush_port()
                item = strip_inline_comment(stripped[2:])
                if re.match(r"^(target|published|host_ip|protocol|mode):", item):
                    cur_port_obj = {}
                    k, v = item.split(":", 1)
                    cur_port_obj[k.strip()] = strip_inline_comment(v)
                else:
                    data["ports"].append(item)
            elif cur_port_obj is not None and ":" in stripped:
                k, v = stripped.split(":", 1)
                cur_port_obj[k.strip()] = strip_inline_comment(v)
        elif section == "volumes":
            if stripped.startswith("- "):
                flush_vol()
                item = strip_inline_comment(stripped[2:])
                if re.match(r"^(type|source|target|read_only):", item):
                    cur_vol_obj = {}
                    k, v = item.split(":", 1)
                    cur_vol_obj[k.strip()] = strip_inline_comment(v)
                else:
                    data["volumes"].append(item)
            elif cur_vol_obj is not None and ":" in stripped:
                k, v = stripped.split(":", 1)
                cur_vol_obj[k.strip()] = strip_inline_comment(v)
        elif section == "cap_add" and stripped.startswith("- "):
            data["cap_add"].append(strip_inline_comment(stripped[2:]).upper())
        elif section == "environment":
            if stripped.startswith("- "):
                kv = strip_inline_comment(stripped[2:])
                if "=" in kv:
                    k, v = kv.split("=", 1)
                    data["env"][k.strip()] = strip_inline_comment(v)
            elif ":" in stripped:
                k, v = stripped.split(":", 1)
                data["env"][k.strip()] = strip_inline_comment(v)

    flush_port()
    flush_vol()
    return data


def extract_image_tag(image: str) -> Tuple[str, bool]:
    """Returns (tag, has_digest). Digest-only pins are NOT floating tags."""
    has_digest = "@sha256:" in image
    base = image.split("@")[0]
    last_slash = base.rfind("/")
    tail = base[last_slash + 1:]
    if ":" in tail:
        return tail.split(":", 1)[1], has_digest
    return "", has_digest


def parse_semver(tag: str) -> Optional[Tuple[int, int, int, str]]:
    m = re.match(r"^v?(\d+)\.(\d+)(?:\.(\d+))?(.*)$", tag.strip())
    if not m:
        return None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0), m.group(4) or "")


def is_version_vulnerable(tag: str, fixed_tuple: Tuple[int, int, int]) -> Optional[bool]:
    sv = parse_semver(tag)
    if sv is None:
        return None
    ver = sv[:3]
    suffix = sv[3].lower()
    is_prerelease = bool(re.match(r"^[-.]?(rc|alpha|beta|pre|dev)", suffix))
    if ver < fixed_tuple:
        return True
    if ver == fixed_tuple and is_prerelease:
        return True
    return False


def is_port_publicly_exposed(port_spec: str) -> bool:
    s = port_spec.strip().strip('"').strip("'")
    if not s or ":" not in s:
        return False
    # Handle IPv6 bracketed host bindings, including port ranges like [::1]:3000-3005:3000-3005
    m_v6 = re.match(r"^\[([^\]]+)\]:", s)
    if m_v6:
        host = m_v6.group(1)
        return host not in ("::1", "localhost")
    parts = s.split(":")
    if len(parts) == 2:
        return True
    host = parts[0]
    return host not in ("127.0.0.1", "localhost", "::1")


def shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    counts = Counter(s)
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


def is_weak_secret(val: Optional[str], min_len: int = 32) -> bool:
    """V2 fix (R4): detect short, placeholder, repeating-pattern, and low-entropy secrets."""
    if not val:
        return True
    v = val.strip()
    if len(v) < min_len:
        return True
    low = v.lower()
    weak_tokens = ("changeme", "secret", "password", "example", "default", "replace_me", "your_secret", "s3cr3t")
    if any(t in low for t in weak_tokens):
        return True
    if len(set(v)) < 8:
        return True
    # Repeating periodic pattern check (period 1..12)
    for p in range(1, min(13, len(v) // 2 + 1)):
        if (v[:p] * (len(v) // p + 1))[:len(v)] == v:
            return True
    # Shannon entropy check (random base64/hex >= 3.4 bits/char)
    if shannon_entropy(v) < 3.35:
        return True
    return False


def is_root_user(u: str) -> bool:
    s = u.strip().lower()
    uid = s.split(":", 1)[0]
    return uid in ("root", "0")


def to_sarif(tool_name: str, target: str, findings: List[Finding]) -> Dict:
    lvl = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "2.0.0", "rules": [{"id": f.rule_id, "shortDescription": {"text": f.title}} for f in findings]}},
            "results": [{
                "ruleId": f.rule_id,
                "level": lvl.get(f.severity, "warning"),
                "message": {"text": f"{f.title} | Evidence: {f.evidence} | Fix: {f.remediation}"},
                "locations": [{"physicalLocation": {"artifactLocation": {"uri": target}}}],
            } for f in findings],
        }],
    }


def run_cli(tool_name: str, audit_fn):
    ap = argparse.ArgumentParser(description=f"{tool_name} offline security auditor (V2)")
    ap.add_argument("--compose", type=Path, required=True)
    ap.add_argument("--env", type=Path, default=None)
    ap.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    ap.add_argument("--fail-on", choices=["LOW", "MEDIUM", "HIGH", "CRITICAL"], default="HIGH")
    args = ap.parse_args()
    findings = audit_fn(args.compose, args.env)
    if args.format == "json":
        print(json.dumps([asdict(f) for f in findings], indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif(tool_name, str(args.compose), findings), indent=2))
    else:
        for f in findings:
            cve_s = f" [{f.cve}]" if f.cve else ""
            print(f"[{f.severity}] {f.rule_id}{cve_s}: {f.title}\n  Evidence: {f.evidence}\n  Fix: {f.remediation}")
        if not findings:
            print("PASS: No security findings detected.")
    thresh = SEVERITY_ORDER[args.fail_on]
    if any(SEVERITY_ORDER[f.severity] >= thresh for f in findings):
        sys.exit(2)
    sys.exit(0)


def audit_deployment(compose_path: Path, env_path: Optional[Path] = None) -> List[Finding]:
    c = parse_compose_basic(compose_path)
    env = parse_env_file(env_path) if env_path else {}
    env.update(c["env"])
    findings: List[Finding] = []

    for raw_img in c["images"]:
        img = expand_env_vars(raw_img, env)
        if "actual" in img.lower():
            tag, has_digest = extract_image_tag(img)
            if not tag and has_digest:
                continue  # Digest-only pin is immutable; skip IMG-001
            if tag.lower() in FLOATING_TAGS or "${" in tag:
                findings.append(Finding("IMG-001", "HIGH", "Unpinned, unresolved, or floating container tag", f"image: {raw_img}", "Pin image to >= 26.4.0 (or immutable @sha256 digest).", "CVE-2026-33318"))
            else:
                vuln = is_version_vulnerable(tag, (26, 4, 0))
                if vuln:
                    findings.append(Finding("CVE-001", "CRITICAL", "Actual Budget < 26.4.0 OpenID privilege escalation via /account/change-password (GHSA-prp4-2f49-fcgp)", f"image: {img}", "Upgrade container image to >= 26.4.0.", "CVE-2026-33318"))

    for p in c["ports"]:
        if is_port_publicly_exposed(p):
            findings.append(Finding("NET-001", "HIGH", "Service port bound to all interfaces (0.0.0.0/::)", f"port: {p}", "Bind to 127.0.0.1:<port>:<port> behind a TLS reverse proxy."))
    for nm in c["network_modes"]:
        if nm.lower() == "host":
            findings.append(Finding("NET-002", "HIGH", "Host network_mode bypasses container network isolation", "network_mode: host", "Use a dedicated bridge network instead of host networking."))
    for u in c["users"]:
        if is_root_user(u):
            findings.append(Finding("CTR-001", "MEDIUM", "Container configured to run as root", f"user: {u}", "Run as a non-root UID/GID."))
    if c["privileged"]:
        findings.append(Finding("CTR-003", "CRITICAL", "Privileged container mode enabled", "privileged: true", "Remove `privileged: true` and drop unnecessary Linux capabilities."))
    bad_caps = [cap for cap in c["cap_add"] if cap in DANGEROUS_CAPS]
    if bad_caps:
        findings.append(Finding("CTR-004", "HIGH", "Dangerous Linux capabilities granted via cap_add", f"cap_add: {bad_caps}", "Remove dangerous capabilities from cap_add."))
    for v in c["volumes"]:
        host_p = v.split(":", 1)[0].strip()
        if host_p in SENSITIVE_HOST_PATHS or any(host_p.startswith(p + "/") for p in ("/etc", "/proc", "/sys", "/root/.ssh")):
            findings.append(Finding("CTR-002", "CRITICAL", "Sensitive host filesystem or Docker socket mounted", f"volume: {v}", "Remove host root/etc/proc/sys/docker.sock bind mount."))

    login_m = env.get("ACTUAL_LOGIN_METHOD", "").strip().lower()
    allowed_raw = env.get("ACTUAL_ALLOWED_LOGIN_METHODS", "").strip().lower()
    allowed_set = {x.strip() for x in allowed_raw.split(",") if x.strip()}
    if login_m == "openid" and (not allowed_set or "password" in allowed_set):
        findings.append(Finding("AUTH-001", "HIGH", "OpenID enabled while password login fallback remains allowed or unset", f"ACTUAL_ALLOWED_LOGIN_METHODS={allowed_raw or '<unset (defaults to password)>'}", "Set ACTUAL_ALLOWED_LOGIN_METHODS=openid after migrating to OpenID."))
    proxies = [x.strip() for x in env.get("ACTUAL_TRUSTED_PROXIES", "").split(",") if x.strip()]
    if any(p in ("*", "0.0.0.0/0", "::/0") for p in proxies):
        findings.append(Finding("NET-003", "HIGH", "Wildcard ACTUAL_TRUSTED_PROXIES allows X-Forwarded-For spoofing", f"ACTUAL_TRUSTED_PROXIES={env.get('ACTUAL_TRUSTED_PROXIES')}", "Restrict ACTUAL_TRUSTED_PROXIES to your reverse proxy CIDR/IP."))
    bind_host = env.get("ACTUAL_HOSTNAME", "").strip()
    if (not bind_host or bind_host in ("0.0.0.0", "::")) and not env.get("ACTUAL_HTTPS_KEY"):
        findings.append(Finding("TLS-001", "MEDIUM", "Actual server bound publicly without native HTTPS key configured", f"ACTUAL_HOSTNAME={bind_host or '<default 0.0.0.0/::>'}, ACTUAL_HTTPS_KEY=<unset>", "Bind to 127.0.0.1 behind TLS reverse proxy or set ACTUAL_HTTPS_KEY/CERT."))

    return findings


if __name__ == "__main__":
    run_cli("actual-budget-security-auditor", audit_deployment)
