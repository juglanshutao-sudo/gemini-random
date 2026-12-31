import json
import math
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


def _strip_quotes(val: str) -> str:
    val = val.strip()
    if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
        return val[1:-1]
    return val


def parse_env_file(path: Path) -> Dict[str, str]:
    env: Dict[str, str] = {}
    if not path.is_file():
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
        if v and v[0] not in ('"', "'") and " #" in v:
            v = v.split(" #", 1)[0].strip()
        env[k] = _strip_quotes(v)
    return env


def resolve_var_ref(val: Optional[str], base_env: Dict[str, str]) -> str:
    if val is None:
        return ""
    s = str(val)

    def _repl_braced(m: re.Match) -> str:
        inner = m.group(1)
        for sep in (":-", "-"):
            if sep in inner:
                var, default = inner.split(sep, 1)
                v = base_env.get(var, "")
                return v if (v if sep == ":-" else var in base_env) else default
        return base_env.get(inner, m.group(0))

    s = re.sub(r"\$\{([^}]+)\}", _repl_braced, s)

    def _repl_bare(m: re.Match) -> str:
        var = m.group(1)
        return base_env.get(var, m.group(0))

    s = re.sub(r"(?<!\$)\$([A-Za-z_][A-Za-z0-9_]*)", _repl_bare, s)
    return s


def has_valid_secret_file(svc_env: Dict[str, str], keys: List[str], base_env: Dict[str, str]) -> bool:
    invalid_vals = {"", "/dev/null", "/dev/zero", "/dev/urandom", "/dev/random", "none", "null", "false", "0", "-"}
    for k in keys:
        if k in svc_env:
            raw = resolve_var_ref(svc_env.get(k, ""), base_env).strip()
            low = raw.lower()
            if low in invalid_vals:
                continue
            if "${" in raw or re.search(r"(?<!\$)\$[A-Za-z_][A-Za-z0-9_]*", raw):
                continue
            if not raw.startswith("/"):
                continue
            if "/nonexistent" in low or "/missing" in low:
                continue
            return True
    return False


def parse_compose_file(path: Path) -> Dict[str, Dict[str, Any]]:
    services: Dict[str, Dict[str, Any]] = {}
    if not path.is_file():
        return services
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    in_services = False
    cur_svc: Optional[str] = None
    svc_indent: Optional[int] = None
    cur_section: Optional[str] = None
    sec_indent: Optional[int] = None
    cur_port_obj: Optional[Dict[str, str]] = None

    for raw in lines:
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        stripped = raw.strip()

        if indent == 0:
            header = stripped.split("#", 1)[0].strip()
            if header == "services:":
                in_services = True
                cur_svc = None
                cur_section = None
                continue
            elif header.endswith(":"):
                in_services = False
                cur_svc = None
                cur_section = None
                continue

        if not in_services:
            continue

        if svc_indent is None or indent <= svc_indent:
            header = stripped.split("#", 1)[0].strip()
            if header.endswith(":") and not header.startswith("-"):
                cur_svc = header[:-1].strip()
                svc_indent = indent
                cur_section = None
                sec_indent = None
                cur_port_obj = None
                services[cur_svc] = {"image": None, "environment": {}, "ports": [], "env_file": []}
                continue

        if cur_svc is None:
            continue

        if sec_indent is not None and indent <= sec_indent:
            cur_section = None
            sec_indent = None
            cur_port_obj = None

        if cur_section is None:
            if stripped.startswith("image:"):
                v = stripped.split(":", 1)[1].strip()
                if v and v[0] not in ('"', "'") and " #" in v:
                    v = v.split(" #", 1)[0].strip()
                services[cur_svc]["image"] = _strip_quotes(v)
            elif stripped.startswith("environment:"):
                cur_section = "environment"
                sec_indent = indent
            elif stripped.startswith("ports:"):
                cur_section = "ports"
                sec_indent = indent
            elif stripped.startswith("env_file:"):
                rest = stripped.split(":", 1)[1].strip()
                if rest:
                    services[cur_svc]["env_file"].append(_strip_quotes(rest))
                else:
                    cur_section = "env_file"
                    sec_indent = indent
        elif cur_section == "environment":
            if stripped.startswith("- "):
                item = _strip_quotes(stripped[2:].strip())
                if "=" in item:
                    ek, ev = item.split("=", 1)
                    services[cur_svc]["environment"][ek.strip()] = _strip_quotes(ev)
                else:
                    services[cur_svc]["environment"][item.strip()] = ""
            elif ":" in stripped:
                ek, ev = stripped.split(":", 1)
                ev = ev.strip()
                if ev and ev[0] not in ('"', "'") and " #" in ev:
                    ev = ev.split(" #", 1)[0].strip()
                services[cur_svc]["environment"][ek.strip()] = _strip_quotes(ev)
        elif cur_section == "ports":
            if stripped.startswith("- "):
                item = stripped[2:].strip()
                if ":" in item and not item.startswith(("target:", "published:", "host_ip:", "protocol:", "mode:")):
                    services[cur_svc]["ports"].append(_strip_quotes(item))
                    cur_port_obj = None
                elif ":" in item:
                    k, v = item.split(":", 1)
                    cur_port_obj = {k.strip(): _strip_quotes(v)}
                    services[cur_svc]["ports"].append(cur_port_obj)
                else:
                    services[cur_svc]["ports"].append(_strip_quotes(item))
                    cur_port_obj = None
            elif cur_port_obj is not None and ":" in stripped:
                k, v = stripped.split(":", 1)
                cur_port_obj[k.strip()] = _strip_quotes(v)
        elif cur_section == "env_file":
            if stripped.startswith("- "):
                services[cur_svc]["env_file"].append(_strip_quotes(stripped[2:].strip()))
    return services


def is_target_service(svc_name: str, image: Optional[str], keywords: Tuple[str, ...]) -> bool:
    img_low = (image or "").lower()
    name_low = svc_name.lower()
    for kw in keywords:
        if kw in img_low or kw in name_low:
            return True
    return False


def extract_version_tag(image: Optional[str]) -> Tuple[Optional[str], bool, bool]:
    if not image:
        return None, False, False
    img = image.strip()
    is_digest_only = "@sha256:" in img and ":" not in img.split("@")[0].split("/")[-1]
    if is_digest_only:
        return None, False, True
    base = img.split("@")[0]
    last = base.split("/")[-1]
    if ":" not in last:
        return None, True, False
    tag = last.split(":", 1)[1].strip()
    if tag.lower() in ("latest", "stable", "nightly", "edge", "main", "master", ""):
        return tag, True, False
    return tag, False, False


def parse_semver_tuple(tag: Optional[str]) -> Tuple[Optional[Tuple[int, int, int]], bool]:
    if not tag:
        return None, False
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?", tag)
    if not m:
        return None, False
    ver = (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0))
    tail = tag[m.end():].lower()
    is_pre = bool(re.search(r"[-._]?(rc|alpha|beta|dev|pre)\d*", tail))
    return ver, is_pre


def is_public_port_binding(port_entry: Any, base_env: Dict[str, str]) -> bool:
    if isinstance(port_entry, dict):
        host_ip = resolve_var_ref(port_entry.get("host_ip", ""), base_env).strip()
        if host_ip in ("127.0.0.1", "::1", "localhost"):
            return False
        return bool(port_entry.get("published"))
    s = resolve_var_ref(str(port_entry), base_env).strip()
    if not s:
        return False
    if s.startswith(("127.0.0.1:", "[::1]:", "localhost:")):
        return False
    return ":" in s


def is_weak_secret(val: Optional[str], base_env: Dict[str, str]) -> bool:
    if val is None:
        return True
    s = resolve_var_ref(val, base_env).strip()
    if not s or len(s) < 12:
        return True
    if "${" in s or re.search(r"(?<!\$)\$[A-Za-z_][A-Za-z0-9_]*", s):
        return True
    low = s.lower()
    weak_tokens = ("changeme", "password", "secret", "admin", "default", "example", "test", "root", "123456", "qwerty")
    if any(tok in low for tok in weak_tokens):
        return True
    if len(set(s)) < 5:
        return True
    return False


def findings_to_sarif(tool_name: str, findings: List[Dict[str, Any]]) -> Dict[str, Any]:
    sev_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "2.0.0"}},
            "results": [{
                "ruleId": f["rule_id"],
                "level": sev_map.get(f["severity"], "warning"),
                "message": {"text": f["message"]},
                "locations": [{"physicalLocation": {"artifactLocation": {"uri": f["file"]}}}],
            } for f in findings],
        }],
    }


def should_fail(findings: List[Dict[str, Any]], fail_on: Optional[str]) -> bool:
    if not fail_on:
        return False
    order = {"NONE": 99, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
    thresh = order.get(fail_on.upper(), 3)
    return any(order.get(f["severity"].upper(), 0) >= thresh for f in findings)


def findings_to_json(findings):
    return json.dumps({"findings": findings, "count": len(findings)}, indent=2)


def to_sarif(tool_name, findings):
    return findings_to_sarif(tool_name, findings)
