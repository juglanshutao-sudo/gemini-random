import base64
import ipaddress
import json
import math
import os
import re
from collections import Counter
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Tuple

SEVERITY_RANK = {"INFO": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
WEAK_SECRETS = {
    "", "changeme", "secret", "password", "admin", "default", "replace_me",
    "your_secret_key", "supersecret", "123456", "test", "example", "insecure",
}
SIDECAR_IMAGES = ("mariadb", "mysql", "postgres", "redis", "memcached", "valkey", "nginx", "caddy", "traefik", "haproxy")
COMPOSE_CANDIDATES = ("compose.yaml", "compose.yml", "docker-compose.yaml", "docker-compose.yml")


@dataclass
class Finding:
    rule_id: str
    severity: str
    title: str
    message: str
    file: str
    line: int
    remediation: str


def find_compose_file(target_dir: str) -> Optional[str]:
    for name in COMPOSE_CANDIDATES:
        if os.path.isfile(os.path.join(target_dir, name)):
            return name
    return None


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


def parse_env_file(path: str, label: str = ".env") -> Dict[str, Tuple[str, str, int]]:
    env: Dict[str, Tuple[str, str, int]] = {}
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
            env[k.strip()] = (unquote(v), label, idx)
    return env


def resolve_var_ref(val: str, env_map: Dict[str, Tuple[str, str, int]], max_hops: int = 6) -> str:
    cur = val
    for _ in range(max_hops):
        def _sub(m):
            name = m.group(1)
            op = m.group(2)
            arg = m.group(3)
            present = name in env_map
            raw = env_map[name][0] if present else ""
            if op in (":+", "+"):
                if (op == ":+" and raw != "") or (op == "+" and present):
                    return arg or ""
                return ""
            if op in (":?", "?"):
                if (op == ":?" and raw != "") or (op == "?" and present):
                    return raw
                return m.group(0)
            if present and raw != "":
                return raw
            if op in (":-", "-") and arg is not None:
                return arg
            return m.group(0)
        nxt = re.sub(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?:(:-|:-|\+|:?\+|:\?|\?|-)([^}]*))?\}", _sub, cur)
        if nxt == cur:
            break
        cur = nxt
    return cur


def has_valid_secret_file(svc_env: Dict[str, Tuple[str, str, int]], key: str) -> bool:
    """Return True only if <key> resolves to a plausible non-empty secret file path (not ${...} or /dev/null)."""
    raw = svc_env.get(key, ("", "", 0))[0]
    if not raw:
        return False
    val = resolve_var_ref(raw, svc_env).strip()
    if not val or re.search(r"\$\{[^}]+\}", val):
        return False
    if val in ("/dev/null", "/dev/zero", "none", "null", "-"):
        return False
    return True


def parse_compose_services(target_dir: str, compose_name: str) -> Dict[str, dict]:
    path = os.path.join(target_dir, compose_name)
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
                "env": {}, "env_files": [], "ports": [], "command": [], "command_line": lineno,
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
        elif stripped.startswith("env_file:"):
            rest = strip_inline_comment(stripped.split(":", 1)[1]).strip()
            if rest.startswith("[") and rest.endswith("]"):
                for p in rest[1:-1].split(","):
                    if p.strip():
                        services[cur_svc]["env_files"].append(unquote(p))
            elif rest:
                services[cur_svc]["env_files"].append(unquote(rest))
            else:
                cur_section = "env_file"
                sec_indent = indent
        elif stripped.startswith("environment:"):
            rest = strip_inline_comment(stripped.split(":", 1)[1]).strip()
            if rest.startswith("{") and rest.endswith("}"):
                for part in rest[1:-1].split(","):
                    if ":" in part:
                        k, v = part.split(":", 1)
                        services[cur_svc]["env"][unquote(k)] = (unquote(v), compose_name, lineno)
            elif rest.startswith("[") and rest.endswith("]"):
                for part in rest[1:-1].split(","):
                    item = unquote(part)
                    if "=" in item:
                        k, v = item.split("=", 1)
                        services[cur_svc]["env"][k.strip()] = (unquote(v), compose_name, lineno)
            else:
                cur_section = "environment"
                sec_indent = indent
        elif stripped.startswith("ports:"):
            rest = strip_inline_comment(stripped.split(":", 1)[1]).strip()
            if rest.startswith("[") and rest.endswith("]"):
                for part in rest[1:-1].split(","):
                    if part.strip():
                        services[cur_svc]["ports"].append({"raw": unquote(part), "line": lineno})
            else:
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
        elif cur_section == "env_file":
            if stripped.startswith("-"):
                item = stripped[1:].strip()
                if item.startswith("path:"):
                    services[cur_svc]["env_files"].append(unquote(item.split(":", 1)[1]))
                else:
                    services[cur_svc]["env_files"].append(unquote(item))
            elif stripped.startswith("path:"):
                services[cur_svc]["env_files"].append(unquote(stripped.split(":", 1)[1]))
        elif cur_section == "environment":
            if stripped.startswith("-"):
                item = unquote(stripped[1:].strip())
                if "=" in item:
                    k, v = item.split("=", 1)
                    services[cur_svc]["env"][unquote(k)] = (unquote(v), compose_name, lineno)
            elif ":" in stripped:
                # YAML mapping syntax: ALWAYS split on : first so base64 '=' in value is preserved!
                k, v = stripped.split(":", 1)
                services[cur_svc]["env"][unquote(k)] = (unquote(v), compose_name, lineno)
        elif cur_section == "command":
            if stripped.startswith("-"):
                services[cur_svc]["command"].append(unquote(stripped[1:].strip()))
        elif cur_section == "ports":
            if stripped.startswith("-"):
                flush_port()
                item = stripped[1:].strip()
                if not item.startswith(("target:", "published:", "host_ip:", "protocol:", "mode:", "name:", "app_protocol:")):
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


def load_service_env(target_dir: str, base_env: Dict[str, Tuple[str, str, int]], svc: dict) -> Dict[str, Tuple[str, str, int]]:
    merged = dict(base_env)
    real_base = os.path.realpath(target_dir)
    for rel in svc.get("env_files", []):
        cand = os.path.realpath(os.path.join(target_dir, rel))
        if cand.startswith(real_base + os.sep) and os.path.isfile(cand):
            merged.update(parse_env_file(cand, label=rel))
    merged.update(svc.get("env", {}))
    return merged


AUX_SIDECAR_SUFFIXES = (
    "exporter", "metrics", "backup", "dump", "cron", "worker",
    "mariadb", "mysql", "postgres", "postgresql", "redis", "memcached", "valkey",
)
AUX_SIDECAR_EXACT = (
    "db", "database", "init", "wait", "migrate", "mariadb", "mysql",
    "postgres", "postgresql", "redis", "memcached", "valkey", "nginx", "caddy", "traefik",
)

def is_target_service(svc_name: str, img: str, keyword: str) -> bool:
    img_low = (img or "").lower()
    repo = img_low.split("@", 1)[0].split(":", 1)[0].rsplit("/", 1)[-1]
    tokens = [t for t in re.split(r"[-_.]+", repo) if t]
    if repo in AUX_SIDECAR_EXACT:
        return False
    if tokens and tokens[-1] in AUX_SIDECAR_SUFFIXES:
        return False
    if keyword in repo:
        # Exclude dedicated sidecar suffixes like librenms-exporter or kimai-db
        if tokens and tokens[-1] in ("db", "database", "exporter", "metrics", "backup", "dump"):
            return False
        return True
    if any(sc in tokens for sc in SIDECAR_IMAGES) or any(t in AUX_SIDECAR_EXACT for t in tokens):
        return False
    if keyword in img_low:
        return True
    if not img_low and keyword in svc_name.lower():
        return True
    return False


def parse_image_tag(image: str) -> Tuple[str, Optional[Tuple[int, int, int, bool]]]:
    if not image:
        return "", None
    has_digest = bool(re.search(r"@sha256:[0-9a-fA-F]{64}$", image.strip()))
    no_digest = image.split("@", 1)[0]
    last_part = no_digest.rsplit("/", 1)[-1]
    if ":" not in last_part:
        return ("@sha256" if has_digest else "latest"), None
    tag = last_part.split(":", 1)[1].strip()
    m = re.match(r"^v?(\d+)\.(\d+)(?:\.(\d+))?(.*)$", tag)
    if not m:
        return tag, None
    maj, mino = int(m.group(1)), int(m.group(2))
    pat = int(m.group(3)) if m.group(3) is not None else 0
    suffix = m.group(4) or ""
    is_pre = bool(re.search(r"(?:^|[-_.])(alpha|beta|rc|pre|dev|nightly|snapshot|a\d+|b\d+|rc\d+)", suffix, re.I))
    return tag, (maj, mino, pat, is_pre)


def semver_lt(ver: Tuple[int, int, int, bool], target: Tuple[int, int, int]) -> bool:
    maj, mino, pat, is_pre = ver
    cur = (maj, mino, pat)
    if cur < target:
        return True
    if cur == target and is_pre:
        return True
    return False


def _is_loopback_host(host: str) -> bool:
    h = host.strip().strip("[]").lower()
    if h == "localhost":
        return True
    try:
        return ipaddress.ip_address(h).is_loopback
    except ValueError:
        return False


def is_public_port(port_entry: dict) -> Optional[str]:
    if "raw" in port_entry:
        raw = port_entry["raw"]
        parts = raw.split(":")
        if len(parts) >= 3:
            host = ":".join(parts[:-2])
            if _is_loopback_host(host):
                return None
        return raw
    host_ip = port_entry.get("host_ip", "")
    if host_ip and _is_loopback_host(host_ip):
        return None
    pub = port_entry.get("published", "")
    tgt = port_entry.get("target", "")
    if pub and tgt:
        return f"{host_ip}:{pub}->{tgt}" if host_ip else f"{pub}->{tgt}"
    return pub or tgt or "exposed"


def shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    counts = Counter(s)
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


def is_weak_secret(val: str, min_len: int = 32, require_b64_bytes: int = 0, strict_b64: bool = False) -> bool:
    v = val.strip()
    if re.search(r"\$\{[^}]+\}", v):
        return True  # Unresolved env var placeholder (full or embedded)
    if v.lower() in WEAK_SECRETS:
        return True
    if require_b64_bytes > 0:
        if v.startswith("base64:"):
            b64 = v[len("base64:"):]
            try:
                decoded = base64.b64decode(b64, validate=True)
                if len(decoded) < require_b64_bytes:
                    return True
            except Exception:
                return True
            if shannon_entropy(b64) < 3.5:
                return True
            return False
        if strict_b64:
            return True
    if len(v) < min_len:
        return True
    if len(set(v)) < 8 or shannon_entropy(v) < 3.5:
        return True
    vl = v.lower()
    seq_steps = sum(1 for a, b in zip(vl, vl[1:]) if abs(ord(a) - ord(b)) <= 1)
    if len(vl) >= 8 and (seq_steps / (len(vl) - 1)) >= 0.65:
        return True
    return False


def to_sarif(tool_name: str, findings: List[Finding]) -> dict:
    lvl = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note", "INFO": "note"}
    rules_map = {}
    for f in findings:
        if f.rule_id not in rules_map:
            rules_map[f.rule_id] = {
                "id": f.rule_id,
                "shortDescription": {"text": f.title},
                "help": {"text": f.remediation},
            }
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "1.1.0", "rules": list(rules_map.values())}},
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
