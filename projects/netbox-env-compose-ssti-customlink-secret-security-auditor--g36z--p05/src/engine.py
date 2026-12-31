import json, math, re, shlex
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import yaml

SEVERITY_RANK = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
SARIF_LEVEL = {"LOW": "note", "MEDIUM": "warning", "HIGH": "error", "CRITICAL": "error"}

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

@dataclass
class ServiceInfo:
    name: str
    file: str
    image: str = ""
    image_line: int = 1
    ports: List[Tuple[str, int]] = field(default_factory=list)
    env: Dict[str, Tuple[str, int]] = field(default_factory=dict)
    cmd_tokens: List[Tuple[str, int]] = field(default_factory=list)

def strip_inline_comment(val: str) -> str:
    s = val.strip()
    in_s = False; in_d = False
    for i, ch in enumerate(s):
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif ch == "#" and not in_s and not in_d and (i == 0 or s[i - 1].isspace()):
            return s[:i].strip()
    return s

def extract_image_tag(image_ref: str) -> Optional[str]:
    ref = strip_inline_comment(image_ref).strip("'\"")
    base = ref.split("@", 1)[0]
    last = base.rsplit("/", 1)[-1]
    if ":" not in last:
        return None
    return last.split(":", 1)[1]

def is_floating_or_unverifiable_tag(image_ref: str) -> bool:
    ref = strip_inline_comment(image_ref).strip("'\"")
    tag = extract_image_tag(ref)
    if tag is None:
        return True  # untagged or digest-only without version tag
    low = tag.lower()
    if low in ("", "latest", "edge", "nightly", "main", "master", "dev", "beta", "stable", "rolling", "canary", "snapshot"):
        return True
    if any(tok in low for tok in ("latest", "nightly", "rolling", "canary", "snapshot")):
        return True
    return parse_semver(tag) is None

def parse_semver(tag: str) -> Optional[Tuple[int, int, int, int, int, Tuple]]:
    """Returns (maj, min, pat, bld, is_stable, prerelease_tuple). Prerelease compares < stable."""
    t = tag.strip().lower()
    if "@" in t:
        t = t.split("@", 1)[0]
    m = re.match(r"^v?(\d+)\.(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:-([a-z0-9._-]+))?", t)
    if not m:
        return None
    nums = tuple(int(g) if g is not None else 0 for g in m.groups()[:4])
    pre_raw = m.group(5)
    if pre_raw and not re.match(r"^ls\d+$", pre_raw):
        parts = tuple((0, int(p)) if p.isdigit() else (1, p) for p in re.split(r"[.-]", pre_raw))
        return (*nums, 0, parts)
    return (*nums, 1, ())

def shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    counts = {}
    for ch in s:
        counts[ch] = counts.get(ch, 0) + 1
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())

def is_weak_secret(val: str, min_len: int = 32) -> bool:
    v = strip_inline_comment(val).strip("'\"")
    if not v:
        return False
    # Check ${VAR:-default} fallback value
    m_def = re.match(r"^\$\{[^}:]+:?-([^}]+)\}$", v)
    if m_def:
        v = m_def.group(1).strip("'\"")
    elif v.startswith("${") and v.endswith("}"):
        return False
    if len(v) < min_len:
        return True
    low = v.lower()
    bad = ("changeme", "secret", "password", "default", "replace", "example", "123456", "insecure", "dummy")
    if any(b in low for b in bad):
        return True
    return shannon_entropy(v) < 3.0

def parse_env_file(path: Path) -> Dict[str, Tuple[str, int]]:
    out = {}
    for idx, line in enumerate(path.read_text(errors="ignore").splitlines(), 1):
        s = strip_inline_comment(line)
        if not s or "=" not in s:
            continue
        if s.startswith("export "):
            s = s[7:].strip()
        k, v = s.split("=", 1)
        out[k.strip().strip("'\"")] = (v.strip().strip("'\""), idx)
    return out

def _find_line(lines: List[str], needle: str, default: int = 1) -> int:
    for idx, ln in enumerate(lines, 1):
        if needle in ln:
            return idx
    return default

def _flatten_cmd(val, line_no: int) -> List[Tuple[str, int]]:
    if isinstance(val, list):
        return [(str(x), line_no) for x in val]
    if isinstance(val, str):
        try:
            return [(tok, line_no) for tok in shlex.split(val)]
        except ValueError:
            return [(tok, line_no) for tok in val.split()]
    return []

def parse_compose_services(path: Path) -> List[ServiceInfo]:
    raw_text = path.read_text(errors="ignore")
    lines = raw_text.splitlines()
    try:
        doc = yaml.safe_load(raw_text)
    except Exception:
        return []
    if not isinstance(doc, dict):
        return []
    svcs_dict = doc.get("services")
    if not isinstance(svcs_dict, dict):
        return []
    result: List[ServiceInfo] = []
    for svc_name, cfg in svcs_dict.items():
        if not isinstance(cfg, dict):
            continue
        info = ServiceInfo(name=str(svc_name), file=str(path))
        img = cfg.get("image")
        if isinstance(img, str):
            info.image = img.strip()
            info.image_line = _find_line(lines, info.image, 1)
        ports_cfg = cfg.get("ports") or []
        if isinstance(ports_cfg, list):
            for p_item in ports_cfg:
                if isinstance(p_item, (str, int)):
                    ps = str(p_item).strip()
                    info.ports.append((ps, _find_line(lines, ps, info.image_line)))
                elif isinstance(p_item, dict):
                    hip = str(p_item.get("host_ip", "0.0.0.0"))
                    pub = str(p_item.get("published", ""))
                    tgt = str(p_item.get("target", ""))
                    spec = f"{hip}:{pub}:{tgt}"
                    ln = _find_line(lines, pub if pub else tgt, info.image_line)
                    info.ports.append((spec, ln))
        env_cfg = cfg.get("environment")
        if isinstance(env_cfg, list):
            for item in env_cfg:
                s = str(item)
                if "=" in s:
                    k, v = s.split("=", 1)
                    k = k.strip().strip("'\"")
                    info.env[k] = (v.strip().strip("'\""), _find_line(lines, k, info.image_line))
        elif isinstance(env_cfg, dict):
            for k, v in env_cfg.items():
                ks = str(k).strip().strip("'\"")
                vs = "" if v is None else str(v).strip()
                info.env[ks] = (vs, _find_line(lines, ks, info.image_line))
        for field_name in ("command", "entrypoint"):
            if field_name in cfg and cfg[field_name] is not None:
                ln = _find_line(lines, f"{field_name}:", info.image_line)
                info.cmd_tokens.extend(_flatten_cmd(cfg[field_name], ln))
        result.append(info)
    return result

def is_public_port(port_spec: str) -> bool:
    s = port_spec.strip().strip("'\"")
    if s.startswith(("127.0.0.1:", "[::1]:", "localhost:")):
        return False
    return ":" in s

def to_sarif(tool_name: str, findings: List[Finding]) -> dict:
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "2.0.0"}},
            "results": [{
                "ruleId": f.rule_id,
                "level": SARIF_LEVEL.get(f.severity, "warning"),
                "message": {"text": f"{f.title} — {f.evidence}"},
                "locations": [{"physicalLocation": {"artifactLocation": {"uri": f.file}, "region": {"startLine": max(1, f.line)}}}],
            } for f in findings],
        }],
    }

def render_text(tool_name: str, findings: List[Finding]) -> str:
    lines = [f"=== {tool_name} ({len(findings)} findings) ==="]
    for f in findings:
        lines.append(f"[{f.severity}] {f.rule_id} ({f.file}:{f.line}) {f.title} — {f.evidence}")
    return "\n".join(lines)

def compute_exit_code(findings: List[Finding], fail_on: Optional[str]) -> int:
    if not fail_on:
        return 0
    thresh = SEVERITY_RANK.get(fail_on.upper(), 3)
    return 2 if any(SEVERITY_RANK.get(f.severity, 0) >= thresh for f in findings) else 0
