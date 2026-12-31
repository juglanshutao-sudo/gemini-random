import math
import re
from pathlib import Path


def _strip_inline_comment(val: str) -> str:
    """Strip unquoted YAML/env trailing `# ...` comments while respecting single/double quotes."""
    in_single = False
    in_double = False
    for i, ch in enumerate(val):
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            if i == 0 or val[i - 1].isspace():
                return val[:i].strip()
    return val.strip()


def _strip_quotes(val: str) -> str:
    val = _strip_inline_comment(val)
    if len(val) >= 2 and ((val[0] == val[-1] == '"') or (val[0] == val[-1] == "'")):
        return val[1:-1]
    return val


def parse_env_file(path: Path) -> dict[str, str]:
    env: dict[str, str] = {}
    if not path.is_file():
        return env
    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        env[k.strip()] = _strip_quotes(v)
    return env


def resolve_compose_vars(val: str, env: dict[str, str]) -> str:
    def repl(m):
        expr = m.group(1)
        if ":-" in expr:
            k, default = expr.split(":-", 1)
            return env.get(k) or default
        if "-" in expr:
            k, default = expr.split("-", 1)
            return env.get(k, default)
        return env.get(expr, m.group(0))

    return re.sub(r"\$\{([^}]+)\}", repl, val)


def find_compose_file(target_dir: Path) -> Path | None:
    """Locate Docker Compose file following standard precedence order."""
    for name in ("compose.yaml", "compose.yml", "docker-compose.yaml", "docker-compose.yml"):
        p = target_dir / name
        if p.is_file():
            return p
    return None


def parse_compose_file(path: Path) -> dict[str, dict]:
    services: dict[str, dict] = {}
    if not path.is_file():
        return services
    lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    in_services = False
    cur_svc: str | None = None
    svc_indent: int | None = None
    sub_section: str | None = None
    sub_indent: int | None = None
    cur_port_dict: dict | None = None

    for raw in lines:
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        stripped = _strip_inline_comment(raw.strip())

        if indent == 0:
            cur_svc = None
            sub_section = None
            cur_port_dict = None
            in_services = stripped == "services:"
            continue
        if not in_services:
            continue

        if svc_indent is None and stripped.endswith(":"):
            svc_indent = indent
        if indent == svc_indent and stripped.endswith(":"):
            cur_svc = stripped[:-1].strip()
            services[cur_svc] = {"image": "", "environment": {}, "ports": [], "env_file": [], "user": "", "privileged": False}
            sub_section = None
            sub_indent = None
            cur_port_dict = None
            continue
        if cur_svc is None:
            continue

        if sub_indent is not None and indent <= sub_indent and not stripped.startswith("-"):
            sub_section = None
            sub_indent = None
            cur_port_dict = None

        if sub_section is None:
            if stripped.startswith("image:"):
                services[cur_svc]["image"] = _strip_quotes(stripped.split(":", 1)[1])
            elif stripped.startswith("user:"):
                services[cur_svc]["user"] = _strip_quotes(stripped.split(":", 1)[1])
            elif stripped.startswith("privileged:"):
                services[cur_svc]["privileged"] = _strip_quotes(stripped.split(":", 1)[1]).lower() == "true"
            elif stripped in ("environment:", "ports:", "env_file:"):
                sub_section = stripped[:-1]
                sub_indent = indent
            elif stripped.startswith("env_file:"):
                v = _strip_quotes(stripped.split(":", 1)[1])
                if v:
                    services[cur_svc]["env_file"].append(v)
        elif sub_section == "environment":
            if stripped.startswith("- "):
                item = _strip_quotes(stripped[2:].strip())
                if "=" in item:
                    k, v = item.split("=", 1)
                    services[cur_svc]["environment"][k.strip()] = _strip_quotes(v)
                else:
                    services[cur_svc]["environment"][item] = ""
            elif ":" in stripped:
                k, v = stripped.split(":", 1)
                services[cur_svc]["environment"][k.strip()] = _strip_quotes(v)
        elif sub_section == "ports":
            if stripped.startswith("- "):
                item = stripped[2:].strip()
                if ":" in item and not item.startswith(("'", '"')) and re.match(r"^[a-zA-Z_]+\s*:", item):
                    k, v = item.split(":", 1)
                    cur_port_dict = {k.strip(): _strip_quotes(v)}
                    services[cur_svc]["ports"].append(cur_port_dict)
                else:
                    cur_port_dict = None
                    services[cur_svc]["ports"].append(_strip_quotes(item))
            elif cur_port_dict is not None and ":" in stripped:
                k, v = stripped.split(":", 1)
                cur_port_dict[k.strip()] = _strip_quotes(v)
        elif sub_section == "env_file":
            if stripped.startswith("- "):
                item = _strip_quotes(stripped[2:].strip())
                if item:
                    services[cur_svc]["env_file"].append(item)
    return services


def load_service_env(target_dir: Path, svc: dict, base_env: dict[str, str]) -> dict[str, str]:
    merged = dict(base_env)
    for ef in svc.get("env_file", []):
        merged.update(parse_env_file(target_dir / ef))
    for k, v in svc.get("environment", {}).items():
        if v == "":
            merged[k] = merged.get(k, "")
        else:
            merged[k] = resolve_compose_vars(v, merged)
    return merged


def is_target_service(name: str, image: str, keywords: tuple[str, ...]) -> bool:
    nl = name.lower()
    il = image.lower()
    for kw in keywords:
        if kw in il:
            return True
        if nl == kw or re.search(rf"(?:^|[-_]){re.escape(kw)}(?:$|[-_])", nl):
            return True
    return False


def is_db_service(name: str, image: str) -> bool:
    nl = name.lower()
    il = image.lower()
    db_kws = ("mysql", "mariadb", "postgres", "postgresql")
    return any(k in il or nl == k or nl.startswith(k + "-") or nl.endswith("-" + k) for k in db_kws)


def parse_image_ref(image: str) -> tuple[str, str, bool]:
    img = image.strip()
    if not img:
        return "", "", False
    has_digest = "@sha256:" in img
    no_digest = img.split("@", 1)[0]
    last_slash = no_digest.rfind("/")
    last_colon = no_digest.rfind(":")
    if last_colon > last_slash:
        return no_digest[:last_colon], no_digest[last_colon + 1 :], has_digest
    return no_digest, "", has_digest


def parse_semver_tuple(tag: str) -> tuple[tuple[int, int, int] | None, bool]:
    """Parse leading semver X.Y[.Z] from image tag, rejecting runtime-only tags like php8.2-apache."""
    if not tag:
        return None, False
    tl = tag.lower().strip()
    if tl.startswith("php"):
        return None, False
    m = re.match(r"^v?(\d+)\.(\d+)(?:\.(\d+))?", tl)
    if not m:
        return None, False
    ver = (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0))
    tail = tl[m.end() :]
    is_pre = bool(re.search(r"(?:^|[-._])(rc|alpha|beta|dev|pre)(?:\d+|$|[-._])", tail))
    return ver, is_pre


def is_public_port_binding(port_entry) -> bool:
    if isinstance(port_entry, dict):
        host_ip = str(port_entry.get("host_ip", "")).strip()
        return host_ip in ("", "0.0.0.0", "::", "[::]")
    s = str(port_entry).strip()
    if not s:
        return False
    if s.startswith(("127.0.0.1:", "::1:", "[::1]:", "localhost:")):
        return False
    if s.startswith(("0.0.0.0:", ":::", "[::]:")):
        return True
    # Bare port ("8080" or "8080/tcp") or host:container ("8080:80") publishes on 0.0.0.0
    if re.fullmatch(r"\d+(?:/(?:tcp|udp))?", s):
        return True
    return ":" in s


def _shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    counts: dict[str, int] = {}
    for ch in s:
        counts[ch] = counts.get(ch, 0) + 1
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


def is_weak_secret(val: str, min_len: int = 12) -> bool:
    s = (val or "").strip()
    if not s or len(s) < min_len:
        return True
    sl = s.lower()
    if sl.startswith("${") and sl.endswith("}"):
        return True
    # Always-weak placeholder phrases regardless of length
    always_weak = ("changeme", "changethis", "placeholder", "notareal", "your_", "replace_me", "todo", "example", "123456", "qwerty")
    if any(tok in sl for tok in always_weak):
        return True
    ent = _shannon_entropy(s)
    if ent < 3.0 or len(set(s)) < 6:
        return True
    # Short dictionary tokens only flag when secret is not clearly high-entropy & long
    short_tokens = ("password", "secret", "admin", "default", "test", "root")
    if any(tok in sl for tok in short_tokens) and (len(s) < 20 or ent < 4.0):
        return True
    return False


def to_sarif(tool_name: str, findings: list[dict]) -> dict:
    sev_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note", "INFO": "note"}
    rules_seen: dict[str, dict] = {}
    for f in findings:
        rid = f["rule_id"]
        if rid not in rules_seen:
            rules_seen[rid] = {
                "id": rid,
                "shortDescription": {"text": f["message"]},
                "defaultConfiguration": {"level": sev_map.get(f["severity"], "warning")},
            }
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": tool_name,
                        "version": "2.1.0",
                        "rules": list(rules_seen.values()),
                    }
                },
                "results": [
                    {
                        "ruleId": f["rule_id"],
                    "ruleIndex": list(rules_seen.keys()).index(f["rule_id"]),
                        "level": sev_map.get(f["severity"], "warning"),
                        "message": {"text": f["message"]},
                        "locations": [{"physicalLocation": {"artifactLocation": {"uri": f["file"]}, "region": {"startLine": max(1, int(f.get("line", 1)))}}}],
                        "properties": {"severity": f["severity"], "service": f.get("service", "")},
                    }
                    for f in findings
                ],
            }
        ],
    }


def should_fail(findings: list[dict], fail_on: str) -> bool:
    order = {"INFO": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4, "NONE": 99}
    thr = order.get(fail_on.upper(), 3)
    return any(order.get(f["severity"], 0) >= thr for f in findings)


def findings_to_json(findings: list[dict]) -> str:
    import json
    return json.dumps(findings, indent=2)
