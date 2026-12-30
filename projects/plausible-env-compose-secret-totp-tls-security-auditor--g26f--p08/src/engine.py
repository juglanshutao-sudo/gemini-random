"""Shared offline .env & Docker Compose security audit engine with SARIF 2.1.0 output."""
from __future__ import annotations
import argparse
import json
import pathlib
import re
import sys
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
        k = k.strip()
        v = v.strip()
        if (len(v) >= 2) and ((v[0] == v[-1]) and v[0] in ("'", '"')):
            v = v[1:-1]
        else:
            # strip inline comments on unquoted values
            if " #" in v:
                v = v.split(" #", 1)[0].strip()
        env[k] = v
    return env


def is_placeholder_or_weak(val: str, min_len: int = 16) -> bool:
    s = val.strip()
    if not s:
        return True
    if s.startswith("${") and s.endswith("}"):
        return False  # unresolved compose interpolation, not a literal weak secret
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


def extract_service_env(svc_cfg: Dict[str, Any], base_env: Dict[str, str]) -> Dict[str, str]:
    merged = dict(base_env)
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
    # Resolve simple ${VAR} and ${VAR:-default} references from base_env
    resolved: Dict[str, str] = {}
    for k, v in merged.items():
        m = re.fullmatch(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}", v.strip())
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
    """Return list of (bind_ip, host_port_or_spec) for all ports in a compose service."""
    out: List[Tuple[str, str]] = []
    ports = svc_cfg.get("ports") or []
    for p in ports:
        if isinstance(p, dict):
            host_ip = str(p.get("host_ip") or "0.0.0.0")
            pub = str(p.get("published") or p.get("target") or "")
            out.append((host_ip, pub))
        else:
            s = str(p).strip().strip('"').strip("'")
            parts = s.split(":")
            if len(parts) == 3:
                out.append((parts[0] or "0.0.0.0", parts[1]))
            elif len(parts) == 2:
                out.append(("0.0.0.0", parts[0]))
            else:
                out.append(("0.0.0.0", s))
    return out


def parse_semver_tuple(tag: str) -> Optional[Tuple[int, int, int, int]]:
    """Parse tag like v3.33.4 or 4.0.0-beta.471 into (major, minor, patch, beta_num)."""
    m = re.search(r"(\d+)\.(\d+)\.(\d+)(?:[-.]beta\.?(\d+))?", tag)
    if not m:
        return None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4)) if m.group(4) else 999999)


def to_sarif(tool_name: str, tool_version: str, findings: List[Finding]) -> Dict[str, Any]:
    rules_map: Dict[str, Dict[str, Any]] = {}
    results = []
    for f in findings:
        if f.rule_id not in rules_map:
            rules_map[f.rule_id] = {
                "id": f.rule_id,
                "name": f.rule_id,
                "shortDescription": {"text": f.title},
                "help": {"text": f.remediation or f.title},
            }
        results.append({
            "ruleId": f.rule_id,
            "level": SARIF_LEVEL.get(f.severity, "warning"),
            "message": {"text": f.message},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": f.file},
                }
            }],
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
    parser.add_argument("--env", type=pathlib.Path, default=None, help="Path to .env file")
    parser.add_argument("--compose", type=pathlib.Path, default=None, help="Path to docker-compose.yml")
    parser.add_argument("--format", choices=["json", "sarif", "md"], default="json")
    parser.add_argument("--fail-on", choices=["critical", "high", "medium", "low", "none"], default="high")
    args = parser.parse_args(argv)

    findings = audit_fn(args.env, args.compose)
    if args.format == "sarif":
        print(json.dumps(to_sarif(tool_name, "1.0.0", findings), indent=2))
    elif args.format == "md":
        print(format_markdown(tool_name, findings))
    else:
        print(json.dumps({"tool": tool_name, "count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))

    if args.fail_on == "none":
        return 0
    threshold = SEVERITY_RANK[args.fail_on]
    return 1 if any(SEVERITY_RANK.get(f.severity, 0) >= threshold for f in findings) else 0
