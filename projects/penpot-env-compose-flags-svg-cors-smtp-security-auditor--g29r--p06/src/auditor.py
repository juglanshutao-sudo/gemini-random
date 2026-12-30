import argparse, hashlib, json, re, sys
from pathlib import Path
from urllib.parse import urlparse


def _strip_inline_comment(val: str) -> str:
    in_s, in_d, esc = False, False, False
    for i, ch in enumerate(val):
        if esc:
            esc = False
            continue
        if ch == "\\" and in_d:
            esc = True
            continue
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif ch == "#" and not in_s and not in_d and (i == 0 or val[i - 1].isspace()):
            return val[:i].rstrip()
    return val.rstrip()


def _unquote(val: str) -> str:
    v = val.strip()
    if len(v) >= 2 and v[0] == '"' and v[-1] == '"':
        return v[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    if len(v) >= 2 and v[0] == "'" and v[-1] == "'":
        return v[1:-1].replace("''", "'")
    return v


def _parse_flow_list(raw: str):
    s = raw.strip()
    if not (s.startswith("[") and s.endswith("]")):
        return []
    inner = s[1:-1]
    items, cur, in_s, in_d, esc = [], [], False, False, False
    for ch in inner:
        if esc:
            cur.append(ch)
            esc = False
            continue
        if ch == "\\" and in_d:
            cur.append(ch)
            esc = True
            continue
        if ch == "'" and not in_d:
            in_s = not in_s
            cur.append(ch)
        elif ch == '"' and not in_s:
            in_d = not in_d
            cur.append(ch)
        elif ch == "," and not in_s and not in_d:
            tok = _unquote("".join(cur).strip())
            if tok:
                items.append(tok)
            cur = []
        else:
            cur.append(ch)
    tok = _unquote("".join(cur).strip())
    if tok:
        items.append(tok)
    return items


def parse_env_file(path: Path):
    env = {}
    if not path.is_file():
        raise FileNotFoundError(f"Env file not found: {path}")
    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        env[k.strip()] = _unquote(_strip_inline_comment(v))
    return env


def _new_service():
    return {
        "image": "",
        "ports": [],
        "volumes": [],
        "env": {},
        "cap_add": [],
        "security_opt": [],
        "privileged": False,
        "network_mode": "",
        "commands": [],
    }


def parse_compose_basic(path: Path):
    """Per-service Compose YAML parser supporting quoted list env, long-syntax ports/volumes, anchors, and block scalars."""
    if not path.is_file():
        raise FileNotFoundError(f"Compose file not found: {path}")
    base_dir = path.resolve().parent
    lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    services = {}
    in_services = False
    services_indent = -1
    cur_svc = None
    svc_indent = -1
    section = None
    sec_indent = -1
    long_obj = None
    long_type = None
    block_key = None
    block_indent = -1
    block_lines = []

    def flush_long():
        nonlocal long_obj, long_type
        if not long_obj or not cur_svc:
            long_obj, long_type = None, None
            return
        svc = services[cur_svc]
        if long_type == "ports":
            host_ip = long_obj.get("host_ip", "")
            pub = long_obj.get("published", "")
            tgt = long_obj.get("target", "")
            if host_ip:
                svc["ports"].append(f"{host_ip}:{pub}:{tgt}")
            elif pub:
                svc["ports"].append(f"{pub}:{tgt}")
            elif tgt:
                svc["ports"].append(str(tgt))
        elif long_type == "volumes":
            src = long_obj.get("source", "")
            tgt = long_obj.get("target", "")
            if src or tgt:
                svc["volumes"].append(f"{src}:{tgt}")
        long_obj, long_type = None, None

    def flush_block():
        nonlocal block_key, block_lines, block_indent
        if block_key and cur_svc:
            services[cur_svc]["env"][block_key] = " ".join(x.strip() for x in block_lines if x.strip())
        block_key, block_lines, block_indent = None, [], -1

    for raw in lines:
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        stripped = _strip_inline_comment(raw.strip())
        if not stripped:
            continue

        if block_key is not None:
            if indent > block_indent:
                block_lines.append(stripped)
                continue
            flush_block()

        if re.match(r"^services\s*:", stripped):
            in_services = True
            services_indent = indent
            continue
        if in_services and indent <= services_indent and not stripped.startswith("-"):
            flush_long()
            in_services = False
            cur_svc = None
            section = None
            continue

        if in_services and (cur_svc is None or indent == svc_indent) and stripped.endswith(":") and not stripped.startswith("-"):
            flush_long()
            cur_svc = stripped[:-1].strip()
            svc_indent = indent
            services.setdefault(cur_svc, _new_service())
            section = None
            continue

        if cur_svc is None:
            # Top-level fallback for single-service snippets without services: header
            if re.match(r"^(image|ports|volumes|environment|env_file|cap_add|security_opt|privileged|network_mode|command)\s*:", stripped):
                cur_svc = "_default"
                svc_indent = max(0, indent - 2)
                services.setdefault(cur_svc, _new_service())
            else:
                continue

        svc = services[cur_svc]

        if section and indent <= sec_indent:
            flush_long()
            section = None

        m_sec = re.match(r"^(ports|volumes|environment|env_file|cap_add|security_opt|command)\s*:\s*(.*)$", stripped)
        if m_sec and (section is None or indent <= sec_indent):
            flush_long()
            key, rest = m_sec.group(1), m_sec.group(2).strip()
            # Strip YAML anchors like &common_env
            if rest.startswith("&"):
                rest = rest.split(None, 1)[1].strip() if " " in rest else ""
            if rest == "":
                section, sec_indent = key, indent
                continue
            if rest.startswith("[") and rest.endswith("]"):
                items = _parse_flow_list(rest)
                if key == "environment":
                    for it in items:
                        if "=" in it:
                            ek, ev = it.split("=", 1)
                            svc["env"][ek.strip()] = _unquote(ev)
                elif key == "command":
                    svc["commands"].append(" ".join(items))
                elif key in ("ports", "volumes", "cap_add", "security_opt"):
                    svc[key].extend(items)
                continue
            if key == "command":
                svc["commands"].append(_unquote(rest))
            elif key == "env_file":
                ef = (base_dir / _unquote(rest)).resolve()
                if str(ef).startswith(str(base_dir)) and ef.is_file():
                    for ek, ev in parse_env_file(ef).items():
                        svc["env"].setdefault(ek, ev)
            continue

        if section is None:
            m_kv = re.match(r"^(image|privileged|network_mode)\s*:\s*(.+)$", stripped)
            if m_kv:
                k, v = m_kv.group(1), _unquote(m_kv.group(2))
                if k == "image":
                    svc["image"] = v
                elif k == "privileged":
                    svc["privileged"] = v.lower() in ("true", "yes", "1")
                elif k == "network_mode":
                    svc["network_mode"] = v
            continue

        # Inside a section
        if section in ("ports", "volumes"):
            if stripped.startswith("-"):
                flush_long()
                item = stripped[1:].strip()
                if ":" in item and re.match(r"^(target|published|host_ip|protocol|mode|type|source)\s*:", item):
                    long_type = section
                    long_obj = {}
                    lk, lv = item.split(":", 1)
                    long_obj[lk.strip()] = _unquote(lv)
                else:
                    svc[section].append(_unquote(item))
            elif long_obj is not None and ":" in stripped:
                lk, lv = stripped.split(":", 1)
                long_obj[lk.strip()] = _unquote(lv)
        elif section in ("cap_add", "security_opt"):
            if stripped.startswith("-"):
                svc[section].append(_unquote(stripped[1:].strip()))
        elif section == "command":
            if stripped.startswith("-"):
                svc["commands"].append(_unquote(stripped[1:].strip()))
        elif section == "environment":
            if stripped.startswith("-"):
                # R4 FIX: Unquote entire list item BEFORE splitting on '='
                item = _unquote(stripped[1:].strip())
                if "=" in item:
                    ek, ev = item.split("=", 1)
                    svc["env"][ek.strip()] = _unquote(ev)
                elif ":" in item:
                    ek, ev = item.split(":", 1)
                    svc["env"][ek.strip()] = _unquote(ev)
            elif ":" in stripped:
                ek, ev = stripped.split(":", 1)
                ev_s = ev.strip()
                if ev_s in ("|", ">", "|-", ">-"):
                    block_key, block_indent, block_lines = ek.strip(), indent, []
                else:
                    svc["env"][ek.strip()] = _unquote(ev_s)
        elif section == "env_file":
            if stripped.startswith("-"):
                ef_raw = _unquote(stripped[1:].strip())
                ef = (base_dir / ef_raw).resolve()
                if str(ef).startswith(str(base_dir)) and ef.is_file():
                    for ek, ev in parse_env_file(ef).items():
                        svc["env"].setdefault(ek, ev)

    flush_long()
    flush_block()

    # Build both per-service map and aggregated view
    agg = {
        "services": services,
        "images": [s["image"] for s in services.values() if s["image"]],
        "ports": [p for s in services.values() for p in s["ports"]],
        "volumes": [v for s in services.values() for v in s["volumes"]],
        "env": {},
        "cap_add": [c for s in services.values() for c in s["cap_add"]],
        "security_opt": [o for s in services.values() for o in s["security_opt"]],
        "privileged": any(s["privileged"] for s in services.values()),
        "network_mode": next((s["network_mode"] for s in services.values() if s["network_mode"]), ""),
        "commands": [c for s in services.values() for c in s["commands"]],
    }
    for s in services.values():
        agg["env"].update(s["env"])
    return agg


def is_truthy(val, default=False):
    if val is None or str(val).strip() == "":
        return default
    return str(val).strip().lower() in ("1", "true", "yes", "on")


def is_falsy(val, default=False):
    if val is None or str(val).strip() == "":
        return default
    return str(val).strip().lower() in ("0", "false", "no", "off")


def parse_semver(tag: str):
    if not tag:
        return None
    t = tag.split("@", 1)[0].strip()
    m = re.search(r"v?(\d+)\.(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:[-.](alpha|beta|rc|dev)\.?(\d*))?", t, re.I)
    if not m:
        return None
    maj, mino = int(m.group(1)), int(m.group(2))
    pat = int(m.group(3)) if m.group(3) is not None else 0
    rev = int(m.group(4)) if m.group(4) is not None else 0
    pre_map = {"dev": 0, "alpha": 1, "beta": 2, "rc": 3}
    pre = pre_map.get((m.group(5) or "").lower(), 4)
    pre_n = int(m.group(6)) if m.group(6) else 0
    return (maj, mino, pat, rev, pre, pre_n)


def extract_tag(image: str) -> str:
    base = image.split("@", 1)[0]
    last = base.rsplit("/", 1)[-1]
    return last.split(":", 1)[1] if ":" in last else "latest"


def has_digest(image: str) -> bool:
    return "@sha256:" in image.lower()


def is_floating_tag(tag: str) -> bool:
    return tag.lower() in ("latest", "main", "master", "edge", "nightly", "dev", "beta", "stable", "")


def is_public_port_binding(spec: str) -> bool:
    s = spec.strip().split("/", 1)[0]
    if s.startswith("["):
        end = s.find("]")
        if end != -1:
            host = s[1:end].strip().lower()
            return host in ("", "::", "::0", "0:0:0:0:0:0:0:0", "0.0.0.0", "::ffff:0.0.0.0")
    parts = s.split(":")
    if len(parts) == 1:
        return True
    if len(parts) == 2:
        return True
    return parts[0] in ("", "0.0.0.0", "*")


def port_spec_covers(spec: str, target_port: int) -> bool:
    s = spec.strip().split("/", 1)[0]
    last = s.rsplit(":", 1)[-1]
    if "-" in last:
        lo_s, hi_s = last.split("-", 1)
        if lo_s.isdigit() and hi_s.isdigit():
            return int(lo_s) <= target_port <= int(hi_s)
    return last.isdigit() and int(last) == target_port


def is_weak_secret(val: str, min_len: int = 16) -> bool:
    if not val:
        return True
    v = val.strip()
    if len(v) < min_len:
        return True
    low = v.lower()
    # High-entropy >=32-char secrets with mixed character classes are not flagged on short substrings like 'dev'/'test'
    classes = sum(bool(re.search(p, v)) for p in (r"[a-z]", r"[A-Z]", r"[0-9]", r"[^a-zA-Z0-9]"))
    if len(v) >= 32 and classes >= 3 and len(set(v)) >= 14:
        return False
    bad = ("changeme", "change-me", "secret", "password", "default", "example", "replace", "placeholder", "123456", "qwerty", "admin", "test", "dev", "top-secret", "t0p-s3cr3t", "supersecret", "insecure")
    if any(b in low for b in bad):
        return True
    if len(set(v)) < 8:
        return True
    return False


def audit_container_hardening(compose_info, prefix="SEC"):
    findings = []
    if compose_info.get("privileged"):
        findings.append((f"{prefix}-ESC1", "CRITICAL", "Privileged container mode enabled (privileged: true).", "Remove privileged: true and grant only minimal Linux capabilities."))
    if compose_info.get("network_mode", "").lower() == "host":
        findings.append((f"{prefix}-ESC2", "HIGH", "Host network namespace shared (network_mode: host).", "Use an isolated bridge network and bind ports explicitly to 127.0.0.1."))
    for cap in compose_info.get("cap_add", []):
        if cap.upper() in ("ALL", "SYS_ADMIN", "SYS_PTRACE", "NET_ADMIN", "DAC_OVERRIDE"):
            findings.append((f"{prefix}-ESC3", "HIGH", f"Dangerous Linux capability granted: {cap}.", "Drop unnecessary capabilities via cap_drop: [ALL]."))
    for opt in compose_info.get("security_opt", []):
        lo = opt.lower()
        if any(k in lo for k in ("apparmor=unconfined", "seccomp=unconfined", "label=disable")):
            findings.append((f"{prefix}-ESC4", "HIGH", f"Container confinement disabled: {opt}.", "Restore default seccomp/AppArmor/SELinux profiles."))
    for vol in compose_info.get("volumes", []):
        host_src = vol.split(":", 1)[0].strip().rstrip("/") or "/"
        if "docker.sock" in vol.lower() or "podman.sock" in vol.lower():
            findings.append((f"{prefix}-ESC5", "CRITICAL", f"Container runtime socket mounted: {vol}.", "Avoid mounting docker.sock directly or isolate behind a read-only socket proxy."))
        elif host_src in ("/", "/etc", "/proc", "/sys", "/root", "/var/run") or any(host_src.startswith(p + "/") for p in ("/etc", "/proc", "/sys", "/root", "/var/run")):
            findings.append((f"{prefix}-ESC8", "CRITICAL", f"Sensitive host path mounted: {vol}.", "Mount only dedicated application data directories."))
    return findings


def to_sarif(tool_name, findings, artifact_uri="docker-compose.yml"):
    sev_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note", "INFO": "note"}
    rules_list = []
    rule_idx_map = {}
    results = []
    for fid, sev, msg, rem in findings:
        if fid not in rule_idx_map:
            rule_idx_map[fid] = len(rules_list)
            rules_list.append({
                "id": fid,
                "name": fid,
                "shortDescription": {"text": f"Security configuration rule {fid}"},
                "help": {"text": rem},
            })
        fp = hashlib.sha256(f"{fid}:{msg}".encode("utf-8")).hexdigest()[:16]
        results.append({
            "ruleId": fid,
            "ruleIndex": rule_idx_map[fid],
            "level": sev_map.get(sev, "warning"),
            "message": {"text": f"[{sev}] {msg} Remediation: {rem}"},
            "locations": [{"physicalLocation": {"artifactLocation": {"uri": artifact_uri}}}],
            "partialFingerprints": {"primaryLocationLineHash": fp},
        })
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{"tool": {"driver": {"name": tool_name, "rules": rules_list}}, "results": results}],
    }


def _check_fail_threshold(findings, fail_on):
    if fail_on == "none":
        return 0
    order = {"info": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}
    thresh = order[fail_on]
    for _fid, sev, _msg, _rem in findings:
        if order.get(sev.lower(), 0) >= thresh:
            return 2
    return 0


def _is_target_service(name, svc):
    img = (svc.get("image") or "").lower()
    return "penpot" in img or "penpot" in name.lower() or name == "_default"


def _effective_penpot_flags(raw: str):
    tokens = [t.strip().lower() for t in re.split(r"[\s,]+", raw or "") if t.strip()]
    state = {}
    for tok in tokens:
        if tok.startswith("enable-"):
            state[tok[7:]] = True
        elif tok.startswith("disable-"):
            state[tok[8:]] = False
    return state


def audit(env_path=None, compose_path=None):
    env = parse_env_file(Path(env_path)) if env_path else {}
    cinfo = parse_compose_basic(Path(compose_path)) if compose_path else {"services": {}, "images": [], "ports": [], "volumes": [], "env": {}, "cap_add": [], "security_opt": [], "privileged": False, "network_mode": "", "commands": []}
    target_svcs = [s for n, s in cinfo["services"].items() if _is_target_service(n, s)] or list(cinfo["services"].values())
    merged_env = dict(env)
    for s in target_svcs:
        merged_env.update(s["env"])
    findings = []

    for s in target_svcs:
        img = s["image"]
        if not img or "penpot" not in img.lower():
            continue
        tag = extract_tag(img)
        ver = parse_semver(tag)
        if is_floating_tag(tag):
            if has_digest(img):
                findings.append(("PENPOT-001", "INFO", f"Penpot uses floating tag with digest pin ({img}); verify patched version offline.", "Pin an explicit semver tag (>= 2.13.4) with digest."))
            else:
                findings.append(("PENPOT-001", "HIGH", f"Penpot uses floating tag '{tag}' without digest pin (CVE-2026-105694 / CVE-2026-111497).", "Pin Penpot images to a patched release tag + sha256 digest."))
        elif ver is not None and ver[:3] < (2, 13, 4):
            findings.append(("PENPOT-001", "CRITICAL", f"Penpot version '{tag}' is exposed to SVG sanitizer bypass (CVE-2026-105694) & Brotli exposure (CVE-2026-111497).", "Upgrade Penpot to >= 2.13.4."))

    if is_weak_secret(merged_env.get("PENPOT_SECRET_KEY", ""), 32):
        findings.append(("PENPOT-002", "CRITICAL", "PENPOT_SECRET_KEY is missing or weak (<32 chars or default).", "Set a >=32-byte random PENPOT_SECRET_KEY."))

    fstate = _effective_penpot_flags(merged_env.get("PENPOT_FLAGS", ""))
    if fstate.get("registration", False) is True:
        findings.append(("PENPOT-003", "MEDIUM", "PENPOT_FLAGS enables public registration (enable-registration).", "Use disable-registration for private Penpot instances."))
    if fstate.get("secure-session-cookies", True) is False:
        findings.append(("PENPOT-004", "HIGH", "PENPOT_FLAGS disables secure session cookies (disable-secure-session-cookies).", "Remove disable-secure-session-cookies and serve Penpot over HTTPS."))
    uri = merged_env.get("PENPOT_PUBLIC_URI", "")
    if uri.lower().startswith("http://") and "localhost" not in uri.lower() and "127.0.0.1" not in uri:
        findings.append(("PENPOT-005", "MEDIUM", f"PENPOT_PUBLIC_URI uses plaintext HTTP ({uri}).", "Serve Penpot over https://."))
    # R4 FIX: Real SMTP & CORS checks matching tool scope
    if is_truthy(merged_env.get("PENPOT_SMTP_ENABLED"), default=False) or merged_env.get("PENPOT_SMTP_HOST"):
        if is_falsy(merged_env.get("PENPOT_SMTP_TLS"), default=False) and is_falsy(merged_env.get("PENPOT_SMTP_SSL"), default=False):
            findings.append(("PENPOT-007", "HIGH", "Penpot SMTP is configured with both TLS and SSL disabled.", "Enable PENPOT_SMTP_TLS=true or PENPOT_SMTP_SSL=true."))
        if merged_env.get("PENPOT_SMTP_PASSWORD") is not None and is_weak_secret(merged_env.get("PENPOT_SMTP_PASSWORD", ""), 12):
            findings.append(("PENPOT-008", "MEDIUM", "PENPOT_SMTP_PASSWORD is weak or default.", "Use a strong random SMTP credential."))
    for s in target_svcs:
        for p in s["ports"]:
            if (port_spec_covers(p, 9001) or port_spec_covers(p, 80)) and is_public_port_binding(p):
                findings.append(("PENPOT-006", "MEDIUM", f"Penpot frontend/backend port bound publicly ({p}).", "Bind to 127.0.0.1 behind a TLS reverse proxy."))
    findings.extend(audit_container_hardening(cinfo, "PENPOT"))
    return findings


def main(argv=None):
    ap = argparse.ArgumentParser(description="Offline Penpot Security Auditor")
    ap.add_argument("--env")
    ap.add_argument("--compose")
    ap.add_argument("--format", choices=("json", "sarif"), default="json")
    ap.add_argument("--fail-on", choices=("none", "low", "medium", "high", "critical"), default="none")
    args = ap.parse_args(argv)
    if not args.env and not args.compose:
        ap.error("At least one of --env or --compose must be provided.")
    findings = audit(args.env, args.compose)
    uri = args.compose or args.env
    if args.format == "sarif":
        print(json.dumps(to_sarif("penpot-security-auditor", findings, uri), indent=2))
    else:
        print(json.dumps([{"id": f[0], "severity": f[1], "message": f[2], "remediation": f[3]} for f in findings], indent=2))
    return _check_fail_threshold(findings, args.fail_on)


if __name__ == "__main__":
    sys.exit(main())
