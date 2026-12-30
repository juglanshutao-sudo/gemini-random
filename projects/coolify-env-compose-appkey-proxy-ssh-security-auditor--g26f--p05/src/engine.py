"""Hardened V2 offline .env & Docker Compose security audit engine with SARIF 2.1.0 output."""
from __future__ import annotations
import argparse
import json
import pathlib
import re
from dataclasses import asdict, dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple
import yaml

SEVERITY_RANK = {"critical": 4, "high": 3, "medium": 2, "low": 1, "info": 0}
SARIF_LEVEL = {"critical": "error", "high": "error", "medium": "warning", "low": "note", "info": "note"}

WEAK_SECRETS = {
    "changeme", "change-me", "change_me", "secret", "password", "admin", "root",
    "123456", "12345678", "test", "example", "default", "replace_me", "your_secret_here",
    "mysecret", "supersecret", "insecure", "dev", "development", "placeholder",
}

DANGEROUS_CAPS = {"SYS_ADMIN", "ALL", "NET_ADMIN", "SYS_PTRACE", "DAC_READ_SEARCH"}


@dataclass
class Finding:
    rule_id: str
    severity: str
    title: str
    message: str
    file: str
    service: str = ""
    key: str = ""
    remediation: str = ""
    references: List[str] = field(default_factory=list)


def parse_env_file(path: pathlib.Path) -> Dict[str, str]:
    env: Dict[str, str] = {}
    if not path.exists():
        return env
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip()
        # Handle quoted value with optional trailing inline comment: KEY="val" # comment
        m_quoted = re.match(r'^("([^"]*)"|\'([^\']*)\')(?:\s+#.*)?$', v)
        if m_quoted:
            v = m_quoted.group(2) if m_quoted.group(2) is not None else m_quoted.group(3)
        elif " #" in v:
            v = v.split(" #", 1)[0].strip()
        env[k] = v
    return env


def is_placeholder_or_weak(val: str, min_len: int = 16) -> bool:
    s = val.strip()
    if not s:
        return True
    # Only treat pure bare ${VAR} (with no weak fallback default) as externalized secret
    if re.fullmatch(r"\$\{[A-Za-z_][A-Za-z0-9_]*\}", s):
        return False
    # If interpolation has a fallback default like ${VAR:-changeme} or ${VAR-secret}, inspect the fallback!
    m_fb = re.fullmatch(r"\$\{[A-Za-z_][A-Za-z0-9_]*:?[-=]([^}]*)\}", s)
    if m_fb:
        s = m_fb.group(1).strip()
        if not s:
            return True
    low = s.lower()
    if low in WEAK_SECRETS or any(tok in low for tok in ("changeme", "replace_me", "your_", "example", "placeholder")):
        return True
    if len(s) < min_len:
        return True
    if len(set(s)) < min(6, len(s)):
        return True
    return False


def parse_compose_services(path: pathlib.Path) -> Dict[str, Dict[str, Any]]:
    if not path.exists():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8", errors="replace")) or {}
    services = data.get("services") or {}
    return services if isinstance(services, dict) else {}


def _load_compose_env_files(svc_cfg: Dict[str, Any], compose_dir: pathlib.Path) -> Dict[str, str]:
    loaded: Dict[str, str] = {}
    ef = svc_cfg.get("env_file")
    if not ef:
        return loaded
    entries = [ef] if isinstance(ef, (str, dict)) else (ef if isinstance(ef, list) else [])
    for item in entries:
        rel = item.get("path") if isinstance(item, dict) else str(item)
        if not rel:
            continue
        p = (compose_dir / rel).resolve() if not pathlib.Path(rel).is_absolute() else pathlib.Path(rel)
        if p.exists():
            loaded.update(parse_env_file(p))
    return loaded


def extract_service_env(svc_cfg: Dict[str, Any], base_env: Dict[str, str], compose_path: Optional[pathlib.Path] = None) -> Dict[str, str]:
    merged = dict(base_env)
    if compose_path is not None:
        merged.update(_load_compose_env_files(svc_cfg, compose_path.parent))
    raw_env = svc_cfg.get("environment")
    if isinstance(raw_env, dict):
        for k, v in raw_env.items():
            if v is None:
                merged.setdefault(str(k), "")
            else:
                merged[str(k)] = str(v)
    elif isinstance(raw_env, list):
        for item in raw_env:
            s = str(item)
            if "=" in s:
                k, v = s.split("=", 1)
                merged[k.strip()] = v.strip()
            else:
                merged.setdefault(s.strip(), "")
    resolved: Dict[str, str] = {}
    for k, v in merged.items():
        m = re.fullmatch(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::?[-=]([^}]*))?\}", v.strip())
        if m:
            ref_k, default_v = m.group(1), m.group(2)
            if ref_k in base_env and base_env[ref_k]:
                resolved[k] = base_env[ref_k]
            elif default_v is not None:
                resolved[k] = default_v
            else:
                resolved[k] = v
        else:
            resolved[k] = v
    return resolved


def parse_exposed_ports(svc_cfg: Dict[str, Any]) -> List[Tuple[str, str]]:
    """Return list of (normalized_bind_ip, host_port_or_spec) handling IPv4 and bracketed IPv6."""
    out: List[Tuple[str, str]] = []
    for p in svc_cfg.get("ports") or []:
        if isinstance(p, dict):
            host_ip = str(p.get("host_ip") or "0.0.0.0").strip().strip("[]")
            pub = str(p.get("published") or p.get("target") or "")
            out.append((host_ip, pub))
        else:
            s = str(p).strip().strip('"').strip("'")
            # Bracketed IPv6: [::1]:5432:5432 or [::]:5432:5432
            m6 = re.match(r"^\[([^\]]+)\]:([^:]+)(?::(.+))?$", s)
            if m6:
                out.append((m6.group(1), m6.group(2)))
                continue
            parts = s.split(":")
            if len(parts) == 3:
                out.append((parts[0] or "0.0.0.0", parts[1]))
            elif len(parts) == 2:
                out.append(("0.0.0.0", parts[0]))
            else:
                out.append(("0.0.0.0", s))
    return out


def is_wildcard_bind(bind_ip: str) -> bool:
    return bind_ip.strip().strip("[]") in ("0.0.0.0", "::", "", "*")


def extract_image_tag(image: str) -> Optional[str]:
    """Extract tag from Docker image ref without being fooled by registry host:port."""
    img = image.strip()
    if "@" in img:
        img = img.split("@", 1)[0]
    last_slash = img.rfind("/")
    last_colon = img.rfind(":")
    if last_colon > last_slash:
        return img[last_colon + 1 :]
    return None


def parse_semver_tuple(tag: str) -> Optional[Tuple[int, int, int, int, int]]:
    """Parse tag into (major, minor, patch, stage_rank, pre_num).
    stage_rank: alpha=0, beta=1, rc=2, final=3 so pre-releases never bypass minimum release checks!
    """
    m = re.search(r"(\d+)\.(\d+)\.(\d+)(?:[-.]?(alpha|beta|rc)\.?(\d+)?)?", tag.lower())
    if not m:
        return None
    stage_map = {"alpha": 0, "beta": 1, "rc": 2, None: 3}
    stage = stage_map[m.group(4)]
    pre_num = int(m.group(5)) if m.group(5) else 0
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)), stage, pre_num)


def audit_container_escape(svc: str, cfg: Dict[str, Any], file_label: str, prefix: str, ref_url: str) -> List[Finding]:
    """Shared container-escape & host-namespace hardening checks across all Compose services."""
    out: List[Finding] = []
    priv = cfg.get("privileged")
    if priv is True or str(priv).lower() == "true":
        out.append(Finding(
            rule_id=f"{prefix}-ESC-01", severity="critical",
            title="Privileged container enabled",
            message=f"Service '{svc}' runs in privileged mode, enabling direct host breakout.",
            file=file_label, service=svc, key="privileged",
            remediation="Remove privileged: true and drop unnecessary capabilities.",
            references=[ref_url],
        ))
    if str(cfg.get("network_mode", "")).lower() == "host" or str(cfg.get("pid", "")).lower() == "host":
        out.append(Finding(
            rule_id=f"{prefix}-ESC-02", severity="high",
            title="Host network or PID namespace shared",
            message=f"Service '{svc}' shares host network/PID namespace, bypassing container isolation.",
            file=file_label, service=svc, key="network_mode/pid",
            remediation="Remove network_mode: host and pid: host; use bridge networks.",
            references=[ref_url],
        ))
    caps = {str(c).upper() for c in (cfg.get("cap_add") or [])}
    bad_caps = sorted(caps & DANGEROUS_CAPS)
    if bad_caps:
        out.append(Finding(
            rule_id=f"{prefix}-ESC-03", severity="high",
            title=f"Dangerous Linux capabilities added ({', '.join(bad_caps)})",
            message=f"Service '{svc}' grants elevated capabilities {bad_caps}.",
            file=file_label, service=svc, key="cap_add",
            remediation="Remove SYS_ADMIN/ALL capabilities and use least-privilege defaults.",
            references=[ref_url],
        ))
    for vol in cfg.get("volumes") or []:
        vs = f"{vol.get('source', '')}:{vol.get('target', '')}" if isinstance(vol, dict) else str(vol)
        if "docker.sock" in vs:
            out.append(Finding(
                rule_id=f"{prefix}-ESC-04", severity="high",
                title="Docker socket mounted into container",
                message=f"Service '{svc}' mounts docker.sock (even :ro permits Docker API calls over the Unix socket).",
                file=file_label, service=svc, key="volumes",
                remediation="Avoid direct docker.sock mounts or mediate via a restricted socket proxy.",
                references=[ref_url],
            ))
    return out


def to_sarif(tool_name: str, tool_version: str, findings: List[Finding]) -> Dict[str, Any]:
    rules_map: Dict[str, Dict[str, Any]] = {}
    results = []
    for f in findings:
        if f.rule_id not in rules_map:
            rules_map[f.rule_id] = {
                "id": f.rule_id, "name": f.rule_id,
                "shortDescription": {"text": f.title},
                "help": {"text": f.remediation or f.title},
            }
        results.append({
            "ruleId": f.rule_id,
            "level": SARIF_LEVEL.get(f.severity, "warning"),
            "message": {"text": f.message},
            "locations": [{"physicalLocation": {"artifactLocation": {"uri": f.file}}}],
            "properties": {"severity": f.severity, "service": f.service, "key": f.key, "references": f.references},
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": tool_version, "rules": list(rules_map.values())}},
            "results": results,
        }],
    }


def format_markdown(tool_name: str, findings: List[Finding]) -> str:
    if not findings:
        return f"# {tool_name} Report\n\nNo security findings detected.\n"
    lines = [f"# {tool_name} Report", "", f"Total findings: **{len(findings)}**", ""]
    lines.append("| Severity | Rule | Service | Key | Title |")
    lines.append("|---|---|---|---|---|")
    for f in findings:
        lines.append(f"| {f.severity.upper()} | `{f.rule_id}` | `{f.service or '-'}` | `{f.key or '-'}` | {f.title} |")
    return "\n".join(lines) + "\n"


def run_cli(tool_name: str, audit_fn: Callable[[Optional[pathlib.Path], Optional[pathlib.Path]], List[Finding]], argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=f"{tool_name} — offline .env & Docker Compose security auditor")
    parser.add_argument("--env", type=pathlib.Path, default=None)
    parser.add_argument("--compose", type=pathlib.Path, default=None)
    parser.add_argument("--format", choices=["json", "sarif", "md"], default="json")
    parser.add_argument("--fail-on", choices=["critical", "high", "medium", "low", "none"], default="high")
    args = parser.parse_args(argv)
    findings = audit_fn(args.env, args.compose)
    if args.format == "sarif":
        print(json.dumps(to_sarif(tool_name, "2.0.0", findings), indent=2))
    elif args.format == "md":
        print(format_markdown(tool_name, findings))
    else:
        print(json.dumps({"tool": tool_name, "count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    if args.fail_on == "none":
        return 0
    threshold = SEVERITY_RANK[args.fail_on]
    return 1 if any(SEVERITY_RANK.get(f.severity, 0) >= threshold for f in findings) else 0
