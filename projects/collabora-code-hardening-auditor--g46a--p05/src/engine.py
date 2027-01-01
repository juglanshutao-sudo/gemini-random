"""Hardened V2 offline security config audit engine with SARIF 2.1.0, long-syntax ports & pre-release semver."""
from __future__ import annotations

import ipaddress
import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

SEVERITY_ORDER = {"INFO": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
SEVERITY_SCORE = {"INFO": "1.0", "LOW": "3.0", "MEDIUM": "5.0", "HIGH": "7.5", "CRITICAL": "9.0"}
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
    "misp", "wazuh", "ninja", "mautic", "xwiki", "odoo", "drupal", "discourse",
    "redis", "secretpassword", "short", "base64:short",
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
    privileged: bool = False
    privileged_line: int = 1


def rel_path(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.name


def _strip_matching_quotes(s: str) -> str:
    s = s.strip()
    if len(s) >= 2 and ((s[0] == '"' and s[-1] == '"') or (s[0] == "'" and s[-1] == "'")):
        return s[1:-1]
    return s


def _strip_inline_comment(val: str) -> str:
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
    return _strip_matching_quotes("".join(out).strip())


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


def parse_ini_sections(path: Path) -> Dict[str, Dict[str, Tuple[str, int]]]:
    """Parse INI-style config preserving [section] scopes (lowercased section and key names)."""
    sections: Dict[str, Dict[str, Tuple[str, int]]] = {"": {}}
    cur_sec = ""
    for ln, raw in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith(("#", ";")):
            continue
        if line.startswith("[") and "]" in line:
            cur_sec = line[1 : line.index("]")].strip().lower()
            sections.setdefault(cur_sec, {})
            continue
        if "=" in line:
            k, v = line.split("=", 1)
            val = _strip_inline_comment(v)
            if ";" in val and not (val.startswith(("\"", "'")) and val.endswith(("\"", "'"))):
                val = val.split(";", 1)[0].strip()
            sections.setdefault(cur_sec, {})[k.strip().lower()] = (val, ln)
    return sections


def parse_compose_services(path: Path) -> List[ServiceSpec]:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    services: List[ServiceSpec] = []
    in_services = False
    cur: Optional[ServiceSpec] = None
    section: Optional[str] = None
    svc_indent = -1
    pending_port: Optional[Dict[str, str | int]] = None

    def _flush_port() -> None:
        nonlocal pending_port
        if pending_port and cur is not None:
            host = str(pending_port.get("host_ip") or "0.0.0.0").strip()
            if ":" in host and not host.startswith("["):
                host = f"[{host}]"
            pub = str(pending_port.get("published") or pending_port.get("target") or "0")
            tgt = str(pending_port.get("target") or pending_port.get("published") or "0")
            cur.ports.append((f"{host}:{pub}:{tgt}", int(pending_port["line"])))
        pending_port = None

    for ln, raw in enumerate(lines, 1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        raw_exp = raw.expandtabs(2)
        indent = len(raw_exp) - len(raw_exp.lstrip(" "))
        clean_header = _strip_inline_comment(stripped)
        if indent == 0:
            _flush_port()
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
            _flush_port()
            svc_indent = indent
            cur = ServiceSpec(name=clean_header[:-1].strip())
            services.append(cur)
            section = None
            continue
        if cur is None or indent <= svc_indent:
            continue
        if clean_header.startswith("privileged:"):
            _flush_port()
            val = _strip_inline_comment(raw.split(":", 1)[1]).strip().lower()
            if val in ("true", "1", "yes", "on"):
                cur.privileged = True
                cur.privileged_line = ln
            section = None
        elif clean_header.startswith("image:"):
            _flush_port()
            cur.image = _strip_inline_comment(raw.split(":", 1)[1])
            cur.image_line = ln
            section = None
        elif clean_header == "ports:":
            _flush_port()
            section = "ports"
        elif clean_header == "environment:":
            _flush_port()
            section = "environment"
        elif clean_header.endswith(":") and not stripped.startswith("-"):
            _flush_port()
            section = None
        elif section == "ports":
            if stripped.startswith("-"):
                _flush_port()
                rest = stripped[1:].strip()
                if any(rest.startswith(k) for k in ("target:", "published:", "host_ip:", "protocol:", "mode:")):
                    pending_port = {"line": ln}
                    k, v = rest.split(":", 1)
                    pending_port[k.strip()] = _strip_inline_comment(v)
                else:
                    cur.ports.append((_strip_inline_comment(rest), ln))
            elif pending_port is not None and ":" in stripped:
                k, v = stripped.split(":", 1)
                k = k.strip()
                if k in ("target", "published", "host_ip", "protocol", "mode"):
                    pending_port[k] = _strip_inline_comment(v)
        elif section == "environment":
            if stripped.startswith("-"):
                item = _strip_inline_comment(stripped[1:].strip())
                if "=" in item:
                    k, v = item.split("=", 1)
                    cur.env[_strip_matching_quotes(k.strip())] = (_strip_matching_quotes(v.strip()), ln)
            elif ":" in stripped:
                k, v = stripped.split(":", 1)
                cur.env[_strip_matching_quotes(k.strip())] = (_strip_inline_comment(v), ln)
    _flush_port()
    return services


def parse_image_ref(image: str) -> Tuple[str, str]:
    digest = ""
    clean = image.strip()
    if "@" in clean:
        clean, digest = clean.split("@", 1)
    last_slash = clean.rfind("/")
    last_colon = clean.rfind(":")
    tag = clean[last_colon + 1 :] if last_colon > last_slash else ""
    return tag, digest


def is_valid_digest(digest: str) -> bool:
    return bool(re.fullmatch(r"sha256:[0-9a-fA-F]{64}", digest.strip()))


def parse_image_tag(image: str) -> str:
    return parse_image_ref(image)[0]


def is_mutable_tag(tag: str, digest: str = "") -> bool:
    if is_valid_digest(digest):
        return False
    t = tag.strip().lower()
    if t in ("", "latest", "stable", "edge", "alpine", "apache", "fpm"):
        return True
    return not bool(re.search(r"\d+\.\d+\.\d+", t))


def parse_semver(tag: str) -> Optional[Tuple[Tuple[int, int, int], bool]]:
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?(?:[-.](rc|beta|alpha|dev|pre)[\w.-]*)?", tag, re.I)
    if not m:
        return None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)), bool(m.group(4))


def is_version_below(tag: str, min_ver: Tuple[int, int, int]) -> bool:
    pv = parse_semver(tag)
    if not pv:
        return False
    ver, is_pre = pv
    return ver < min_ver or (ver == min_ver and is_pre)


def is_weak_secret(val: str) -> bool:
    low = val.strip().lower()
    if low in WEAK_SECRETS:
        return True
    if low.startswith("base64:"):
        low = low[7:]
    if len(low) < 12 or len(set(low)) < 4:
        return True
    if low.isdigit() or any(tok in low for tok in ("changeme", "password", "secret")):
        return True
    return False


def parse_port_target(port_spec: str) -> Optional[int]:
    """Extract exact container target port integer from a Docker Compose port spec."""
    spec = _strip_matching_quotes(port_spec).strip()
    if "/" in spec:
        spec = spec.split("/", 1)[0]
    if spec.startswith("["):
        end = spec.find("]")
        if end != -1:
            spec = spec[end + 1 :].lstrip(":")
    parts = spec.split(":")
    target = parts[-1].strip()
    if "-" in target:
        target = target.split("-", 1)[0].strip()
    return int(target) if target.isdigit() else None


def is_public_bind(port_spec: str) -> bool:
    spec = _strip_matching_quotes(port_spec).strip()
    if spec.lower().startswith("localhost:"):
        return False
    if spec.startswith("["):
        end = spec.find("]")
        if end != -1:
            host = spec[1:end]
            try:
                return not ipaddress.ip_address(host).is_loopback
            except ValueError:
                return True
    parts = spec.split(":")
    if len(parts) >= 3:
        host = parts[0].strip()
        try:
            return not ipaddress.ip_address(host).is_loopback
        except ValueError:
            return host.lower() != "localhost"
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
                "defaultConfiguration": {"level": SARIF_LEVEL.get(f.severity, "warning")},
                "help": {"text": f.remediation},
                "properties": {
                    "security-severity": SEVERITY_SCORE.get(f.severity, "5.0"),
                    "severity-label": f.severity,
                },
            }
            if f.cve:
                rule_obj["properties"]["cve"] = f.cve
            rules_list.append(rule_obj)
        results.append({
            "ruleId": f.rule_id,
            "ruleIndex": rules_map[f.rule_id],
            "level": SARIF_LEVEL.get(f.severity, "warning"),
            "message": {"text": f"{f.message} Remediation: {f.remediation}"},
            "partialFingerprints": {"primaryLocationLineHash": f"{f.rule_id}:{f.file}:{f.line}"},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": f.file.replace("\\", "/")},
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
                    "version": "2.0.0",
                    "rules": rules_list,
                }
            },
            "results": results,
        }],
    }
