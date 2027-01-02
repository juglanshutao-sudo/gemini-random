"""Shared offline config parser, semver engine, line-aware YAML loader, and SARIF 2.1.0 reporter (V2)."""
from __future__ import annotations
from dataclasses import dataclass, asdict
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import yaml

SEV_ORDER = {"low": 1, "medium": 2, "high": 3, "critical": 4}
SARIF_LEVEL = {"low": "note", "medium": "warning", "high": "error", "critical": "error"}
WEAK_SECRETS = {
    "", "changeme", "change_me", "secret", "password", "admin", "123456",
    "12345678", "test", "example", "default", "insecure", "dev", "mysecret",
    "replace_me", "supersecret", "seafile", "authelia", "tandoor", "owncloud", "dbhub",
}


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

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def extract_image_tag(image: str) -> Optional[str]:
    """Safely extract tag from [registry:port/]repo[:tag][@sha256:digest].
    Returns None if digest-only or untagged.
    """
    ref = image.strip().strip('"').strip("'")
    if not ref:
        return None
    # Strip @digest first so ':' in @sha256:... never confuses tag parsing
    ref_no_digest = ref.split("@", 1)[0]
    last_seg = ref_no_digest.rsplit("/", 1)[-1]
    if ":" not in last_seg:
        return None
    return last_seg.split(":", 1)[1].strip().lower()


def parse_semver(tag: str) -> Optional[Tuple[int, int, int, str]]:
    t = tag.strip()
    m = re.search(r"v?(\d+)\.(\d+)(?:\.(\d+))?([a-zA-Z0-9._-]*)?", t)
    if not m:
        return None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0), (m.group(4) or "").lower())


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
    # Reject purely sequential / repeating numeric or alpha patterns
    if (min_len >= 24 and low.isdigit()) or re.fullmatch(r"(0123456789|1234567890|abcdef0123456789)+", low):
        return True
    return False


def parse_env_file(path: Path) -> Dict[str, Tuple[str, int]]:
    out: Dict[str, Tuple[str, int]] = {}
    if not path.is_file():
        return out
    for lineno, raw in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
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
        if v and v[0] in ("'", '"'):
            q = v[0]
            end = v.find(q, 1)
            if end != -1:
                v = v[1:end]
        else:
            if "#" in v:
                v = v.split("#", 1)[0].strip()
        out[k] = (v, lineno)
    return out


def load_yaml_with_lines(path: Path) -> Tuple[Dict[str, Any], Dict[str, int]]:
    """Load YAML and collect exact 1-based start lines for dotted key paths."""
    if not path.is_file():
        return {}, {}
    text = path.read_text(encoding="utf-8", errors="replace")
    line_map: Dict[str, int] = {}
    try:
        root = yaml.compose(text)
    except Exception:
        return {}, {}

    def _walk(node: Any, prefix: str = ""):
        if isinstance(node, yaml.MappingNode):
            for k_node, v_node in node.value:
                k = str(k_node.value)
                full = f"{prefix}.{k}" if prefix else k
                line_map.setdefault(full, k_node.start_mark.line + 1)
                _walk(v_node, full)

    if root is not None:
        _walk(root)
    try:
        data = yaml.safe_load(text) or {}
    except Exception:
        return {}, line_map
    return (data if isinstance(data, dict) else {}), line_map


def extract_compose_services(path: Path) -> Tuple[Dict[str, Any], Dict[str, int]]:
    data, lmap = load_yaml_with_lines(path)
    services = data.get("services") or {}
    svc_lines = {}
    for k, v in lmap.items():
        if k.startswith("services."):
            svc_lines[k[len("services."):]] = v
    return (services if isinstance(services, dict) else {}), svc_lines


def compose_files_in(target: Path) -> List[Path]:
    names = [
        "docker-compose.yml", "docker-compose.yaml",
        "compose.yml", "compose.yaml",
        "docker-compose.override.yml", "docker-compose.override.yaml",
        "compose.override.yml", "compose.override.yaml",
    ]
    return [target / n for n in names if (target / n).is_file()]


def extract_service_env(svc: Dict[str, Any], base_dir: Path) -> Dict[str, str]:
    merged: Dict[str, str] = {}
    ef = svc.get("env_file")
    if isinstance(ef, str):
        ef = [ef]
    if isinstance(ef, list):
        for item in ef:
            p = item.get("path") if isinstance(item, dict) else item
            if isinstance(p, str):
                for k, (v, _) in parse_env_file(base_dir / p).items():
                    merged[k] = v
    env = svc.get("environment")
    if isinstance(env, dict):
        for k, v in env.items():
            merged[str(k)] = "" if v is None else str(v)
    elif isinstance(env, list):
        for item in env:
            if isinstance(item, str) and "=" in item:
                k, v = item.split("=", 1)
                merged[k.strip()] = v.strip()
    return merged


def resolve_var(val: str, env_map: Dict[str, str]) -> str:
    def _sub(m: re.Match) -> str:
        name = m.group(1)
        default = m.group(2)
        if name in env_map and env_map[name] != "":
            return env_map[name]
        return default if default is not None else m.group(0)
    return re.sub(r"\$\{([A-Za-z0-9_]+)(?::?-([^}]*))?\}", _sub, val)


def is_port_public(port_entry: Any, env_map: Optional[Dict[str, str]] = None) -> bool:
    em = env_map or {}
    if isinstance(port_entry, dict):
        ip = resolve_var(str(port_entry.get("host_ip", "")).strip(), em)
        return ip in ("", "0.0.0.0", "::", "[::]")
    s = resolve_var(str(port_entry).strip().strip('"').strip("'"), em)
    if s.startswith("127.0.0.1:") or s.startswith("[::1]:") or s.startswith("localhost:"):
        return False
    if s.startswith("0.0.0.0:") or s.startswith("[::]:") or s.startswith(":::"):
        return True
    return True


def to_sarif(tool_name: str, findings: List[Finding]) -> Dict[str, Any]:
    rules_seen = {}
    results = []
    for f in findings:
        if f.rule_id not in rules_seen:
            rules_seen[f.rule_id] = {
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
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": f.file},
                    "region": {"startLine": max(1, f.line)},
                }
            }],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "2.0.0", "rules": list(rules_seen.values())}},
            "results": results,
        }],
    }


def should_fail(findings: List[Finding], fail_on: Optional[str]) -> bool:
    if not fail_on:
        return False
    thresh = SEV_ORDER.get(fail_on.lower(), 99)
    return any(SEV_ORDER.get(f.severity, 0) >= thresh for f in findings)
