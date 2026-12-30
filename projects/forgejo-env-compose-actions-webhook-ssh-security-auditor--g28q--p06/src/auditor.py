import json, os, re, shlex
from collections import Counter

_FLOATING_TAGS = {
    "latest", "stable", "edge", "nightly", "main", "master", "canary",
    "dev", "develop", "snapshot", "rolling", "next", "latest-fat",
    "latest-ultra-lite", "postgresql-latest", "mysql-latest",
}

def _strip_inline_comment(val):
    in_single = False
    in_double = False
    for i, ch in enumerate(val):
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            if i == 0 or val[i - 1].isspace():
                return val[:i].rstrip()
    return val.rstrip()

def _unquote(val):
    v = _strip_inline_comment(val).strip()
    if len(v) >= 2 and ((v[0] == '"' and v[-1] == '"') or (v[0] == "'" and v[-1] == "'")):
        return v[1:-1]
    return v

def _parse_flow_list(val):
    s = _strip_inline_comment(val).strip()
    if s.startswith("[") and s.endswith("]"):
        inner = s[1:-1].strip()
        if not inner:
            return []
        items = []
        buf = []
        in_s = False
        in_d = False
        depth = 0
        for ch in inner:
            if ch == "'" and not in_d:
                in_s = not in_s
            elif ch == '"' and not in_s:
                in_d = not in_d
            elif not in_s and not in_d:
                if ch in "{[":
                    depth += 1
                elif ch in "}]":
                    depth = max(0, depth - 1)
                elif ch == "," and depth == 0:
                    tok = _unquote("".join(buf))
                    if tok:
                        items.append(tok)
                    buf = []
                    continue
            buf.append(ch)
        tok = _unquote("".join(buf))
        if tok:
            items.append(tok)
        return items
    return None

def _extract_env_file_path(item):
    s = item.strip()
    if s.startswith("{") and s.endswith("}"):
        m = re.search(r"path\s*:\s*([^,}]+)", s)
        if m:
            return _unquote(m.group(1))
    if s.startswith("path:"):
        return _unquote(s.split(":", 1)[1])
    return _unquote(s)

def parse_env_file(path):
    env = {}
    if not path or not os.path.isfile(path):
        return env
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            if k.startswith("export "):
                k = k[7:].strip()
            env[k] = _unquote(v)
    return env

def parse_compose_basic(path):
    info = {
        "images": [],
        "ports": [],
        "volumes": [],
        "env": {},
        "env_files": [],
        "commands": [],
        "privileged": False,
        "network_modes": [],
        "pids": [],
        "ipcs": [],
        "utss": [],
        "security_opt": [],
        "cap_add": [],
    }
    if not path or not os.path.isfile(path):
        return info
    base_dir = os.path.dirname(os.path.abspath(path))
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        text = f.read()
    lines = text.splitlines()
    section = None
    section_indent = -1
    for raw in lines:
        stripped = _strip_inline_comment(raw).strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" \t"))
        if section is not None and indent <= section_indent:
            section = None
            section_indent = -1

        m_sec = re.match(r"^(ports|volumes|environment|env_file|cap_add|security_opt|command):\s*(.*)$", stripped)
        if m_sec:
            key, rest = m_sec.group(1), m_sec.group(2).strip()
            if not rest:
                section = key
                section_indent = indent
                continue
            fl = _parse_flow_list(rest)
            if fl is not None:
                if key == "ports":
                    info["ports"].extend(fl)
                elif key == "volumes":
                    info["volumes"].extend(fl)
                elif key == "cap_add":
                    info["cap_add"].extend(x.upper() for x in fl)
                elif key == "env_file":
                    info["env_files"].extend(_extract_env_file_path(x) for x in fl)
                elif key == "security_opt":
                    info["security_opt"].extend(x.lower() for x in fl)
                elif key == "command":
                    info["commands"].extend(fl)
                elif key == "environment":
                    for item in fl:
                        if "=" in item:
                            k, v = item.split("=", 1)
                            info["env"][_unquote(k)] = _unquote(v)
                        elif ":" in item:
                            k, v = item.split(":", 1)
                            info["env"][_unquote(k)] = _unquote(v)
                section = None
                continue
            if key == "env_file":
                info["env_files"].append(_extract_env_file_path(rest))
                section = None
                continue
            if key == "command":
                try:
                    info["commands"].extend(shlex.split(_unquote(rest)))
                except ValueError:
                    info["commands"].extend(_unquote(rest).split())
                section = None
                continue

        if stripped.startswith("image:"):
            info["images"].append(_unquote(stripped.split(":", 1)[1]))
            continue
        if stripped.lower().startswith("privileged:") and _unquote(stripped.split(":", 1)[1]).lower() in ("true", "yes", "on", "1"):
            info["privileged"] = True
            continue
        if stripped.startswith("network_mode:"):
            info["network_modes"].append(_unquote(stripped.split(":", 1)[1]).lower())
            continue
        if stripped.startswith("pid:"):
            info["pids"].append(_unquote(stripped.split(":", 1)[1]).lower())
            continue
        if stripped.startswith("ipc:"):
            info["ipcs"].append(_unquote(stripped.split(":", 1)[1]).lower())
            continue
        if stripped.startswith("uts:"):
            info["utss"].append(_unquote(stripped.split(":", 1)[1]).lower())
            continue

        if section == "ports" and stripped.startswith("-"):
            info["ports"].append(_unquote(stripped[1:]))
        elif section == "volumes" and stripped.startswith("-"):
            info["volumes"].append(_unquote(stripped[1:]))
        elif section == "cap_add" and stripped.startswith("-"):
            info["cap_add"].append(_unquote(stripped[1:]).upper())
        elif section == "security_opt" and stripped.startswith("-"):
            info["security_opt"].append(_unquote(stripped[1:]).lower())
        elif section == "command" and stripped.startswith("-"):
            info["commands"].append(_unquote(stripped[1:]))
        elif section == "env_file":
            if stripped.startswith("-"):
                info["env_files"].append(_extract_env_file_path(stripped[1:]))
            elif stripped.startswith("path:"):
                info["env_files"].append(_extract_env_file_path(stripped))
        elif section == "environment":
            if stripped.startswith("-"):
                item = stripped[1:].strip()
                if "=" in item:
                    k, v = item.split("=", 1)
                    info["env"][_unquote(k)] = _unquote(v)
                elif ":" in item:
                    k, v = item.split(":", 1)
                    info["env"][_unquote(k)] = _unquote(v)
            elif ":" in stripped:
                k, v = stripped.split(":", 1)
                info["env"][_unquote(k)] = _unquote(v)
            elif "=" in stripped:
                k, v = stripped.split("=", 1)
                info["env"][_unquote(k)] = _unquote(v)

    merged_env = {}
    for ef in info["env_files"]:
        ef_path = ef if os.path.isabs(ef) else os.path.join(base_dir, ef)
        merged_env.update(parse_env_file(ef_path))
    merged_env.update(info["env"])
    info["env"] = merged_env
    return info

def has_digest(image_ref):
    return bool(re.search(r"@sha256:[0-9a-f]{64}(?:$|\s)", (image_ref or "").strip(), re.I))

def extract_image_tag(image_ref):
    ref = (image_ref or "").split("@", 1)[0]
    last_slash = ref.rfind("/")
    last_colon = ref.rfind(":")
    if last_colon > last_slash:
        return ref[last_colon + 1:]
    return ""

def is_floating_tag(tag):
    t = (tag or "").strip().lower()
    return (not t) or (t in _FLOATING_TAGS)

def parse_semver(tag):
    t = (tag or "").strip()
    m = re.match(
        r"^(?:v|release[-_]?|ver[-_]?)?(\d+)\.(\d+)(?:\.(\d+))?(?:[-._](alpha|beta|rc|dev|nightly|snapshot)[._-]?(\d+)?)?",
        t,
        re.I,
    )
    if not m:
        return None
    maj, mn, pat = int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)
    pre_rank = 4
    pre_num = 0
    if m.group(4):
        pre_map = {"dev": 0, "nightly": 0, "snapshot": 0, "alpha": 1, "beta": 2, "rc": 3}
        pre_rank = pre_map[m.group(4).lower()]
        pre_num = int(m.group(5) or 0)
    return (maj, mn, pat, pre_rank, pre_num)

def is_truthy(val, default=False):
    if val is None or str(val).strip() == "":
        return default
    return str(val).strip().lower() in ("true", "1", "yes", "on")

def is_falsy(val, default=False):
    if val is None or str(val).strip() == "":
        return default
    return str(val).strip().lower() in ("false", "0", "no", "off")

def is_public_port_binding(port_spec):
    spec = port_spec.split("/", 1)[0].strip()
    if spec.startswith("["):
        end = spec.find("]")
        if end != -1:
            host = spec[1:end]
            return host in ("", "::", "0.0.0.0")
    parts = spec.split(":")
    if len(parts) <= 2:
        return True
    host = parts[0]
    return host in ("", "0.0.0.0", "*")

def extract_container_port(port_spec):
    spec = port_spec.split("/", 1)[0].strip()
    if spec.startswith("["):
        end = spec.find("]")
        if end != -1:
            spec = spec[end + 1:].lstrip(":")
    parts = spec.split(":")
    return parts[-1].strip() if parts else ""

def is_weak_secret(val, min_len=32):
    if not val or len(val) < min_len:
        return True
    low = val.lower()
    weak_tokens = ("changeme", "secret", "password", "example", "default", "replace", "123456", "test", "admin", "dev", "placeholder", "qwerty")
    if any(t in low for t in weak_tokens):
        return True
    if len(set(val)) < 8:
        return True
    top_count = Counter(val).most_common(1)[0][1]
    if top_count / len(val) >= 0.45:
        return True
    return False

def check_container_escape(compose_info, rule_prefix):
    findings = []
    if compose_info.get("privileged"):
        findings.append((f"{rule_prefix}-ESC1", "CRITICAL", "Privileged container enabled (privileged: true) allows host escape."))
    if "host" in compose_info.get("network_modes", []):
        findings.append((f"{rule_prefix}-ESC2", "HIGH", "Host network mode exposes internal loopback services."))
    if "host" in compose_info.get("pids", []):
        findings.append((f"{rule_prefix}-ESC3", "HIGH", "Host PID namespace (pid: host) enables cross-container inspection."))
    dangerous_caps = {
        "SYS_ADMIN", "ALL", "SYS_PTRACE", "NET_ADMIN", "DAC_OVERRIDE",
        "SYS_MODULE", "BPF", "PERFMON", "SYS_RAWIO", "SETUID", "SETGID",
    }
    for cap in compose_info.get("cap_add", []):
        norm = cap.upper()
        if norm.startswith("CAP_"):
            norm = norm[4:]
        if norm in dangerous_caps:
            findings.append((f"{rule_prefix}-ESC4", "CRITICAL", f"Dangerous Linux capability added: {cap}."))
    for vol in compose_info.get("volumes", []):
        vlow = vol.lower().strip()
        if any(sock in vlow for sock in ("docker.sock", "podman.sock", "containerd.sock")):
            findings.append((f"{rule_prefix}-ESC5", "CRITICAL", f"Container runtime socket mounted into container ({vol}); enables host takeover or secret inspection."))
        host_src = vol.split(":", 1)[0].strip().rstrip("/") or "/"
        if vol.startswith("/") and host_src in ("/", "/etc", "/proc", "/sys", "/root"):
            findings.append((f"{rule_prefix}-ESC8", "CRITICAL", f"Sensitive host filesystem path mounted into container ({vol})."))
    if "host" in compose_info.get("ipcs", []) or "host" in compose_info.get("utss", []):
        findings.append((f"{rule_prefix}-ESC6", "HIGH", "Host IPC/UTS namespace shared (ipc: host or uts: host)."))
    for opt in compose_info.get("security_opt", []):
        olow = opt.lower().replace("=", ":")
        if any(bad in olow for bad in ("seccomp:unconfined", "apparmor:unconfined", "label:disable", "no-new-privileges:false")):
            findings.append((f"{rule_prefix}-ESC7", "HIGH", f"Weakened or unconfined container security profile ({opt})."))
    return findings

def to_sarif(tool_name, findings):
    level_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    score_map = {"CRITICAL": "9.5", "HIGH": "8.0", "MEDIUM": "5.5", "LOW": "2.5"}
    rules_by_id = {}
    for f in findings:
        rid = f["rule_id"]
        if rid not in rules_by_id:
            rules_by_id[rid] = {
                "id": rid,
                "shortDescription": {"text": f["message"]},
                "defaultConfiguration": {"level": level_map.get(f["severity"], "warning")},
                "properties": {"security-severity": score_map.get(f["severity"], "5.0")},
            }
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "2.1.0", "rules": list(rules_by_id.values())}},
            "results": [{"ruleId": f["rule_id"], "level": level_map.get(f["severity"], "warning"), "message": {"text": f["message"]}} for f in findings]
        }]
    }


_UNSAFE_WH_TOKENS = {
    "*", "all", "private", "loopback", "localhost", "127.0.0.1", "::1",
    "169.254.169.254", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16",
}

def audit(env_path=None, compose_path=None):
    base_env = parse_env_file(env_path) if env_path else {}
    compose_info = parse_compose_basic(compose_path) if compose_path else {}
    env = dict(base_env)
    env.update(compose_info.get("env", {}))
    findings = []

    def add(rule_id, severity, message):
        findings.append({"rule_id": rule_id, "severity": severity, "message": message})

    for img in compose_info.get("images", []):
        if "forgejo" in img.lower():
            tag = extract_image_tag(img)
            if has_digest(img) and is_floating_tag(tag):
                continue
            ver = parse_semver(tag)
            if is_floating_tag(tag) or (ver is None and not has_digest(img)):
                add("FORGE-001", "HIGH", f"Unpinned or floating Forgejo image '{img}'; pin >= 17.0.5 or >= 15.0.15 (CVE-2026-159194 CVSS 9.9, CVE-2026-82556).")
            elif ver is not None:
                maj = ver[0]
                if (maj < 15) or (maj == 15 and ver < (15, 0, 15, 4, 0)) or (maj == 16) or (maj == 17 and ver < (17, 0, 5, 4, 0)):
                    add("FORGE-001", "CRITICAL", f"Vulnerable Forgejo image '{img}'; affected by actively exploited CVE-2026-159194 (Actions secret exfiltration) or CVE-2026-82556.")

    actions_on = is_truthy(env.get("FORGEJO__actions__ENABLED"), default=True)
    reg_disabled = is_truthy(env.get("FORGEJO__service__DISABLE_REGISTRATION"), default=False)
    if actions_on and not reg_disabled:
        add("FORGE-002", "CRITICAL", "Forgejo Actions enabled alongside open user registration magnifies CVE-2026-159194 workflow secret exfiltration risk.")
    if is_weak_secret(env.get("FORGEJO__security__SECRET_KEY", ""), 32):
        add("FORGE-003", "CRITICAL", "Missing or weak FORGEJO__security__SECRET_KEY (<32 chars).")
    if is_weak_secret(env.get("FORGEJO__security__INTERNAL_TOKEN", ""), 32):
        add("FORGE-004", "HIGH", "Missing or weak FORGEJO__security__INTERNAL_TOKEN.")

    wh_tokens = [t.strip().lower() for t in env.get("FORGEJO__webhook__ALLOWED_HOST_LIST", "").split(",") if t.strip()]
    bad_wh = [t for t in wh_tokens if t in _UNSAFE_WH_TOKENS]
    if bad_wh:
        add("FORGE-005", "HIGH", f"Permissive FORGEJO__webhook__ALLOWED_HOST_LIST entries ({', '.join(bad_wh)}) enable SSRF to internal metadata/services.")

    for p in compose_info.get("ports", []):
        if is_public_port_binding(p) and extract_container_port(p) == "3000":
            add("FORGE-006", "MEDIUM", f"Forgejo HTTP port 3000 bound publicly ({p}) without reverse-proxy loopback restriction.")
        if is_public_port_binding(p) and extract_container_port(p) == "22" and not is_truthy(env.get("FORGEJO__server__DISABLE_SSH"), default=False):
            add("FORGE-008", "LOW", f"Forgejo SSH port 22 bound publicly ({p}); verify key-only auth or disable SSH if unused.")

    if is_falsy(env.get("FORGEJO__security__COOKIE_SECURE")):
        add("FORGE-007", "HIGH", "FORGEJO__security__COOKIE_SECURE is disabled; session cookies may be sent over plaintext HTTP.")
    if is_falsy(env.get("FORGEJO__security__INSTALL_LOCK")):
        add("FORGE-007", "CRITICAL", "FORGEJO__security__INSTALL_LOCK is false; unauthenticated web installer remains exposed.")

    for rid, sev, msg in check_container_escape(compose_info, "FORGE"):
        add(rid, sev, msg)
    return {"tool": "forgejo-auditor", "findings": findings, "sarif": to_sarif("forgejo-auditor", findings)}


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--env", default=None)
    ap.add_argument("--compose", default=None)
    ap.add_argument("--sarif", action="store_true")
    args = ap.parse_args()
    res = audit(args.env, args.compose)
    print(json.dumps(res["sarif"] if args.sarif else res["findings"], indent=2))
