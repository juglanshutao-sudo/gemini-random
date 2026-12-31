import json
import os
import re
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Tuple

SEVERITY_RANK = {"INFO": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
WEAK_SECRETS = {
    "", "changeme", "secret", "password", "admin", "default", "replace_me",
    "your_secret_key", "supersecret", "123456", "test", "example", "insecure",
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


def strip_inline_comment(val: str) -> str:
    in_s = False
    in_d = False
    for i, ch in enumerate(val):
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif ch == "#" and not in_s and not in_d:
            if i == 0 or val[i - 1].isspace():
                return val[:i].strip()
    return val.strip()


def unquote(val: str) -> str:
    v = strip_inline_comment(val).strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
        return v[1:-1]
    return v


def parse_env_file(path: str) -> Dict[str, Tuple[str, int]]:
    env: Dict[str, Tuple[str, int]] = {}
    if not os.path.isfile(path):
        return env
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for idx, raw in enumerate(f, 1):
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            if line.startswith("export "):
                line = line[7:].strip()
            k, v = line.split("=", 1)
            env[k.strip()] = (unquote(v), idx)
    return env


def resolve_var_ref(val: str, env_map: Dict[str, Tuple[str, int]]) -> str:
    def _sub(m):
        name = m.group(1)
        default = m.group(2)
        if name in env_map and env_map[name][0] != "":
            return env_map[name][0]
        return default if default is not None else m.group(0)
    return re.sub(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}", _sub, val)


def parse_compose_services(path: str) -> Dict[str, dict]:
    services: Dict[str, dict] = {}
    if not os.path.isfile(path):
        return services
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()

    in_services = False
    cur_svc = None
    svc_indent = None
    cur_section = None
    sec_indent = None
    cur_port_obj = None

    def flush_port():
        nonlocal cur_port_obj
        if cur_svc and cur_port_obj:
            services[cur_svc]["ports"].append(cur_port_obj)
            cur_port_obj = None

    for lineno, raw in enumerate(lines, 1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        if indent == 0:
            flush_port()
            in_services = stripped.startswith("services:")
            cur_svc = None
            cur_section = None
            continue
        if not in_services:
            continue
        if svc_indent is None or (indent <= svc_indent and stripped.endswith(":") and not stripped.startswith("-")):
            flush_port()
            svc_indent = indent
            cur_svc = stripped[:-1].strip()
            services[cur_svc] = {
                "image": None, "image_line": lineno,
                "env": {}, "ports": [], "command": [], "command_line": lineno,
            }
            cur_section = None
            continue
        if cur_svc is None:
            continue
        if cur_section and indent <= sec_indent:
            flush_port()
            cur_section = None

        if stripped.startswith("image:"):
            services[cur_svc]["image"] = unquote(stripped.split(":", 1)[1])
            services[cur_svc]["image_line"] = lineno
        elif stripped.startswith("environment:"):
            cur_section = "environment"
            sec_indent = indent
        elif stripped.startswith("ports:"):
            cur_section = "ports"
            sec_indent = indent
        elif stripped.startswith("command:") or stripped.startswith("entrypoint:"):
            rest = strip_inline_comment(stripped.split(":", 1)[1]).strip()
            services[cur_svc]["command_line"] = lineno
            if rest.startswith("[") and rest.endswith("]"):
                parts = [unquote(p) for p in rest[1:-1].split(",") if p.strip()]
                services[cur_svc]["command"].extend(parts)
            elif rest:
                services[cur_svc]["command"].append(unquote(rest))
            else:
                cur_section = "command"
                sec_indent = indent
        elif cur_section == "environment":
            item = stripped[1:].strip() if stripped.startswith("-") else stripped
            if "=" in item:
                k, v = item.split("=", 1)
                services[cur_svc]["env"][k.strip()] = (unquote(v), lineno)
            elif ":" in item:
                k, v = item.split(":", 1)
                services[cur_svc]["env"][k.strip()] = (unquote(v), lineno)
        elif cur_section == "command":
            if stripped.startswith("-"):
                services[cur_svc]["command"].append(unquote(stripped[1:].strip()))
        elif cur_section == "ports":
            if stripped.startswith("-"):
                flush_port()
                item = stripped[1:].strip()
                if ":" in item and not item.startswith(("target:", "published:", "host_ip:", "protocol:", "mode:")):
                    services[cur_svc]["ports"].append({"raw": unquote(item), "line": lineno})
                else:
                    cur_port_obj = {"line": lineno}
                    if ":" in item:
                        k, v = item.split(":", 1)
                        cur_port_obj[k.strip()] = unquote(v)
            elif cur_port_obj is not None and ":" in stripped:
                k, v = stripped.split(":", 1)
                cur_port_obj[k.strip()] = unquote(v)
    flush_port()
    return services


def parse_image_tag(image: str) -> Tuple[str, Optional[Tuple[int, int, int, bool]]]:
    if not image:
        return "", None
    # Strip @sha256:... digest before inspecting tag
    no_digest = image.split("@", 1)[0]
    last_part = no_digest.rsplit("/", 1)[-1]
    if ":" not in last_part:
        return "latest", None
    tag = last_part.split(":", 1)[1].strip()
    m = re.match(r"^v?(\d+)\.(\d+)(?:\.(\d+))?(.*)$", tag)
    if not m:
        return tag, None
    maj, mino = int(m.group(1)), int(m.group(2))
    pat = int(m.group(3)) if m.group(3) is not None else 0
    suffix = m.group(4) or ""
    is_pre = bool(re.search(r"(alpha|beta|rc|pre|dev|nightly)", suffix, re.I))
    return tag, (maj, mino, pat, is_pre)


def semver_lt(ver: Tuple[int, int, int, bool], target: Tuple[int, int, int]) -> bool:
    maj, mino, pat, is_pre = ver
    cur = (maj, mino, pat)
    if cur < target:
        return True
    if cur == target and is_pre:
        return True
    return False


def semver_le(ver: Tuple[int, int, int, bool], target: Tuple[int, int, int]) -> bool:
    maj, mino, pat, _ = ver
    return (maj, mino, pat) <= target


def is_public_port(port_entry: dict) -> Optional[str]:
    if "raw" in port_entry:
        raw = port_entry["raw"]
        if raw.startswith(("127.0.0.1:", "localhost:", "[::1]:")):
            return None
        return raw
    host_ip = port_entry.get("host_ip", "")
    if host_ip in ("127.0.0.1", "localhost", "::1"):
        return None
    pub = port_entry.get("published", "")
    tgt = port_entry.get("target", "")
    return f"{host_ip}:{pub}->{tgt}" if host_ip else f"{pub}->{tgt}"


def is_weak_secret(val: str, min_len: int = 32) -> bool:
    v = val.strip()
    if v.lower() in WEAK_SECRETS:
        return True
    if len(v) < min_len:
        return True
    if len(set(v)) < 8:
        return True
    return False


def to_sarif(tool_name: str, findings: List[Finding]) -> dict:
    lvl = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note", "INFO": "note"}
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "1.0.0"}},
            "results": [{
                "ruleId": f.rule_id,
                "level": lvl.get(f.severity, "warning"),
                "message": {"text": f"{f.title}: {f.message}"},
                "locations": [{
                    "physicalLocation": {
                        "artifactLocation": {"uri": f.file},
                        "region": {"startLine": max(1, f.line)},
                    }
                }],
            } for f in findings],
        }],
    }


def findings_to_json(findings: List[Finding]) -> str:
    return json.dumps([asdict(f) for f in findings], ensure_ascii=False, indent=2)


def should_fail(findings: List[Finding], fail_on: Optional[str]) -> bool:
    if not fail_on:
        return False
    thresh = SEVERITY_RANK.get(fail_on.upper(), 99)
    return any(SEVERITY_RANK.get(f.severity, 0) >= thresh for f in findings)
