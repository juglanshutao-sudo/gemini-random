"""Hardened offline static configuration & deployment security auditor engine (V2: YAML env, prerelease semver, digest/port images, SARIF 2.1.0)."""
from __future__ import annotations
import math
import os
import re
from collections import Counter
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
from urllib.parse import quote

SEVERITY_RANK = {"INFO": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
SARIF_LEVEL = {"INFO": "note", "LOW": "note", "MEDIUM": "warning", "HIGH": "error", "CRITICAL": "error"}

PLACEHOLDER_SECRETS = {
    "changeme", "secret", "password", "admin", "default", "replace_me",
    "your-secret-key", "supersecret", "test", "example", "123456", "insecure",
}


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
    cwe: str = ""


def parse_semver(tag: str) -> Optional[Tuple[int, int, int, int, int]]:
    """Parse anchored SemVer with prerelease precedence: (major, minor, patch, is_final, pre_num).
    Final release has is_final=1; prerelease (-rc.1, -beta.2, -alpha) has is_final=0 so 0.27.2-rc.1 < 0.27.2.
    """
    t = tag.strip()
    m = re.match(r"^[vV]?(\d+)\.(\d+)(?:\.(\d+))?(?:-([0-9A-Za-z.-]+))?(?:\+.*)?$", t)
    if not m:
        return None
    maj, min_, pat = int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)
    pre = m.group(4)
    if pre is None:
        return (maj, min_, pat, 1, 0)
    num_m = re.search(r"(\d+)$", pre)
    pre_num = int(num_m.group(1)) if num_m else 0
    return (maj, min_, pat, 0, pre_num)


def version_tuple(maj: int, min_: int, pat: int) -> Tuple[int, int, int, int, int]:
    return (maj, min_, pat, 1, 0)


def parse_image_ref(img: str) -> Tuple[str, Optional[str], Optional[str]]:
    """Split Docker image into (repo, tag, digest), safely handling registry ports & @sha256 digests."""
    s = img.strip().strip("'\"")
    digest = None
    if "@" in s:
        s, digest = s.split("@", 1)
    last_slash = s.rfind("/")
    last_colon = s.rfind(":")
    if last_colon > last_slash:
        repo = s[:last_colon]
        tag = s[last_colon + 1:]
    else:
        repo = s
        tag = None
    return repo, tag, digest


def strip_yaml_comment(line: str) -> str:
    """Strip YAML comments outside single/double quotes."""
    in_s, in_d = False, False
    for i, ch in enumerate(line):
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif ch == "#" and not in_s and not in_d:
            if i == 0 or line[i - 1].isspace():
                return line[:i].rstrip()
    return line.rstrip()


def _strip_env_value(v: str) -> str:
    v = v.strip()
    if not v:
        return ""
    if v[0] in ("'", '"'):
        q = v[0]
        end = v.find(q, 1)
        return v[1:end] if end != -1 else v[1:]
    # Strip whitespace + # OR unspaced #comment
    v = re.split(r"\s*#", v, maxsplit=1)[0].strip()
    return v


def parse_env_entries(path: str) -> List[Tuple[int, str, str]]:
    """Parse key/value env vars from BOTH .env files AND docker-compose.yml inline environment: blocks (maps & lists)."""
    low = os.path.basename(path).lower()
    out: List[Tuple[int, str, str]] = []
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        raw_lines = f.readlines()

    if low.endswith((".yml", ".yaml")):
        in_env = False
        env_indent = -1
        for idx, raw in enumerate(raw_lines, 1):
            cleaned = strip_yaml_comment(raw)
            if not cleaned.strip():
                continue
            indent = len(cleaned) - len(cleaned.lstrip(" "))
            stripped = cleaned.strip()
            if re.match(r"^environment\s*:\s*$", stripped):
                in_env = True
                env_indent = indent
                continue
            if in_env:
                if indent <= env_indent:
                    in_env = False
                    continue
                # List form: - KEY=VAL or - "KEY=VAL"
                if stripped.startswith("-"):
                    item = stripped[1:].strip().strip("'\"")
                    if "=" in item:
                        k, v = item.split("=", 1)
                        out.append((idx, k.strip(), _strip_env_value(v)))
                elif ":" in stripped:
                    k, v = stripped.split(":", 1)
                    out.append((idx, k.strip().strip("'\""), _strip_env_value(v)))
        return out

    # Standard .env file
    for idx, raw in enumerate(raw_lines, 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        out.append((idx, k.strip(), _strip_env_value(v)))
    return out


def parse_compose_lines(path: str) -> List[Tuple[int, str]]:
    """Return (1-based line, comment-stripped text) for non-comment lines."""
    out: List[Tuple[int, str]] = []
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for idx, raw in enumerate(f, 1):
            cleaned = strip_yaml_comment(raw.rstrip("\n"))
            if cleaned.strip():
                out.append((idx, cleaned))
    return out


def _shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    counts = Counter(s)
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


def is_weak_secret(val: str, min_len: int = 24) -> bool:
    s = val.strip()
    low = s.lower()
    if not low or len(low) < min_len:
        return True
    if low in PLACEHOLDER_SECRETS:
        return True
    if len(set(low)) < 8:
        return True
    # Only flag placeholder substrings if entropy is low or length < 32
    if (_shannon_entropy(s) < 3.5 or len(s) < 32) and any(p in low for p in PLACEHOLDER_SECRETS):
        return True
    return False


def to_sarif(tool_name: str, version: str, findings: List[Finding]) -> Dict:
    rules_map = {}
    results = []
    for f in findings:
        if f.rule_id not in rules_map:
            rules_map[f.rule_id] = {
                "id": f.rule_id,
                "name": f.title,
                "shortDescription": {"text": f.title},
                "help": {"text": f.remediation},
                "defaultConfiguration": {"level": SARIF_LEVEL.get(f.severity, "warning")},
                "properties": {"severity": f.severity, "cve": f.cve, "cwe": f.cwe},
            }
        uri = quote(f.file.replace(os.sep, "/"), safe="/:.-_")
        results.append({
            "ruleId": f.rule_id,
            "level": SARIF_LEVEL.get(f.severity, "warning"),
            "message": {"text": f"{f.title}: {f.evidence} | Fix: {f.remediation}"},
            "properties": {"severity": f.severity, "cve": f.cve, "cwe": f.cwe},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": uri},
                    "region": {"startLine": max(1, f.line)},
                }
            }],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {
                "driver": {
                    "name": tool_name,
                    "version": version,
                    "rules": list(rules_map.values()),
                }
            },
            "results": results,
        }],
    }


def exit_code_for_findings(findings: List[Finding], fail_on: str) -> int:
    thresh = SEVERITY_RANK.get(fail_on.upper(), 3)
    for f in findings:
        if SEVERITY_RANK.get(f.severity, 0) >= thresh:
            return 2
    return 0


def collect_target_files(target: str) -> List[str]:
    if os.path.isfile(target):
        return [target]
    files = []
    for root, _, names in os.walk(target):
        for n in sorted(names):
            low = n.lower()
            if any(low.endswith(ext) for ext in (".env", ".yml", ".yaml", ".conf", ".php", ".json", ".toml", ".ini")) or low.startswith(".env") or "caddyfile" in low:
                files.append(os.path.join(root, n))
    return files
