import json, math, re
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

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

def parse_semver(tag: str) -> Optional[Tuple[int, int, int, int]]:
    t = tag.strip().lower()
    if "@" in t:
        t = t.split("@", 1)[0]
    m = re.match(r"^v?(\d+)\.(\d+)(?:\.(\d+))?(?:\.(\d+))?", t)
    if not m:
        return None
    return tuple(int(g) if g is not None else 0 for g in m.groups())

def is_floating_tag(image_ref: str) -> bool:
    ref = image_ref.strip().strip("'\"")
    if "@" in ref:
        return False
    last = ref.rsplit("/", 1)[-1]
    if ":" not in last:
        return True
    tag = last.split(":", 1)[1].lower()
    return tag in ("latest", "edge", "nightly", "main", "master", "dev", "beta", "stable", "")

def shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    counts = {}
    for ch in s:
        counts[ch] = counts.get(ch, 0) + 1
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())

def is_weak_secret(val: str, min_len: int = 32) -> bool:
    v = val.strip().strip("'\"")
    if not v or v.startswith("${"):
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
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        out[k.strip()] = (v.strip().strip("'\""), idx)
    return out

def parse_compose_basic(path: Path):
    lines = path.read_text(errors="ignore").splitlines()
    images, ports, env_vars, commands = [], [], {}, []
    in_ports = False
    in_env = False
    cur_long_port = {}
    for idx, raw in enumerate(lines, 1):
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip())
        if re.match(r"^ports\s*:", s):
            in_ports = True; in_env = False; cur_long_port = {}; continue
        if re.match(r"^environment\s*:", s):
            in_env = True; in_ports = False; continue
        if indent <= 4 and re.match(r"^[a-zA-Z0-9_-]+\s*:", s) and not s.startswith("-"):
            if cur_long_port:
                ports.append((f"{cur_long_port.get('host_ip', '0.0.0.0')}:{cur_long_port.get('published', '')}:{cur_long_port.get('target', '')}", cur_long_port.get("line", idx)))
                cur_long_port = {}
            in_ports = False; in_env = False
        m_img = re.match(r"^image\s*:\s*['\"]?([^\s'\"]+)", s)
        if m_img:
            images.append((m_img.group(1), idx))
        m_cmd = re.match(r"^command\s*:\s*(.+)$", s)
        if m_cmd:
            commands.append((m_cmd.group(1), idx))
        if in_ports:
            if s.startswith("-"):
                item = s[1:].strip().strip("'\"")
                if ":" in item and not item.startswith("target:") and not item.startswith("published:"):
                    ports.append((item, idx))
                elif "target:" in item or "published:" in item:
                    if cur_long_port:
                        ports.append((f"{cur_long_port.get('host_ip', '0.0.0.0')}:{cur_long_port.get('published', '')}:{cur_long_port.get('target', '')}", cur_long_port.get("line", idx)))
                    cur_long_port = {"line": idx}
                    k, v = item.split(":", 1)
                    cur_long_port[k.strip()] = v.strip().strip("'\"")
            elif ":" in s:
                k, v = s.split(":", 1)
                if k.strip() in ("target", "published", "host_ip"):
                    cur_long_port[k.strip()] = v.strip().strip("'\"")
        if in_env:
            if s.startswith("-"):
                item = s[1:].strip().strip("'\"")
                if "=" in item:
                    k, v = item.split("=", 1)
                    env_vars[k.strip()] = (v.strip().strip("'\""), idx)
            elif ":" in s:
                k, v = s.split(":", 1)
                env_vars[k.strip()] = (v.strip().strip("'\""), idx)
    if cur_long_port:
        ports.append((f"{cur_long_port.get('host_ip', '0.0.0.0')}:{cur_long_port.get('published', '')}:{cur_long_port.get('target', '')}", cur_long_port.get("line", len(lines))))
    return images, ports, env_vars, commands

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
            "tool": {"driver": {"name": tool_name, "version": "1.0.0"}},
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
