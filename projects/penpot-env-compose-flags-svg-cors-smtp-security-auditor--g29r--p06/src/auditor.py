import json, os, re, shlex
from collections import Counter

_FLOATING_TAGS = {
    "latest", "stable", "edge", "nightly", "main", "master", "canary",
    "dev", "develop", "snapshot", "rolling", "next", "slim", "cuda", "ollama",
}

def _strip_inline_comment(val):
    in_s = in_d = False
    for i, ch in enumerate(val):
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif ch == "#" and not in_s and not in_d:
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
        items, buf = [], []
        in_s = in_d = False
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
        "images": [], "ports": [], "volumes": [], "env": {}, "env_files": [],
        "commands": [], "privileged": False, "network_modes": [], "pids": [],
        "ipcs": [], "utss": [], "security_opt": [], "cap_add": [],
    }
    if not path or not os.path.isfile(path):
        return info
    base_dir = os.path.dirname(os.path.abspath(path))
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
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
                section, section_indent = key, indent
                continue
            fl = _parse_flow_list(rest)
            if fl is not None:
                if key == "ports": info["ports"].extend(fl)
                elif key == "volumes": info["volumes"].extend(fl)
                elif key == "cap_add": info["cap_add"].extend(x.upper() for x in fl)
                elif key == "env_file": info["env_files"].extend(_extract_env_file_path(x) for x in fl)
                elif key == "security_opt": info["security_opt"].extend(x.lower() for x in fl)
                elif key == "command": info["commands"].extend(fl)
                elif key == "environment":
                    for item in fl:
                        if "=" in item:
                            k, v = item.split("=", 1); info["env"][_unquote(k)] = _unquote(v)
                        elif ":" in item:
                            k, v = item.split(":", 1); info["env"][_unquote(k)] = _unquote(v)
                section = None
                continue
            if key == "env_file":
                info["env_files"].append(_extract_env_file_path(rest)); section = None; continue
            if key == "command":
                try: info["commands"].extend(shlex.split(_unquote(rest)))
                except ValueError: info["commands"].extend(_unquote(rest).split())
                section = None; continue

        if stripped.startswith("image:"):
            info["images"].append(_unquote(stripped.split(":", 1)[1])); continue
        if stripped.lower().startswith("privileged:") and _unquote(stripped.split(":", 1)[1]).lower() in ("true", "yes", "on", "1"):
            info["privileged"] = True; continue
        if stripped.startswith("network_mode:"):
            info["network_modes"].append(_unquote(stripped.split(":", 1)[1]).lower()); continue
        if stripped.startswith("pid:"):
            info["pids"].append(_unquote(stripped.split(":", 1)[1]).lower()); continue
        if stripped.startswith("ipc:"):
            info["ipcs"].append(_unquote(stripped.split(":", 1)[1]).lower()); continue
        if stripped.startswith("uts:"):
            info["utss"].append(_unquote(stripped.split(":", 1)[1]).lower()); continue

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
                    k, v = item.split("=", 1); info["env"][_unquote(k)] = _unquote(v)
                elif ":" in item:
                    k, v = item.split(":", 1); info["env"][_unquote(k)] = _unquote(v)
            elif ":" in stripped:
                k, v = stripped.split(":", 1); info["env"][_unquote(k)] = _unquote(v)
            elif "=" in stripped:
                k, v = stripped.split("=", 1); info["env"][_unquote(k)] = _unquote(v)

    merged = {}
    for ef in info["env_files"]:
        ef_path = ef if os.path.isabs(ef) else os.path.join(base_dir, ef)
        merged.update(parse_env_file(ef_path))
    merged.update(info["env"])
    info["env"] = merged
    return info

def has_digest(image_ref):
    return bool(re.search(r"@sha256:[0-9a-f]{64}(?:$|\s)", (image_ref or "").strip(), re.I))

def extract_image_tag(image_ref):
    ref = (image_ref or "").split("@", 1)[0]
    ls, lc = ref.rfind("/"), ref.rfind(":")
    return ref[lc + 1:] if lc > ls else ""

def is_floating_tag(tag):
    t = (tag or "").strip().lower()
    return (not t) or (t in _FLOATING_TAGS)

def parse_semver(tag):
    t = (tag or "").strip()
    m = re.match(r"^(?:v|release[-_]?|ver[-_]?)?(\d+)\.(\d+)(?:\.(\d+))?(?:[-._](alpha|beta|rc|dev|nightly|snapshot)[._-]?(\d+)?)?", t, re.I)
    if not m:
        return None
    maj, mn, pat = int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)
    pre_rank, pre_num = 4, 0
    if m.group(4):
        pre_map = {"dev": 0, "nightly": 0, "snapshot": 0, "alpha": 1, "beta": 2, "rc": 3}
        pre_rank = pre_map[m.group(4).lower()]
        pre_num = int(m.group(5) or 0)
    return (maj, mn, pat, pre_rank, pre_num)

def is_truthy(val, default=False):
    if val is None or str(val).strip() == "": return default
    return str(val).strip().lower() in ("true", "1", "yes", "on")

def is_falsy(val, default=False):
    if val is None or str(val).strip() == "": return default
    return str(val).strip().lower() in ("false", "0", "no", "off")

def is_public_port_binding(port_spec):
    spec = port_spec.split("/", 1)[0].strip()
    if spec.startswith("["):
        end = spec.find("]")
        if end != -1:
            return spec[1:end] in ("", "::", "0.0.0.0")
    parts = spec.split(":")
    return True if len(parts) <= 2 else parts[0] in ("", "0.0.0.0", "*")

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
    if len(set(val)) < 8 or Counter(val).most_common(1)[0][1] / len(val) >= 0.45:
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
    dangerous_caps = {"SYS_ADMIN", "ALL", "SYS_PTRACE", "NET_ADMIN", "DAC_OVERRIDE", "SYS_MODULE", "BPF", "PERFMON", "SYS_RAWIO", "SETUID", "SETGID"}
    for cap in compose_info.get("cap_add", []):
        norm = cap.upper()[4:] if cap.upper().startswith("CAP_") else cap.upper()
        if norm in dangerous_caps:
            findings.append((f"{rule_prefix}-ESC4", "CRITICAL", f"Dangerous Linux capability added: {cap}."))
    for vol in compose_info.get("volumes", []):
        vlow = vol.lower().strip()
        if any(sock in vlow for sock in ("docker.sock", "podman.sock", "containerd.sock")):
            findings.append((f"{rule_prefix}-ESC5", "CRITICAL", f"Container runtime socket mounted into container ({vol}); enables host takeover."))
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
            "tool": {"driver": {"name": tool_name, "version": "1.0.0", "rules": list(rules_by_id.values())}},
            "results": [{"ruleId": f["rule_id"], "level": level_map.get(f["severity"], "warning"), "message": {"text": f["message"]}} for f in findings]
        }]
    }

def audit(env_path=None, compose_path=None):
    env = parse_env_file(env_path) if env_path else {}
    ci = parse_compose_basic(compose_path) if compose_path else {}
    env.update(ci.get("env", {}))
    findings = []
    add = lambda r, s, m: findings.append({"rule_id": r, "severity": s, "message": m})

    for img in ci.get("images", []):
        if "penpot" in img.lower():
            tag = extract_image_tag(img)
            if has_digest(img) and is_floating_tag(tag):
                continue
            ver = parse_semver(tag)
            if is_floating_tag(tag) or (ver is None and not has_digest(img)):
                add("PENPOT-001", "HIGH", f"Unpinned or floating Penpot image '{img}'; pin >= 2.11.0 (CVE-2026-105694 / GHSA-4mmc-j8rh-74pf, CVE-2026-111497 / GHSA-9wg6-cgj3-jccq).")
            elif ver is not None and ver < (2, 11, 0, 4, 0):
                add("PENPOT-001", "CRITICAL", f"Vulnerable Penpot image '{img}' (< 2.11.0); affected by SVG sanitizer bypass & Brotli advisories.")

    if is_weak_secret(env.get("PENPOT_SECRET_KEY", ""), 32):
        add("PENPOT-002", "CRITICAL", "Missing or weak PENPOT_SECRET_KEY (<32 chars) compromises Penpot token/session signing.")
    flags = {f.strip().lower() for f in env.get("PENPOT_FLAGS", "").split() if f.strip()}
    if "enable-registration" in flags and "disable-registration" not in flags:
        add("PENPOT-003", "HIGH", "PENPOT_FLAGS enables open registration (enable-registration), expanding cross-tenant import & SVG XSS attack surface.")
    if "disable-secure-session-cookies" in flags:
        add("PENPOT-004", "HIGH", "PENPOT_FLAGS includes disable-secure-session-cookies; session cookies may leak over plaintext HTTP.")
    if env.get("PENPOT_PUBLIC_URI", "").strip().lower().startswith("http://"):
        add("PENPOT-005", "MEDIUM", "PENPOT_PUBLIC_URI uses plaintext http:// instead of https://.")
    for p in ci.get("ports", []):
        if is_public_port_binding(p) and extract_container_port(p) in ("80", "8080", "9001"):
            add("PENPOT-006", "MEDIUM", f"Penpot HTTP port bound publicly ({p}) without reverse-proxy loopback restriction.")
    for rid, sev, msg in check_container_escape(ci, "PENPOT"):
        add(rid, sev, msg)
    return {"tool": "penpot-auditor", "findings": findings, "sarif": to_sarif("penpot-auditor", findings)}

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--env", default=None)
    ap.add_argument("--compose", default=None)
    ap.add_argument("--sarif", action="store_true")
    args = ap.parse_args()
    res = audit(args.env, args.compose)
    print(json.dumps(res["sarif"] if args.sarif else res["findings"], indent=2))
