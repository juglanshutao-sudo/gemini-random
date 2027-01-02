"""Hardened zero-dependency offline config/Compose/PHP parser & SARIF 2.1.0 emitter (V2)."""
from __future__ import annotations
from dataclasses import dataclass, asdict
import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse

SEV_RANK = {"INFO": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
SARIF_LEVEL = {"INFO": "note", "LOW": "note", "MEDIUM": "warning", "HIGH": "error", "CRITICAL": "error"}
FLOATING_TAGS = {"latest", "master", "main", "nightly", "edge", "dev", "develop", "stable", "beta"}


@dataclass
class Finding:
    rule_id: str
    severity: str
    title: str
    file: str
    line: int
    evidence: str
    remediation: str
    cve: Optional[str] = None


def strip_yaml_comment(line: str) -> str:
    in_s = in_d = False
    for idx, ch in enumerate(line):
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif ch == "#" and not in_s and not in_d:
            if idx == 0 or line[idx - 1].isspace():
                return line[:idx]
    return line


def strip_php_comments(text: str) -> str:
    """Strip /* ... */, // ..., and # ... comments outside PHP string literals while preserving newlines."""
    out: List[str] = []
    i, n = 0, len(text)
    in_s = in_d = False
    while i < n:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""
        if in_s:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(nxt); i += 2; continue
            if ch == "'":
                in_s = False
            i += 1
        elif in_d:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(nxt); i += 2; continue
            if ch == '"':
                in_d = False
            i += 1
        else:
            if ch == "'":
                in_s = True; out.append(ch); i += 1
            elif ch == '"':
                in_d = True; out.append(ch); i += 1
            elif ch == "/" and nxt == "*":
                i += 2
                while i < n and not (text[i] == "*" and i + 1 < n and text[i + 1] == "/"):
                    if text[i] == "\n":
                        out.append("\n")
                    i += 1
                i += 2
            elif (ch == "/" and nxt == "/") or ch == "#":
                while i < n and text[i] != "\n":
                    i += 1
            else:
                out.append(ch); i += 1
    return "".join(out)


def parse_env_file(path: Path) -> Dict[str, Tuple[str, int]]:
    out: Dict[str, Tuple[str, int]] = {}
    with path.open("r", encoding="utf-8", errors="ignore") as f:
        for lineno, raw in enumerate(f, 1):
            s = raw.strip()
            if not s or s.startswith("#"):
                continue
            if s.startswith("export "):
                s = s[7:].strip()
            if "=" not in s:
                continue
            k, v = s.split("=", 1)
            k = k.strip()
            v = strip_yaml_comment(v).strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
                v = v[1:-1]
            out[k] = (v, lineno)
    return out


def parse_compose_file(path: Path) -> Tuple[List[Tuple[str, int]], List[Tuple[str, int]], Dict[str, Tuple[str, int]]]:
    images: List[Tuple[str, int]] = []
    ports: List[Tuple[str, int]] = []
    inline_env: Dict[str, Tuple[str, int]] = {}
    in_env = False
    env_indent = 0
    in_ports = False
    ports_indent = 0
    pending_long_port: Optional[Dict[str, str]] = None
    pending_long_ln = 0

    def _flush_long_port():
        nonlocal pending_long_port, pending_long_ln
        if pending_long_port and "published" in pending_long_port:
            hip = pending_long_port.get("host_ip", "")
            pub = pending_long_port["published"]
            tgt = pending_long_port.get("target", pub)
            spec = f"{hip}:{pub}:{tgt}" if hip else f"{pub}:{tgt}"
            ports.append((spec, pending_long_ln))
        pending_long_port = None

    with path.open("r", encoding="utf-8", errors="ignore") as f:
        for lineno, raw in enumerate(f, 1):
            clean = strip_yaml_comment(raw).rstrip()
            if not clean.strip():
                continue
            indent = len(clean) - len(clean.lstrip(" "))
            s = clean.strip()
            if in_env and indent <= env_indent:
                in_env = False
            if in_ports and indent <= ports_indent:
                _flush_long_port()
                in_ports = False
            m_img = re.match(r"^image\s*:\s*(.+)$", s)
            if m_img:
                val = m_img.group(1).strip().strip("'\"")
                images.append((val, lineno))
                continue
            if re.match(r"^environment\s*:$", s):
                in_env = True; env_indent = indent; continue
            m_ports_flow = re.match(r"^ports\s*:\s*\[(.*)\]$", s)
            if m_ports_flow:
                for item in m_ports_flow.group(1).split(","):
                    it = item.strip().strip("'\"")
                    if it:
                        ports.append((it, lineno))
                continue
            if re.match(r"^ports\s*:$", s):
                in_ports = True; ports_indent = indent; continue
            if in_env:
                if s.startswith("- "):
                    item = s[2:].strip().strip("'\"")
                    if "=" in item:
                        ek, ev = item.split("=", 1)
                        inline_env[ek.strip()] = (ev.strip().strip("'\""), lineno)
                elif ":" in s:
                    ek, ev = s.split(":", 1)
                    inline_env[ek.strip()] = (ev.strip().strip("'\""), lineno)
            elif in_ports:
                if s.startswith("- "):
                    _flush_long_port()
                    body = s[2:].strip()
                    if ":" in body and any(k in body for k in ("target:", "published:", "host_ip:")):
                        pending_long_port = {}
                        pending_long_ln = lineno
                        for part in body.strip("{}").split(","):
                            if ":" in part:
                                pk, pv = part.split(":", 1)
                                pending_long_port[pk.strip()] = pv.strip().strip("'\"")
                    else:
                        ports.append((body.strip("'\""), lineno))
                elif pending_long_port is not None and ":" in s:
                    pk, pv = s.split(":", 1)
                    pending_long_port[pk.strip()] = pv.strip().strip("'\"")
    _flush_long_port()
    return images, ports, inline_env


def split_image_ref(image: str) -> Tuple[str, str, bool]:
    has_digest = "@sha256:" in image
    no_digest = image.split("@", 1)[0]
    last_slash = no_digest.rfind("/")
    last_colon = no_digest.rfind(":")
    if last_colon > last_slash:
        return no_digest[:last_colon], no_digest[last_colon + 1 :], has_digest
    return no_digest, "latest", has_digest


def is_floating_tag(tag: str, has_digest: bool) -> bool:
    if has_digest:
        return False
    return tag.strip().lower() in FLOATING_TAGS


def parse_semver(tag: str) -> Optional[Tuple[Tuple[int, ...], int]]:
    m = re.match(r"^v?(\d+(?:\.\d+){1,3})(?:-([A-Za-z0-9.]+))?", tag.strip())
    if not m:
        return None
    nums = tuple(int(x) for x in m.group(1).split("."))
    suffix = (m.group(2) or "").lower()
    # Treat alpha/beta/rc/dev/pre/snapshot as prerelease (< final); distro tags like -ls123 are build metadata (= final)
    is_prerelease = bool(re.match(r"^(alpha|beta|rc|dev|pre|snapshot)", suffix))
    is_final = 0 if is_prerelease else 1
    return nums, is_final


def semver_lt(tag: str, fixed: Tuple[int, ...]) -> Optional[bool]:
    parsed = parse_semver(tag)
    if parsed is None:
        return None
    nums, is_final = parsed
    pad = max(len(nums), len(fixed))
    a = nums + (0,) * (pad - len(nums))
    b = fixed + (0,) * (pad - len(fixed))
    if a != b:
        return a < b
    return is_final == 0


def semver_ge(tag: str, lower: Tuple[int, ...]) -> Optional[bool]:
    lt = semver_lt(tag, lower)
    return None if lt is None else (not lt)


def is_public_port(port_spec: str) -> bool:
    s = port_spec.strip().strip("'\"")
    if s.startswith("127.0.0.1:") or s.startswith("localhost:") or s.startswith("[::1]:"):
        return False
    if s.startswith("0.0.0.0:") or s.startswith("[::]:") or re.match(r"^\d+:\d+", s):
        return True
    return False


def is_weak_secret(val: str) -> bool:
    v = val.strip()
    low = v.lower()
    if any(tok in low for tok in ("changeme", "replace_me", "your_secret_here", "unguessable", "super secret")):
        return True
    if low in ("secret", "default", "password", "test"):
        return True
    if len(v) < 24 or len(set(v)) < 8:
        return True
    return False


def is_localhost_url(url: str) -> bool:
    try:
        host = (urlparse(url).hostname or "").lower()
    except Exception:
        return False
    return host in ("localhost", "127.0.0.1", "::1")


def to_sarif(tool_name: str, findings: List[Finding], root: Path) -> dict:
    rules_map = {}
    results = []
    for f in findings:
        if f.rule_id not in rules_map:
            rule_obj = {
                "id": f.rule_id,
                "name": f.title,
                "shortDescription": {"text": f.title},
                "defaultConfiguration": {"level": SARIF_LEVEL.get(f.severity, "warning")},
            }
            if f.cve:
                rule_obj["properties"] = {"cve": f.cve}
            rules_map[f.rule_id] = rule_obj
        try:
            rel_uri = Path(f.file).resolve().relative_to(root.resolve()).as_posix()
        except Exception:
            rel_uri = Path(f.file).resolve().as_uri()
        results.append({
            "ruleId": f.rule_id,
            "level": SARIF_LEVEL.get(f.severity, "warning"),
            "message": {"text": f"{f.title}: {f.evidence} | Remediation: {f.remediation}"},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": rel_uri},
                    "region": {"startLine": max(1, f.line)},
                }
            }],
        })
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "2.0.0", "rules": list(rules_map.values())}},
            "results": results,
        }],
    }


def format_report(tool_name: str, findings: List[Finding], fmt: str, root: Path) -> str:
    if fmt == "json":
        return json.dumps([asdict(f) for f in findings], indent=2, ensure_ascii=False)
    if fmt == "sarif":
        return json.dumps(to_sarif(tool_name, findings, root), indent=2, ensure_ascii=False)
    lines = [f"=== {tool_name} ({len(findings)} findings) ==="]
    for f in findings:
        lines.append(f"[{f.severity}] {f.rule_id} ({f.file}:{f.line}) {f.title} — {f.evidence}")
    return "\n".join(lines)


def check_fail_on(findings: List[Finding], fail_on: Optional[str]) -> int:
    if not fail_on:
        return 0
    thresh = SEV_RANK.get(fail_on.upper(), 99)
    return 1 if any(SEV_RANK.get(f.severity, 0) >= thresh for f in findings) else 0
