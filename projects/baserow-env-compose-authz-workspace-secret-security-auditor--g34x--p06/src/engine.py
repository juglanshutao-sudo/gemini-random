"""Hardened offline static configuration & deployment security auditor engine."""
from __future__ import annotations
import json
import os
import re
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Tuple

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


def parse_semver(tag: str) -> Optional[Tuple[int, int, int]]:
    """Extract (major, minor, patch) from a Docker image tag or version string."""
    t = tag.strip().lstrip("vV")
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?", t)
    if not m:
        return None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0))


def parse_env_file(path: str) -> List[Tuple[int, str, str]]:
    """Parse .env or key=value lines preserving 1-based line numbers."""
    out: List[Tuple[int, str, str]] = []
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for idx, raw in enumerate(f, 1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("export "):
                line = line[7:].strip()
            if "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip()
            # Strip inline comments outside quotes
            if v and v[0] in ('"', "'"):
                q = v[0]
                end = v.find(q, 1)
                v = v[1:end] if end != -1 else v[1:]
            else:
                if " #" in v:
                    v = v.split(" #", 1)[0].strip()
            out.append((idx, k, v))
    return out


def parse_compose_lines(path: str) -> List[Tuple[int, str]]:
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return [(idx, raw.rstrip("\n")) for idx, raw in enumerate(f, 1)]


def is_weak_secret(val: str, min_len: int = 24) -> bool:
    low = val.strip().lower()
    if not low or len(low) < min_len:
        return True
    if any(p in low for p in PLACEHOLDER_SECRETS):
        return True
    if len(set(low)) < 8:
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
                "properties": {"severity": f.severity, "cve": f.cve, "cwe": f.cwe},
            }
        results.append({
            "ruleId": f.rule_id,
            "level": SARIF_LEVEL.get(f.severity, "warning"),
            "message": {"text": f"{f.title}: {f.evidence} | Fix: {f.remediation}"},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": f.file},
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
