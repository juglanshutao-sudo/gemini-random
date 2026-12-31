from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import json
import re
import yaml

SEVERITY_RANK = {"critical": 4, "high": 3, "medium": 2, "low": 1, "info": 0}
TRUTHY = {"true", "1", "yes", "on", "y"}
FALSY = {"false", "0", "no", "off", "n"}

WEAK_SECRETS = {
    "", "changeme", "secret", "password", "admin", "root", "test", "example",
    "123456", "12345678", "default", "mysecret", "supersecret", "devsecret",
    "blueprints", "openclaw", "calibre", "ntfy", "apprise",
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

    def to_dict(self) -> dict:
        return asdict(self)


def is_truthy(val: Optional[str]) -> bool:
    return str(val or "").strip().lower() in TRUTHY


def is_falsy(val: Optional[str]) -> bool:
    return str(val or "").strip().lower() in FALSY


def parse_semver(tag: str) -> Optional[Tuple[int, int, int, str]]:
    if not tag:
        return None
    cleaned = tag.strip().lower().lstrip("v")
    m = re.match(r"^(\d+)\.(\d+)(?:\.(\d+))?(.*)$", cleaned)
    if not m:
        return None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0), m.group(4) or "")


def _is_prerelease(suffix: str) -> bool:
    low = suffix.lower()
    if not low:
        return False
    # LinuxServer build suffixes like -ls123 are post-release builds, not pre-releases
    if re.match(r"^-ls\d+", low):
        return False
    return bool(re.search(r"(alpha|beta|rc|dev|pre|nightly|snapshot)", low))


def semver_lt(sv: Tuple[int, int, int, str], target: Tuple[int, int, int]) -> bool:
    base = (sv[0], sv[1], sv[2])
    if base < target:
        return True
    if base == target and _is_prerelease(sv[3]):
        return True
    return False


def semver_lte(sv: Tuple[int, int, int, str], target: Tuple[int, int, int]) -> bool:
    base = (sv[0], sv[1], sv[2])
    if base <= target:
        return True
    return False


def extract_image_tag(image: str) -> Tuple[Optional[str], bool]:
    """Returns (tag_or_None, is_digest_pinned)."""
    if not image:
        return None, False
    is_digest = "@sha256:" in image
    base = image.split("@")[0]
    parts = base.rsplit(":", 1)
    if len(parts) == 2 and "/" not in parts[1]:
        return parts[1].strip(), is_digest
    return None, is_digest


def resolve_var(val: str, env_map: Dict[str, str], _depth: int = 0) -> str:
    if not isinstance(val, str) or _depth > 4:
        return str(val)
    pat = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?:(:[-+?]|[-+?])([^}]*))?\}")

    def repl(m):
        name, op, arg = m.group(1), m.group(2), m.group(3)
        present = name in env_map
        cur = env_map.get(name, "")
        if op in (":-", "-"):
            use_default = (not present) or (op == ":-" and cur == "")
            return resolve_var(arg or "", env_map, _depth + 1) if use_default else cur
        if op in (":+", "+"):
            has_val = present and (op != ":+" or cur != "")
            return resolve_var(arg or "", env_map, _depth + 1) if has_val else ""
        return cur if present else m.group(0)

    out = pat.sub(repl, val)
    return out


def is_weak_secret(val: str, min_len: int = 16) -> bool:
    s = str(val or "").strip()
    low = s.lower()
    if low in WEAK_SECRETS:
        return True
    if re.fullmatch(r"\$\{[A-Za-z0-9_]+\}", s):
        return False
    if len(s) < min_len:
        return True
    if len(set(low)) <= 4:
        return True
    if re.fullmatch(r"(1234567890)+|1234567890\d*|(abcdef)+|(password)+", low):
        return True
    if any(walk in low for walk in ("qwertyuiop", "asdfghjkl", "zxcvbnm", "0123456789")):
        return True
    # Repeated short word (e.g. passwordpasswordpassword)
    half = len(low) // 2
    if half >= 4 and low[:half] == low[half : 2 * half]:
        return True
    return False


def _strip_inline_comment(val: str) -> str:
    in_s = False
    in_d = False
    for i, ch in enumerate(val):
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif ch == "#" and not in_s and not in_d and (i == 0 or val[i - 1].isspace()):
            return val[:i].strip()
    return val.strip()


def parse_env_file(path: Path) -> Tuple[Dict[str, str], Dict[str, int]]:
    env: Dict[str, str] = {}
    lines: Dict[str, int] = {}
    if not path.exists():
        return env, lines
    for idx, raw in enumerate(path.read_text(encoding="utf-8", errors="ignore").splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        k, v = line.split("=", 1)
        k = k.strip()
        v = _strip_inline_comment(v)
        if len(v) >= 2 and ((v[0] == v[-1] == '"') or (v[0] == v[-1] == "'")):
            v = v[1:-1]
        env[k] = v
        lines[k] = idx
    return env, lines


def find_compose_files(target: Path) -> List[Path]:
    if target.is_file():
        return [target]
    out = []
    for name in ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"):
        p = target / name
        if p.exists():
            out.append(p)
    return out


def extract_compose_services(path: Path) -> Tuple[Dict[str, dict], Dict[str, int]]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    data = yaml.safe_load(text) or {}
    svcs = data.get("services") if isinstance(data, dict) else {}
    if not isinstance(svcs, dict):
        svcs = {}
    lmap: Dict[str, int] = {}
    try:
        root = yaml.compose(text)
        if isinstance(root, yaml.MappingNode):
            for k_node, v_node in root.value:
                if k_node.value == "services" and isinstance(v_node, yaml.MappingNode):
                    for sk, sv in v_node.value:
                        sname = str(sk.value)
                        lmap[sname] = sk.start_mark.line + 1
                        if isinstance(sv, yaml.MappingNode):
                            for fk, fv in sv.value:
                                fkey = str(fk.value)
                                lmap[f"{sname}.{fkey}"] = fk.start_mark.line + 1
                                if fkey == "environment":
                                    if isinstance(fv, yaml.MappingNode):
                                        for ek, _ in fv.value:
                                            lmap[f"{sname}.env.{ek.value}"] = ek.start_mark.line + 1
                                    elif isinstance(fv, yaml.SequenceNode):
                                        for item in fv.value:
                                            s_val = str(item.value)
                                            ekey = s_val.split("=", 1)[0].strip()
                                            lmap[f"{sname}.env.{ekey}"] = item.start_mark.line + 1
                                elif fkey == "ports" and isinstance(fv, yaml.SequenceNode):
                                    for idx, item in enumerate(fv.value):
                                        lmap[f"{sname}.port.{idx}"] = item.start_mark.line + 1
                                elif fkey == "volumes" and isinstance(fv, yaml.SequenceNode):
                                    for idx, item in enumerate(fv.value):
                                        lmap[f"{sname}.vol.{idx}"] = item.start_mark.line + 1
    except Exception:
        pass
    return svcs, lmap


def extract_yaml_key_lines(path: Path) -> Dict[str, int]:
    lmap: Dict[str, int] = {}
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
        root = yaml.compose(text)
        if isinstance(root, yaml.MappingNode):
            for k_node, _ in root.value:
                lmap[str(k_node.value)] = k_node.start_mark.line + 1
    except Exception:
        pass
    return lmap


def extract_service_env(svc: dict, env_map: Dict[str, str], base_dir: Optional[Path] = None) -> Dict[str, str]:
    merged: Dict[str, str] = {}
    # 1. Load env_file entries declared on the service
    ef = svc.get("env_file")
    if ef and base_dir is not None:
        ef_list = ef if isinstance(ef, list) else [ef]
        for entry in ef_list:
            rel = entry.get("path") if isinstance(entry, dict) else str(entry)
            if rel:
                p = (base_dir / rel).resolve()
                e_data, _ = parse_env_file(p)
                merged.update(e_data)
    # 2. Load inline environment overrides
    raw = svc.get("environment")
    if isinstance(raw, dict):
        for k, v in raw.items():
            if v is None:
                merged[str(k)] = env_map.get(str(k), "")
            else:
                merged[str(k)] = resolve_var(str(v), env_map)
    elif isinstance(raw, list):
        for item in raw:
            s = str(item)
            if "=" in s:
                k, v = s.split("=", 1)
                merged[k.strip()] = resolve_var(v.strip(), env_map)
            else:
                k = s.strip()
                if k:
                    merged[k] = env_map.get(k, "")
    return merged


def has_host_network(svc: dict) -> bool:
    return str(svc.get("network_mode", "")).strip().lower() == "host"


def parse_port_entry(port_entry, env_map: Dict[str, str]) -> Tuple[str, Optional[int], Optional[int], bool]:
    """Returns (host_ip, host_port, container_port, is_public)."""
    if isinstance(port_entry, dict):
        host_ip = resolve_var(str(port_entry.get("host_ip", "") or ""), env_map).strip()
        pub_raw = resolve_var(str(port_entry.get("published", "") or ""), env_map).strip()
        tgt_raw = resolve_var(str(port_entry.get("target", "") or ""), env_map).strip()
        hp = int(pub_raw) if pub_raw.isdigit() else None
        cp = int(tgt_raw) if tgt_raw.isdigit() else None
        is_pub = host_ip not in ("127.0.0.1", "localhost", "::1", "[::1]")
        return host_ip or "0.0.0.0", hp, cp, is_pub

    s = resolve_var(str(port_entry), env_map).strip()
    s_clean = s.split("/")[0]
    # Handle IPv6 bracket notation [::1]:8080:80 or [::]:3306:3306
    host_ip = "0.0.0.0"
    rest = s_clean
    if s_clean.startswith("["):
        end_b = s_clean.find("]")
        if end_b != -1:
            host_ip = s_clean[: end_b + 1]
            rest = s_clean[end_b + 1 :].lstrip(":")
    parts = rest.split(":")
    hp: Optional[int] = None
    cp: Optional[int] = None
    if len(parts) == 3:
        host_ip = parts[0] or "0.0.0.0"
        hp = int(parts[1]) if parts[1].isdigit() else None
        cp = int(parts[2]) if parts[2].isdigit() else None
    elif len(parts) == 2:
        hp = int(parts[0]) if parts[0].isdigit() else None
        cp = int(parts[1]) if parts[1].isdigit() else None
    elif len(parts) == 1 and parts[0].isdigit():
        cp = int(parts[0])
    is_pub = host_ip not in ("127.0.0.1", "localhost", "::1", "[::1]")
    return host_ip, hp, cp, is_pub


def is_port_public(port_entry, env_map: Optional[Dict[str, str]] = None) -> bool:
    _, _, _, is_pub = parse_port_entry(port_entry, env_map or {})
    return is_pub


def to_sarif(tool_name: str, findings: List[Finding]) -> dict:
    level_map = {"critical": "error", "high": "error", "medium": "warning", "low": "note", "info": "note"}
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "2.0.0"}},
            "results": [
                {
                    "ruleId": f.rule_id,
                    "level": level_map.get(f.severity, "warning"),
                    "message": {"text": f"{f.title}: {f.evidence} | Fix: {f.remediation}"},
                    "locations": [{
                        "physicalLocation": {
                            "artifactLocation": {"uri": f.file},
                            "region": {"startLine": max(1, f.line)},
                        }
                    }],
                }
                for f in findings
            ],
        }],
    }


def exit_code_for(findings: List[Finding], fail_on: str) -> int:
    thresh = SEVERITY_RANK.get(fail_on.lower(), 3)
    return 1 if any(SEVERITY_RANK.get(f.severity, 0) >= thresh for f in findings) else 0


def render_report(tool_name: str, findings: List[Finding], fmt: str) -> str:
    if fmt == "json":
        return json.dumps({"tool": tool_name, "count": len(findings), "findings": [f.to_dict() for f in findings]}, indent=2)
    if fmt == "sarif":
        return json.dumps(to_sarif(tool_name, findings), indent=2)
    if not findings:
        return f"[{tool_name}] PASS: 0 security findings."
    lines = [f"[{tool_name}] {len(findings)} finding(s):"]
    for f in findings:
        cve_s = f" ({f.cve})" if f.cve else ""
        lines.append(f"- [{f.severity.upper()}] {f.rule_id}{cve_s} {f.file}:{f.line} — {f.title} | {f.evidence}")
    return "\n".join(lines)
