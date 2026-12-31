"""Shared offline static security auditor engine (SARIF 2.1.0 + line-preserving YAML)."""
from __future__ import annotations
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import yaml

SEVERITY_ORDER = {"low": 1, "medium": 2, "high": 3, "critical": 4}
SARIF_LEVEL = {"low": "note", "medium": "warning", "high": "error", "critical": "error"}
WEAK_SECRETS = {"", "changeme", "secret", "password", "admin", "root", "test", "example", "123456", "default", "replace_me", "your_secret_here"}


@dataclass
class Finding:
    rule_id: str
    severity: str
    title: str
    file: str
    line: int
    evidence: str
    remediation: str
    cve: str = ""


def parse_semver(tag: str) -> Optional[Tuple[int, int, int, str]]:
    m = re.match(r"^v?(\d+)\.(\d+)(?:\.(\d+))?(.*)$", tag.strip())
    if not m:
        return None
    return int(m.group(1)), int(m.group(2)), int(m.group(3) or 0), (m.group(4) or "").lower()


def extract_image_tag(image: str) -> Optional[str]:
    s = image.strip().strip('"').strip("'")
    if "@sha256:" in s:
        s = s.split("@sha256:", 1)[0]
    last_slash = s.rfind("/")
    last_colon = s.rfind(":")
    if last_colon > last_slash:
        return s[last_colon + 1 :].strip()
    return None


def resolve_var(val: str, env_map: Dict[str, Tuple[str, int]]) -> str:
    def _sub(m):
        name, default = m.group(1), m.group(2)
        if name in env_map and env_map[name][0] != "":
            return env_map[name][0]
        return default if default is not None else m.group(0)
    return re.sub(r"\$\{([A-Za-z0-9_]+)(?::?-([^}]*))?\}", _sub, val)


def is_weak_secret(val: str, min_len: int = 16) -> bool:
    s = val.strip().strip('"').strip("'")
    if not s:
        return True
    if s.startswith("${") and s.endswith("}"):
        m = re.match(r"^\$\{[A-Za-z0-9_]+(?::?-([^}]*))\}$", s)
        if m:
            s = m.group(1).strip()
        else:
            return False
    low = s.lower()
    if low in WEAK_SECRETS or len(s) < min_len:
        return True
    if len(set(low)) <= 4:
        return True
    if (min_len >= 24 and low.isdigit()) or re.fullmatch(r"(0123456789|1234567890|abcdef0123456789)+", low):
        return True
    return False


def parse_env_file(path: Path) -> Dict[str, Tuple[str, int]]:
    out: Dict[str, Tuple[str, int]] = {}
    if not path.is_file():
        return out
    for lineno, raw in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k.strip()] = (v.strip().strip('"').strip("'"), lineno)
    return out


def compose_files_in(target: Path) -> List[Path]:
    names = ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml", "docker-compose.override.yml", "compose.override.yml")
    return [target / n for n in names if (target / n).is_file()]


def extract_compose_services(path: Path) -> Tuple[Dict[str, dict], Dict[str, int]]:
    text = path.read_text(encoding="utf-8", errors="replace")
    data = yaml.safe_load(text) or {}
    svcs = data.get("services") if isinstance(data, dict) else {}
    lmap: Dict[str, int] = {}
    try:
        root = yaml.compose(text)
        if isinstance(root, yaml.MappingNode):
            for k_node, v_node in root.value:
                if k_node.value == "services" and isinstance(v_node, yaml.MappingNode):
                    for s_key, s_val in v_node.value:
                        sname = str(s_key.value)
                        lmap[sname] = s_key.start_mark.line + 1
                        if isinstance(s_val, yaml.MappingNode):
                            for fk, fv in s_val.value:
                                lmap[f"{sname}.{fk.value}"] = fk.start_mark.line + 1
    except Exception:
        pass
    return (svcs if isinstance(svcs, dict) else {}), lmap


def extract_service_env(svc: dict, env_map: Dict[str, Tuple[str, int]]) -> Dict[str, str]:
    merged = {k: v for k, (v, _) in env_map.items()}
    env_block = svc.get("environment")
    if isinstance(env_block, dict):
        for k, v in env_block.items():
            merged[str(k)] = resolve_var("" if v is None else str(v), env_map)
    elif isinstance(env_block, list):
        for item in env_block:
            if isinstance(item, str) and "=" in item:
                k, v = item.split("=", 1)
                merged[k.strip()] = resolve_var(v.strip(), env_map)
    return merged


def is_port_public(port_spec, env_map: Dict[str, Tuple[str, int]]) -> bool:
    if isinstance(port_spec, dict):
        host_ip = resolve_var(str(port_spec.get("host_ip", "0.0.0.0")), env_map)
        return host_ip not in ("127.0.0.1", "localhost", "::1")
    s = resolve_var(str(port_spec), env_map).strip()
    if s.startswith("127.0.0.1:") or s.startswith("localhost:") or s.startswith("[::1]:"):
        return False
    return ":" in s


def to_sarif(tool_name: str, findings: List[Finding], version: str = "1.0.0") -> dict:
    rules_by_id = {}
    results = []
    for f in findings:
        if f.rule_id not in rules_by_id:
            rules_by_id[f.rule_id] = {
                "id": f.rule_id,
                "name": f.title,
                "shortDescription": {"text": f.title},
                "help": {"text": f.remediation},
                "properties": {"severity": f.severity, "cve": f.cve},
            }
        results.append({
            "ruleId": f.rule_id,
            "level": SARIF_LEVEL.get(f.severity, "warning"),
            "message": {"text": f"{f.title}: {f.evidence} | Remediation: {f.remediation}"},
            "locations": [{"physicalLocation": {"artifactLocation": {"uri": f.file}, "region": {"startLine": max(1, f.line)}}}],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{"tool": {"driver": {"name": tool_name, "version": version, "rules": list(rules_by_id.values())}}, "results": results}],
    }


def should_fail(findings: List[Finding], fail_on: Optional[str]) -> bool:
    if not fail_on or fail_on == "none":
        return False
    thresh = SEVERITY_ORDER.get(fail_on.lower(), 3)
    return any(SEVERITY_ORDER.get(f.severity, 0) >= thresh for f in findings)
