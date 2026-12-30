import json, os, re
from urllib.parse import urlparse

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
        return [_unquote(x) for x in inner.split(",") if _unquote(x)]
    return None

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
        indent = len(raw) - len(raw.lstrip(" "))
        if section is not None and indent <= section_indent:
            section = None
            section_indent = -1

        m_sec = re.match(r"^(ports|volumes|environment|env_file|cap_add|security_opt):\s*(.*)$", stripped)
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
                    info["env_files"].extend(fl)
                elif key == "security_opt":
                    info["security_opt"].extend(x.lower() for x in fl)
                elif key == "environment":
                    for item in fl:
                        if "=" in item:
                            k, v = item.split("=", 1)
                            info["env"][_unquote(k)] = _unquote(v)
                section = None
                continue
            if key == "env_file":
                info["env_files"].append(_unquote(rest))
                section = None
                continue

        if stripped.startswith("image:"):
            info["images"].append(_unquote(stripped.split(":", 1)[1]))
            continue
        if stripped.lower().startswith("privileged:") and _unquote(stripped.split(":", 1)[1]).lower() == "true":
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
        elif section == "env_file":
            if stripped.startswith("-"):
                item = stripped[1:].strip()
                if item.startswith("path:"):
                    info["env_files"].append(_unquote(item.split(":", 1)[1]))
                else:
                    info["env_files"].append(_unquote(item))
            elif stripped.startswith("path:"):
                info["env_files"].append(_unquote(stripped.split(":", 1)[1]))
        elif section == "environment":
            item = stripped[1:].strip() if stripped.startswith("-") else stripped
            if "=" in item:
                k, v = item.split("=", 1)
                info["env"][_unquote(k)] = _unquote(v)
            elif ":" in item:
                k, v = item.split(":", 1)
                info["env"][_unquote(k)] = _unquote(v)

    merged_env = {}
    for ef in info["env_files"]:
        ef_path = ef if os.path.isabs(ef) else os.path.join(base_dir, ef)
        merged_env.update(parse_env_file(ef_path))
    merged_env.update(info["env"])
    info["env"] = merged_env
    return info

def has_digest(image_ref):
    return "@sha256:" in (image_ref or "").lower()

def extract_image_tag(image_ref):
    ref = image_ref.split("@", 1)[0]
    last_slash = ref.rfind("/")
    last_colon = ref.rfind(":")
    if last_colon > last_slash:
        return ref[last_colon + 1:]
    return ""

def parse_semver(tag):
    t = (tag or "").strip()
    m = re.match(r"^(?:v|release[-_]?|ver[-_]?)?(\d+)\.(\d+)(?:\.(\d+))?(?:[-.](alpha|beta|rc|dev|nightly|snapshot)\.?(\d+)?)?", t, re.I)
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

def is_public_port_binding(port_spec):
    spec = port_spec.split("/", 1)[0].strip()
    if spec.startswith("["):
        end = spec.find("]")
        if end != -1:
            host = spec[1:end]
            return host in ("", "::", "0.0.0.0")
    parts = spec.split(":")
    if len(parts) == 1:
        return True
    if len(parts) == 2:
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
    weak_tokens = ("changeme", "secret", "password", "example", "default", "replace", "123456", "test", "admin", "dev", "dify-sandbox")
    if any(t in low for t in weak_tokens):
        return True
    if len(set(val)) < 8:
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
    for cap in compose_info.get("cap_add", []):
        norm = cap.upper()
        if norm.startswith("CAP_"):
            norm = norm[4:]
        if norm in ("SYS_ADMIN", "ALL", "SYS_PTRACE", "NET_ADMIN", "DAC_OVERRIDE"):
            findings.append((f"{rule_prefix}-ESC4", "CRITICAL", f"Dangerous Linux capability added: {cap}."))
    for vol in compose_info.get("volumes", []):
        vlow = vol.lower()
        if any(sock in vlow for sock in ("docker.sock", "podman.sock", "containerd.sock")):
            findings.append((f"{rule_prefix}-ESC5", "CRITICAL", f"Container runtime socket mounted into container ({vol}); enables host takeover or secret inspection."))
    if "host" in compose_info.get("ipcs", []) or "host" in compose_info.get("utss", []):
        findings.append((f"{rule_prefix}-ESC6", "HIGH", "Host IPC/UTS namespace shared (ipc: host or uts: host)."))
    for opt in compose_info.get("security_opt", []):
        if "seccomp:unconfined" in opt or "seccomp=unconfined" in opt or "apparmor:unconfined" in opt or "apparmor=unconfined" in opt:
            findings.append((f"{rule_prefix}-ESC7", "HIGH", f"Unconfined container security profile ({opt})."))
    return findings

def to_sarif(tool_name, findings):
    level_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "2.0.0", "rules": [{"id": f["rule_id"], "shortDescription": {"text": f["message"]}} for f in findings]}},
            "results": [{"ruleId": f["rule_id"], "level": level_map.get(f["severity"], "warning"), "message": {"text": f["message"]}} for f in findings]
        }]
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
        if "listmonk" in img.lower():
            tag = extract_image_tag(img)
            if has_digest(img) and (not tag or tag.lower() == "latest"):
                continue
            if not tag or tag.lower() in ("latest", "stable"):
                add("LMONK-001", "HIGH", f"Unpinned or :latest image '{img}'; pin >= 6.0.1 (CVE-2026-34828 (GHSA-h5j9-cvrw-v5qh), CVE-2026-21483 (GHSA-jmr4-p576-v565)).")
            else:
                ver = parse_semver(tag)
                if ver is not None and ver < (6, 0, 1, 4, 0):
                    add("LMONK-001", "CRITICAL", f"Vulnerable image '{img}' (< 6.0.1); affected by CVE-2026-34828 (GHSA-h5j9-cvrw-v5qh), CVE-2026-21483 (GHSA-jmr4-p576-v565).")

    if is_weak_secret(env.get("LISTMONK_ADMIN_PASSWORD", ""), 14):
        add("LMONK-002", "CRITICAL", "Missing or weak LISTMONK_ADMIN_PASSWORD.")
    db_pw = env.get("LISTMONK_db__password") if "LISTMONK_db__password" in env else env.get("POSTGRES_PASSWORD", "")
    if is_weak_secret(db_pw, 14):
        add("LMONK-003", "HIGH", "Weak or default PostgreSQL password for Listmonk.")
    ssl_mode = env.get("LISTMONK_db__ssl_mode", "").strip().lower()
    if ssl_mode in ("", "disable", "allow"):
        add("LMONK-004", "MEDIUM", f"PostgreSQL SSL mode is insecure or unset (LISTMONK_db__ssl_mode={ssl_mode or 'unset'}).")
    if env.get("LISTMONK_app__public_archive", "").lower() in ("true", "1"):
        add("LMONK-005", "HIGH", "Public campaign archive enabled; increases stored XSS impact (CVE-2026-21483).")
    smtp_tls = env.get("LISTMONK_smtp__tls_type", "").strip().upper()
    if smtp_tls in ("NONE", "OFF", "FALSE") or env.get("LISTMONK_smtp__tls_skip_verify", "").lower() in ("true", "1"):
        add("LMONK-006", "HIGH", "Insecure Listmonk SMTP TLS configuration (tls_type=NONE or tls_skip_verify=true).")
    if env.get("LISTMONK_app__cookie_secure", "").lower() in ("false", "0") or env.get("LISTMONK_app__cookie_samesite", "").lower() == "none":
        add("LMONK-007", "HIGH", "Weak Listmonk session cookie flags (cookie_secure=false or cookie_samesite=none).")
    for p in compose_info.get("ports", []):
        if is_public_port_binding(p) and extract_container_port(p) == "9000":
            add("LMONK-008", "MEDIUM", f"Listmonk port 9000 bound publicly ({p}) without reverse-proxy loopback restriction.")

    for rid, sev, msg in check_container_escape(compose_info, "LMONK"):
        add(rid, sev, msg)

    return {"tool": "listmonk-auditor", "findings": findings, "sarif": to_sarif("listmonk-auditor", findings)}

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--env", default=None)
    ap.add_argument("--compose", default=None)
    ap.add_argument("--sarif", action="store_true")
    args = ap.parse_args()
    res = audit(args.env, args.compose)
    print(json.dumps(res["sarif"] if args.sarif else res["findings"], indent=2))
