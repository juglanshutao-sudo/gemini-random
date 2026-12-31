"""Hardened offline security config audit engine with SARIF 2.1.0 output."""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

SEVERITY_ORDER = {"INFO": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
SARIF_LEVEL = {
    "INFO": "note",
    "LOW": "note",
    "MEDIUM": "warning",
    "HIGH": "error",
    "CRITICAL": "error",
}
WEAK_SECRETS = {
    "", "changeme", "change_me", "password", "pass", "secret", "admin", "root",
    "default", "test", "example", "123456", "12345678", "qwerty", "prestashop",
    "misp", "wazuh", "ninja", "mautic", "secretpassword", "short", "base64:short",
}


@dataclass
class Finding:
    rule_id: str
    severity: str
    title: str
    message: str
    file: str
    line: int
    remediation: str
    cve: Optional[str] = None


@dataclass
class ServiceSpec:
    name: str
    image: str = ""
    image_line: int = 1
    ports: List[Tuple[str, int]] = field(default_factory=list)
    env: Dict[str, Tuple[str, int]] = field(default_factory=dict)


def _strip_inline_comment(val: str) -> str:
    """Strip unquoted YAML/dotenv inline comments cleanly."""
    in_single = False
    in_double = False
    out = []
    for i, ch in enumerate(val):
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            if i == 0 or val[i - 1].isspace():
                break
        out.append(ch)
    return "".join(out).strip().strip('"').strip("'")


def collect_config_files(target_dir: Path) -> Tuple[List[Path], List[Path]]:
    compose_files: List[Path] = []
    env_files: List[Path] = []
    for p in sorted(target_dir.rglob("*")):
        if not p.is_file():
            continue
        name = p.name.lower()
        if "compose" in name and name.endswith((".yml", ".yaml")):
            compose_files.append(p)
        elif name == ".env" or name.endswith(".env") or name.startswith(".env."):
            env_files.append(p)
    return compose_files, env_files


def parse_env_file(path: Path) -> Dict[str, Tuple[str, int]]:
    env: Dict[str, Tuple[str, int]] = {}
    for ln, raw in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        k, v = line.split("=", 1)
        env[k.strip()] = (_strip_inline_comment(v), ln)
    return env


def parse_compose_services(path: Path) -> List[ServiceSpec]:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    services: List[ServiceSpec] = []
    in_services = False
    cur: Optional[ServiceSpec] = None
    section: Optional[str] = None
    svc_indent = -1

    for ln, raw in enumerate(lines, 1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        clean_header = _strip_inline_comment(stripped)
        if indent == 0:
            if clean_header == "services:":
                in_services = True
                cur = None
                section = None
                svc_indent = -1
            else:
                in_services = False
                cur = None
                section = None
            continue
        if not in_services:
            continue
        if (svc_indent == -1 or indent == svc_indent) and clean_header.endswith(":"):
            svc_indent = indent
            cur = ServiceSpec(name=clean_header[:-1].strip())
            services.append(cur)
            section = None
            continue
        if cur is None:
            continue
        if indent <= svc_indent:
            continue
        if clean_header.startswith("image:"):
            cur.image = _strip_inline_comment(raw.split(":", 1)[1])
            cur.image_line = ln
            section = None
        elif clean_header == "ports:":
            section = "ports"
        elif clean_header == "environment:":
            section = "environment"
        elif clean_header.endswith(":") and not stripped.startswith("-"):
            section = None
        elif section == "ports" and stripped.startswith("-"):
            port_val = _strip_inline_comment(stripped[1:].strip())
            cur.ports.append((port_val, ln))
        elif section == "environment":
            if stripped.startswith("-"):
                item = _strip_inline_comment(stripped[1:].strip())
                if "=" in item:
                    k, v = item.split("=", 1)
                    cur.env[k.strip()] = (v.strip(), ln)
            elif ":" in stripped:
                k, v = stripped.split(":", 1)
                cur.env[k.strip()] = (_strip_inline_comment(v), ln)
    return services


def parse_image_tag(image: str) -> str:
    clean = image.split("@", 1)[0].strip()
    last_slash = clean.rfind("/")
    last_colon = clean.rfind(":")
    if last_colon > last_slash:
        return clean[last_colon + 1 :]
    return ""


def is_version_below(tag: str, min_ver: Tuple[int, int, int]) -> bool:
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?", tag)
    if not m:
        return False
    ver = (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0))
    return ver < min_ver


def is_weak_secret(val: str) -> bool:
    low = val.strip().lower()
    if low in WEAK_SECRETS:
        return True
    if low.startswith("base64:"):
        low = low[7:]
    return len(low) < 12


def is_public_bind(port_spec: str) -> bool:
    spec = port_spec.strip().strip('"').strip("'")
    if spec.startswith(("127.0.0.1:", "localhost:", "[::1]:")):
        return False
    return True


def should_fail(findings: List[Finding], threshold: str) -> bool:
    if threshold == "NONE":
        return False
    min_level = SEVERITY_ORDER[threshold]
    return any(SEVERITY_ORDER.get(f.severity, 0) >= min_level for f in findings)


def findings_to_json(findings: List[Finding]) -> str:
    return json.dumps([asdict(f) for f in findings], indent=2)


def to_sarif(tool_name: str, findings: List[Finding]) -> Dict:
    rules_map: Dict[str, int] = {}
    rules_list: List[Dict] = []
    results: List[Dict] = []
    for f in findings:
        if f.rule_id not in rules_map:
            rules_map[f.rule_id] = len(rules_list)
            rule_obj = {
                "id": f.rule_id,
                "name": f.rule_id,
                "shortDescription": {"text": f.title},
                "help": {"text": f.remediation},
                "properties": {"security-severity": f.severity},
            }
            if f.cve:
                rule_obj["properties"]["cve"] = f.cve
            rules_list.append(rule_obj)
        results.append({
            "ruleId": f.rule_id,
            "ruleIndex": rules_map[f.rule_id],
            "level": SARIF_LEVEL.get(f.severity, "warning"),
            "message": {"text": f"{f.message} Remediation: {f.remediation}"},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": f.file},
                    "region": {"startLine": max(1, int(f.line))},
                }
            }],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {
                "driver": {
                    "name": tool_name,
                    "version": "1.0.0",
                    "rules": rules_list,
                }
            },
            "results": results,
        }],
    }
