#!/usr/bin/env python3
"""Offline .env / .env.example schema drift, duplicate key & secret entropy guard (V2)."""
from __future__ import annotations
import argparse
import json
import math
import re
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

SECRET_KEY_RE = re.compile(r"(SECRET|TOKEN|API_?KEY|PASSWORD|PASSWD|PRIVATE_KEY|AUTH|CREDENTIAL|ACCESS_KEY)", re.I)
PLACEHOLDER_RE = re.compile(r"^(?:your[_-]?|change[_-]?me|replace[_-]?me|example|dummy|placeholder|xxx+|<\s*[A-Z0-9_ -]+\s*>|\$\{[A-Z0-9_.-]+\})$", re.I)

TOKEN_PATTERNS = [
    ("AWS_ACCESS_KEY", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("GITHUB_PAT", re.compile(r"(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}")),
    ("OPENAI_OR_ANTHROPIC_KEY", re.compile(r"sk-(?:ant-|proj-)?[A-Za-z0-9_-]{20,}")),
    ("SLACK_TOKEN", re.compile(r"xox[baprs]-[0-9A-Za-z-]{10,}")),
    ("JWT_TOKEN", re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
]


@dataclass
class EnvIssue:
    code: str
    severity: str
    file: str
    line: int
    key: str
    message: str
    redacted_sample: Optional[str] = None


def shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    counts = Counter(s)
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


def redact(val: str) -> str:
    if len(val) <= 6:
        return "***"
    return f"{val[:3]}***{val[-3:]}"


def parse_dotenv(text: str, filename: str = ".env") -> Tuple[Dict[str, Tuple[int, str]], List[EnvIssue]]:
    entries: Dict[str, Tuple[int, str]] = {}
    issues: List[EnvIssue] = []

    for idx, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            issues.append(EnvIssue("ENV001", "MEDIUM", filename, idx, "", "Malformed line without '=' separator."))
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val_raw = val.strip()

        if key in entries:
            prev_line = entries[key][0]
            issues.append(EnvIssue("ENV002", "HIGH", filename, idx, key, f"Duplicate key '{key}' (previously on line {prev_line})."))

        is_quoted = (len(val_raw) >= 2 and val_raw[0] == val_raw[-1] and val_raw[0] in ("'", '"'))
        if not is_quoted:
            if " " in val_raw or "#" in val_raw:
                issues.append(EnvIssue("ENV003", "MEDIUM", filename, idx, key, "Unquoted value contains spaces or '#' comment."))
            # Strip inline comment before entropy/secret analysis
            val_clean = re.split(r"\s+#", val_raw, maxsplit=1)[0].strip()
        else:
            val_clean = val_raw[1:-1]

        entries[key] = (idx, val_clean)

        if val_clean:
            # Always run structured token patterns even if wrapped in <...> or ${...}
            matched_token = None
            for tok_name, pat in TOKEN_PATTERNS:
                if pat.search(val_clean):
                    matched_token = tok_name
                    break
            if matched_token:
                issues.append(EnvIssue(
                    "SEC001", "CRITICAL", filename, idx, key,
                    f"Matched structured secret pattern ({matched_token}) in '{key}'.",
                    redacted_sample=redact(val_clean),
                ))
            elif (not PLACEHOLDER_RE.match(val_clean)) and SECRET_KEY_RE.search(key) and len(val_clean) >= 16 and shannon_entropy(val_clean) >= 3.6:
                issues.append(EnvIssue(
                    "SEC002", "HIGH", filename, idx, key,
                    f"High-entropy value (H={shannon_entropy(val_clean):.2f}) on sensitive key '{key}'.",
                    redacted_sample=redact(val_clean),
                ))

    return entries, issues


def compare_schema(env_entries, example_entries, env_file: str, example_file: str) -> List[EnvIssue]:
    issues: List[EnvIssue] = []
    for k, (line, _) in example_entries.items():
        if k not in env_entries:
            issues.append(EnvIssue("DRIFT001", "HIGH", env_file, 0, k, f"Missing required key '{k}' declared in {example_file}:{line}."))
    for k, (line, _) in env_entries.items():
        if k not in example_entries:
            issues.append(EnvIssue("DRIFT002", "MEDIUM", env_file, line, k, f"Undocumented key '{k}' absent from {example_file}."))
    return issues


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=".env schema drift, duplicate key & redacted secret scanner")
    ap.add_argument("env_file")
    ap.add_argument("--example")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    args = ap.parse_args(argv)

    env_entries, issues = parse_dotenv(Path(args.env_file).read_text(encoding="utf-8"), args.env_file)
    if args.example:
        ex_entries, ex_issues = parse_dotenv(Path(args.example).read_text(encoding="utf-8"), args.example)
        issues.extend([i for i in ex_issues if i.code in ("SEC001", "ENV002")])
        issues.extend(compare_schema(env_entries, ex_entries, args.env_file, args.example))

    if args.format == "json":
        print(json.dumps({"issues": [asdict(i) for i in issues]}, indent=2))
    else:
        for i in issues:
            extra = f" [{i.redacted_sample}]" if i.redacted_sample else ""
            print(f"[{i.severity}] {i.code} {i.file}:{i.line} {i.key} — {i.message}{extra}")
    return 1 if any(i.severity in ("HIGH", "CRITICAL") for i in issues) else 0


if __name__ == "__main__":
    raise SystemExit(main())
