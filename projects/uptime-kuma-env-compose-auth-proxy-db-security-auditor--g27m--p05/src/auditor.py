import json, os, re
from urllib.parse import urlparse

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
            v = v.strip().strip('"').strip("'")
            env[k] = v
    return env

def parse_compose_basic(path):
    info = {"images": [], "ports": [], "volumes": [], "env": {}, "env_files": [], "privileged": False, "network_mode": "", "pid": "", "cap_add": []}
    if not path or not os.path.isfile(path):
        return info
    base_dir = os.path.dirname(os.path.abspath(path))
    text = open(path, "r", encoding="utf-8", errors="replace").read()
    lines = text.splitlines()
    section = None
    for raw in lines:
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        if re.match(r"^(ports|volumes|environment|env_file|cap_add):\s*$", s):
            section = s[:-1]
            continue
        if s.startswith("image:"):
            info["images"].append(s.split(":", 1)[1].strip().strip('"').strip("'"))
            section = None
            continue
        if s.lower().startswith("privileged:") and s.split(":", 1)[1].strip().strip("'\"").lower() == "true":
            info["privileged"] = True
            section = None
            continue
        if s.startswith("network_mode:"):
            info["network_mode"] = s.split(":", 1)[1].strip().strip('"').strip("'").lower()
            section = None
            continue
        if s.startswith("pid:"):
            info["pid"] = s.split(":", 1)[1].strip().strip('"').strip("'").lower()
            section = None
            continue
        if s.startswith("env_file:") and not s.endswith(":"):
            ef = s.split(":", 1)[1].strip().strip('"').strip("'")
            info["env_files"].append(ef)
            section = None
            continue
        if indent <= 2 and s.endswith(":"):
            section = None
            continue
        if section == "ports" and s.startswith("-"):
            info["ports"].append(s[1:].strip().strip('"').strip("'"))
        elif section == "volumes" and s.startswith("-"):
            info["volumes"].append(s[1:].strip().strip('"').strip("'"))
        elif section == "cap_add" and s.startswith("-"):
            info["cap_add"].append(s[1:].strip().strip('"').strip("'").upper())
        elif section == "env_file" and s.startswith("-"):
            info["env_files"].append(s[1:].strip().strip('"').strip("'"))
        elif section == "environment":
            item = s[1:].strip() if s.startswith("-") else s
            if "=" in item:
                k, v = item.split("=", 1)
                info["env"][k.strip().strip('"').strip("'")] = v.strip().strip('"').strip("'")
            elif ":" in item:
                k, v = item.split(":", 1)
                info["env"][k.strip().strip('"').strip("'")] = v.strip().strip('"').strip("'")
    merged_env = {}
    for ef in info["env_files"]:
        ef_path = ef if os.path.isabs(ef) else os.path.join(base_dir, ef)
        merged_env.update(parse_env_file(ef_path))
    merged_env.update(info["env"])
    info["env"] = merged_env
    return info

def extract_image_tag(image_ref):
    ref = image_ref.split("@", 1)[0]
    last_slash = ref.rfind("/")
    last_colon = ref.rfind(":")
    if last_colon > last_slash:
        return ref[last_colon + 1:]
    return ""

def parse_semver(tag):
    m = re.search(r"v?(\d+)\.(\d+)(?:\.(\d+))?(?:[-.](alpha|beta|rc)\.?(\d+)?)?", tag or "", re.I)
    if not m:
        return None
    maj, mn, pat = int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)
    pre_rank = 3
    pre_num = 0
    if m.group(4):
        pre_rank = {"alpha": 0, "beta": 1, "rc": 2}[m.group(4).lower()]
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
        return True  # host_port:container_port binds 0.0.0.0
    host = parts[0]
    return host in ("", "0.0.0.0", "*")

def is_weak_secret(val, min_len=32):
    if not val or len(val) < min_len:
        return True
    low = val.lower()
    weak_tokens = ("changeme", "secret", "password", "example", "default", "replace", "123456", "test", "admin", "dev")
    if any(t in low for t in weak_tokens):
        return True
    if len(set(val)) < 8:
        return True
    return False

def check_container_escape(compose_info, rule_prefix):
    findings = []
    if compose_info.get("privileged"):
        findings.append((f"{rule_prefix}-ESC1", "CRITICAL", "Privileged container enabled (privileged: true) allows host escape."))
    if compose_info.get("network_mode") == "host":
        findings.append((f"{rule_prefix}-ESC2", "HIGH", "Host network mode exposes internal loopback services."))
    if compose_info.get("pid") == "host":
        findings.append((f"{rule_prefix}-ESC3", "HIGH", "Host PID namespace (pid: host) enables cross-container inspection."))
    for cap in compose_info.get("cap_add", []):
        if cap in ("SYS_ADMIN", "ALL", "SYS_PTRACE"):
            findings.append((f"{rule_prefix}-ESC4", "CRITICAL", f"Dangerous Linux capability added: {cap}."))
    for vol in compose_info.get("volumes", []):
        if "docker.sock" in vol:
            findings.append((f"{rule_prefix}-ESC5", "CRITICAL", f"Docker socket mounted into container ({vol}); even :ro allows secret/container inspection."))
    return findings

def to_sarif(tool_name, findings):
    level_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "1.0.0", "rules": [{"id": f["rule_id"], "shortDescription": {"text": f["message"]}} for f in findings]}},
            "results": [{"ruleId": f["rule_id"], "level": level_map.get(f["severity"], "warning"), "message": {"text": f["message"]}} for f in findings]
        }]
    }

def audit(env_path=None, compose_path=None):
    env = parse_env_file(env_path) if env_path else {}
    compose_info = parse_compose_basic(compose_path) if compose_path else {}
    merged = dict(compose_info.get("env", {}))
    merged.update(env)
    env = merged
    findings = []

    def add(rule_id, severity, message):
        findings.append({"rule_id": rule_id, "severity": severity, "message": message})

    for img in compose_info.get("images", []):
        if "uptime-kuma" in img.lower():
            tag = extract_image_tag(img)
            if not tag or tag.lower() == "latest":
                add("UKUMA-001", "HIGH", f"Unpinned or :latest image '{img}'; pin >= 2.2.0 (CVE-2026-32230 (GHSA-c7hf-c5p5-5g6h), CVE-2026-136135 (GHSA-wh5c-29mc-r779)).")
            else:
                ver = parse_semver(tag)
                if ver is not None and ver < (2, 2, 0, 3, 0):
                    add("UKUMA-001", "CRITICAL", f"Vulnerable image '{img}' (< 2.2.0); affected by CVE-2026-32230 (GHSA-c7hf-c5p5-5g6h), CVE-2026-136135 (GHSA-wh5c-29mc-r779).")

    if env.get("UPTIME_KUMA_DISABLE_FRAME_SAMEORIGIN", "").lower() in ("1", "true"):
        add("UKUMA-002", "MEDIUM", "UPTIME_KUMA_DISABLE_FRAME_SAMEORIGIN=true weakens clickjacking protection.")
    if env.get("UPTIME_KUMA_TRUST_PROXY", "").lower() in ("1", "true", "*"):
        add("UKUMA-003", "HIGH", "Overly broad UPTIME_KUMA_TRUST_PROXY enables IP spoofing and rate-limit bypass.")
    if env.get("UPTIME_KUMA_DB_TYPE", "").lower() in ("mariadb", "mysql") and is_weak_secret(env.get("UPTIME_KUMA_DB_PASSWORD", ""), 16):
        add("UKUMA-004", "HIGH", "Weak or missing UPTIME_KUMA_DB_PASSWORD for external database.")
    for p in compose_info.get("ports", []):
        if is_public_port_binding(p) and "3001" in p:
            add("UKUMA-005", "MEDIUM", f"Uptime Kuma port 3001 bound publicly ({p}) without reverse-proxy loopback restriction.")

    for rid, sev, msg in check_container_escape(compose_info, "UKUMA"):
        add(rid, sev, msg)

    return {"tool": "uptime-kuma-auditor", "findings": findings, "sarif": to_sarif("uptime-kuma-auditor", findings)}

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--env", default=None)
    ap.add_argument("--compose", default=None)
    ap.add_argument("--sarif", action="store_true")
    args = ap.parse_args()
    res = audit(args.env, args.compose)
    print(json.dumps(res["sarif"] if args.sarif else res["findings"], indent=2))
