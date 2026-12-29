#!/usr/bin/env python3
"""EnvGuard — Zero-dependency .env / .env.example linter, drift & code-reference checker,
secret leak detector, and SARIF 2.1.0 reporter.
Addresses real-world gaps:
- Preserves `export KEY=VAL` prefix on --fix (dotenv-linter#966)
- Supports multiline double-quoted values (dotenv-linter#442)
- Cross-checks code references (os.environ, os.getenv, process.env) against .env.example
- Detects high-entropy / provider secret leaks + NEXT_PUBLIC_ secret exposure
- Emits SARIF 2.1.0 JSON for GitHub Code Scanning
"""
from __future__ import annotations
import argparse, json, math, pathlib, re, sys
from dataclasses import dataclass, asdict

SECRET_PATTERNS = [
    ("SEC001", "AWS Access Key ID", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("SEC002", "GitHub Personal Access Token", re.compile(r"gh[pousr]_[A-Za-z0-9_]{24,}")),
    ("SEC003", "Stripe Live Secret Key", re.compile(r"sk_live_[A-Za-z0-9]{16,}")),
    ("SEC004", "Private Key Header", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
]
SENSITIVE_KEY_HINTS = ("SECRET", "TOKEN", "PASSWORD", "PRIVATE_KEY", "API_KEY", "AUTH")
PUBLIC_PREFIXES = ("NEXT_PUBLIC_", "VITE_", "REACT_APP_", "PUBLIC_")
CODE_ENV_RE = re.compile(
    r"""(?:os\.environ(?:\.get)?\s*[\(\[]\s*['"]([A-Z][A-Z0-9_]{1,})['"]|"""
    r"""os\.getenv\s*\(\s*['"]([A-Z][A-Z0-9_]{1,})['"]|"""
    r"""process\.env\.([A-Z][A-Z0-9_]{1,})|"""
    r"""process\.env\[\s*['"]([A-Z][A-Z0-9_]{1,})['"]\s*\])"""
)


@dataclass
class Finding:
    rule_id: str
    severity: str  # error | warning
    file: str
    line: int
    key: str
    message: str


def shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    freq = {}
    for ch in s:
        freq[ch] = freq.get(ch, 0) + 1
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in freq.values())


def _parse_double_quoted_single(val_raw: str) -> tuple[str, bool]:
    buf, i, n = [], 1, len(val_raw)
    while i < n:
        ch = val_raw[i]
        if ch == "\\" and i + 1 < n:
            nxt = val_raw[i + 1]
            buf.append({"n": "\n", "t": "\t", '"': '"', "\\": "\\"}.get(nxt, nxt))
            i += 2; continue
        if ch == '"':
            rest = val_raw[i + 1:].strip()
            if rest == "" or rest.startswith("#"):
                return "".join(buf), True
        buf.append(ch); i += 1
    return "".join(buf), False

def rewrite_env_preserving_export(entries: list[dict]) -> str:
    lines = []
    for e in entries:
        pref = "export " if e.get("has_export") else ""
        val = e["value"]
        if e.get("quoted") or "\n" in val or "#" in val:
            esc = val.replace('\\', '\\\\').replace('"', '\\"')
            lines.append(f'{pref}{e["key"]}="{esc}"')
        else:
            lines.append(f'{pref}{e["key"]}={val}')
    return "\n".join(lines) + "\n"

def parse_dotenv(path: pathlib.Path) -> tuple[list[dict], list[Finding]]:
    """Parser supporting `export` prefix and multiline double-quoted values."""
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    entries = []
    findings = []
    seen = {}
    i = 0
    while i < len(lines):
        raw = lines[i]
        lineno = i + 1
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue
        has_export = False
        body = stripped
        if body.startswith("export "):
            has_export = True
            body = body[len("export "):].lstrip()
        if "=" not in body:
            findings.append(Finding("SYN001", "error", str(path), lineno, "", f"Missing '=' delimiter: {stripped[:40]}"))
            i += 1
            continue
        key, val = body.split("=", 1)
        key = key.strip()
        val_raw = val.strip()
        if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", key):
            findings.append(Finding("SYN002", "error", str(path), lineno, key, f"Invalid env key syntax: {key}"))
        if key in seen:
            findings.append(Finding("DUP001", "warning", str(path), lineno, key, f"Duplicate key '{key}' (first seen on line {seen[key]})"))
        else:
            seen[key] = lineno

        # V2 state-machine double-quote + inline comment + multiline handling (fixes dotenv-linter#442)
        if val_raw.startswith('"'):
            parsed_v, closed_one = _parse_double_quoted_single(val_raw)
            quoted = True
            if closed_one:
                val_clean = parsed_v
            else:
                buf = [val_raw[1:]]
                closed = False
                i += 1
                while i < len(lines):
                    part = lines[i]
                    m_end = re.search(r'(?<!\\)"\s*(?:#.*)?$', part)
                    if m_end:
                        buf.append(part[:m_end.start()])
                        closed = True
                        break
                    buf.append(part)
                    i += 1
                if not closed:
                    findings.append(Finding("SYN003", "error", str(path), lineno, key, f"Unterminated multiline quote for '{key}'"))
                val_clean = "\n".join(buf)
        elif val_raw.startswith("'") and val_raw.endswith("'"):
            val_clean = val_raw[1:-1]
            quoted = True
        else:
            # Strip inline comment
            if " #" in val_raw:
                val_raw = val_raw.split(" #", 1)[0].strip()
            val_clean = val_raw
            quoted = False

        entries.append({
            "key": key, "value": val_clean, "line": lineno,
            "has_export": has_export, "quoted": quoted,
        })
        i += 1
    return entries, findings


def scan_secrets(entries: list[dict], path: pathlib.Path, is_example: bool) -> list[Finding]:
    findings = []
    for e in entries:
        key, val, line = e["key"], e["value"], e["line"]
        # Public build-time prefix with sensitive name
        if any(key.startswith(p) for p in PUBLIC_PREFIXES) and any(h in key.upper() for h in SENSITIVE_KEY_HINTS):
            findings.append(Finding("PUB001", "error", str(path), line, key, f"Sensitive key '{key}' exposed with client-bundle prefix"))
        if not val or val.upper() in ("CHANGEME", "YOUR_KEY_HERE", "REPLACE_ME", "EXAMPLE", "DUMMY", "TODO"):
            continue
        for rid, label, pat in SECRET_PATTERNS:
            if pat.search(val):
                findings.append(Finding(rid, "error", str(path), line, key, f"Detected {label} in '{key}'"))
        # High entropy check on sensitive keys (especially inside .env.example!)
        if any(h in key.upper() for h in SENSITIVE_KEY_HINTS) and len(val) >= 20 and shannon_entropy(val) >= 3.8:
            sev = "error" if is_example else "warning"
            findings.append(Finding("SEC005", sev, str(path), line, key, f"High-entropy secret value ({shannon_entropy(val):.2f} bits/char) in '{key}'"))
    return findings


def scan_code_refs(root: pathlib.Path) -> dict[str, list[tuple[str, int]]]:
    refs: dict[str, list[tuple[str, int]]] = {}
    for ext in ("*.py", "*.js", "*.ts", "*.tsx", "*.jsx"):
        for fp in root.rglob(ext):
            if any(part in (".git", "node_modules", "__pycache__", "venv") for part in fp.parts):
                continue
            try:
                for lineno, line in enumerate(fp.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
                    for m in CODE_ENV_RE.finditer(line):
                        k = next(g for g in m.groups() if g)
                        refs.setdefault(k, []).append((str(fp.relative_to(root)), lineno))
            except OSError:
                continue
    return refs


def to_sarif(findings: list[Finding]) -> dict:
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {"driver": {"name": "EnvGuard", "version": "1.0.0"}},
            "results": [{
                "ruleId": f.rule_id,
                "level": "error" if f.severity == "error" else "warning",
                "message": {"text": f.message},
                "locations": [{
                    "physicalLocation": {
                        "artifactLocation": {"uri": f.file},
                        "region": {"startLine": f.line}
                    }
                }]
            } for f in findings]
        }]
    }


def analyze_project(root: pathlib.Path, env_file: pathlib.Path | None, example_file: pathlib.Path | None, fix_example: bool = False) -> dict:
    findings: list[Finding] = []
    env_entries, ex_entries = [], []
    if env_file and env_file.exists():
        env_entries, f1 = parse_dotenv(env_file)
        findings.extend(f1)
        findings.extend(scan_secrets(env_entries, env_file, is_example=False))
    if example_file and example_file.exists():
        ex_entries, f2 = parse_dotenv(example_file)
        findings.extend(f2)
        findings.extend(scan_secrets(ex_entries, example_file, is_example=True))

    env_keys = {e["key"]: e for e in env_entries}
    ex_keys = {e["key"]: e for e in ex_entries}

    # Drift between .env and .env.example
    if env_file and env_file.exists() and example_file and example_file.exists():
        for k, e in env_keys.items():
            if k not in ex_keys:
                findings.append(Finding("DRF001", "warning", str(env_file), e["line"], k, f"Key '{k}' present in {env_file.name} but missing from {example_file.name}"))
        for k, e in ex_keys.items():
            if k not in env_keys:
                findings.append(Finding("DRF002", "error", str(example_file), e["line"], k, f"Required key '{k}' in {example_file.name} missing from {env_file.name}"))

    # Code reference cross-check
    code_refs = scan_code_refs(root)
    known = set(ex_keys.keys()) | set(env_keys.keys())
    for k, locs in sorted(code_refs.items()):
        if k not in known:
            rel_file, ln = locs[0]
            findings.append(Finding("REF001", "warning", rel_file, ln, k, f"Code references env var '{k}' not declared in .env.example/.env"))

    # Optional --fix-example preserving `export` prefix (fixes dotenv-linter#966)
    added_keys = []
    if fix_example and example_file and example_file.exists():
        missing = [k for k in sorted(set(env_keys.keys()) | set(code_refs.keys())) if k not in ex_keys]
        if missing:
            with example_file.open("a", encoding="utf-8") as fh:
                fh.write("\n# Added by EnvGuard --fix-example\n")
                for k in missing:
                    prefix = "export " if (k in env_keys and env_keys[k]["has_export"]) else ""
                    fh.write(f"{prefix}{k}=CHANGEME\n")
                    added_keys.append(k)

    return {
        "findings": [asdict(f) for f in findings],
        "error_count": sum(1 for f in findings if f.severity == "error"),
        "warning_count": sum(1 for f in findings if f.severity == "warning"),
        "added_to_example": added_keys,
        "sarif": to_sarif(findings),
    }


def main():
    p = argparse.ArgumentParser(description="EnvGuard .env drift & secret linter")
    p.add_argument("root", type=pathlib.Path)
    p.add_argument("--env", type=pathlib.Path, default=None)
    p.add_argument("--example", type=pathlib.Path, default=None)
    p.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    p.add_argument("--fix-example", action="store_true")
    p.add_argument("--out", type=pathlib.Path, default=None)
    args = p.parse_args()

    env_f = args.env or (args.root / ".env")
    ex_f = args.example or (args.root / ".env.example")
    res = analyze_project(args.root, env_f, ex_f, fix_example=args.fix_example)

    if args.format == "sarif":
        out_str = json.dumps(res["sarif"], indent=2)
    elif args.format == "json":
        out_str = json.dumps({k: v for k, v in res.items() if k != "sarif"}, indent=2)
    else:
        lines = [f"[{f['severity'].upper():7s}] {f['rule_id']} {f['file']}:{f['line']} ({f['key']}) - {f['message']}" for f in res["findings"]]
        lines.append(f"Summary: {res['error_count']} errors, {res['warning_count']} warnings.")
        out_str = "\n".join(lines)

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(out_str + "\n", encoding="utf-8")
    else:
        print(out_str)
    sys.exit(1 if res["error_count"] > 0 else 0)


if __name__ == "__main__":
    main()
