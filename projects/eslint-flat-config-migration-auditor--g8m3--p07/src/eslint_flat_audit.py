"""ESLint v9 Flat Config (eslint.config.*) & legacy .eslintrc migration/pitfall auditor."""
from __future__ import annotations

import argparse
import json
import os
import re
from dataclasses import asdict, dataclass


@dataclass
class Finding:
    rule_id: str
    severity: str
    file: str
    line: int
    message: str


LEGACY_FILES = (
    ".eslintrc", ".eslintrc.js", ".eslintrc.cjs", ".eslintrc.json",
    ".eslintrc.yml", ".eslintrc.yaml", ".eslintignore",
)
FLAT_FILES = ("eslint.config.js", "eslint.config.mjs", "eslint.config.cjs", "eslint.config.ts")


def audit_flat_config_text(text: str, filename: str = "eslint.config.mjs") -> list[Finding]:
    findings: list[Finding] = []
    lines = text.splitlines()

    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("//") or stripped.startswith("*"):
            continue
        if re.search(r"\bplugins\s*:\s*\[", line):
            findings.append(Finding("ESL001", "CRITICAL", filename, idx, "Flat config 'plugins' must be an object map { name: pluginObj }, not an array of strings (eslint#18926)."))
        if re.search(r"\benv\s*:\s*\{", line):
            findings.append(Finding("ESL002", "HIGH", filename, idx, "Legacy 'env' key is invalid in flat config; use 'languageOptions: { globals: ... }'."))
        if re.search(r"\broot\s*:\s*true\b", line):
            findings.append(Finding("ESL003", "MEDIUM", filename, idx, "Legacy 'root: true' is removed in flat config (flat configs never cascade upward)."))
        if re.search(r"\boverrides\s*:\s*\[", line):
            findings.append(Finding("ESL004", "HIGH", filename, idx, "Legacy 'overrides' array is invalid in flat config; emit separate config objects with 'files'."))
        if re.search(r"\bparserOptions\s*:\s*\{", line) and "languageOptions" not in "\n".join(lines[max(0, idx - 6):idx]):
            findings.append(Finding("ESL005", "HIGH", filename, idx, "Top-level 'parserOptions' must be nested inside 'languageOptions: { parserOptions: ... }'."))
        if re.search(r"\bextends\s*:\s*\[", line) and "defineConfig" not in text and "tseslint.config" not in text:
            findings.append(Finding("ESL006", "HIGH", filename, idx, "Legacy 'extends' used outside defineConfig()/tseslint.config(); spread imported config arrays instead."))

    # Brace-balanced object scanner for config objects containing ignores: [...]
    i, n = 0, len(text)
    while i < n:
        if text[i] == "{":
            start = i
            depth = 1
            i += 1
            while i < n and depth > 0:
                if text[i] == "{":
                    depth += 1
                elif text[i] == "}":
                    depth -= 1
                i += 1
            block = text[start + 1 : i - 1]
            if re.search(r"\bignores\s*:\s*\[", block):
                lineno = text[:start].count("\n") + 1
                other_keys = re.findall(r"\b(rules|plugins|languageOptions|linterOptions|processor|settings)\s*:", block)
                if other_keys and not re.search(r"\bfiles\s*:", block):
                    findings.append(Finding("ESL007", "HIGH", filename, lineno, f"Object combines 'ignores' with {other_keys} without 'files': in flat config, global ignores must be a standalone {{ ignores: [...] }} object."))
                m_arr = re.search(r"ignores\s*:\s*\[([^\]]*)\]", block, re.DOTALL)
                if m_arr:
                    for s in re.findall(r"['\"]([^'\"]+)['\"]", m_arr.group(1)):
                        if "/" not in s and "*" not in s and "." not in s:
                            findings.append(Finding("ESL008", "MEDIUM", filename, lineno, f"Ignore pattern '{s}' uses .gitignore-style bare dir name; flat config uses minimatch (use '{s}/**' or '**/{s}/**', eslint#17822)."))
        else:
            i += 1

    return findings


def audit_directory(root_dir: str) -> dict:
    findings: list[Finding] = []
    entries = set(os.listdir(root_dir))
    present_flat = [f for f in FLAT_FILES if f in entries]
    present_legacy = [f for f in LEGACY_FILES if f in entries]

    if present_flat and present_legacy:
        findings.append(Finding("ESL009", "HIGH", present_legacy[0], 1, f"Coexisting legacy files {present_legacy} alongside flat config {present_flat} (eslint#17831)."))
    elif not present_flat and present_legacy:
        findings.append(Finding("ESL010", "HIGH", present_legacy[0], 1, f"Only legacy ESLint config found ({present_legacy}); ESLint v8 is EOL and v10 removes .eslintrc."))

    for fname in present_flat:
        path = os.path.join(root_dir, fname)
        with open(path, encoding="utf-8") as f:
            findings.extend(audit_flat_config_text(f.read(), filename=fname))

    # Check package.json scripts for removed --ext CLI flag
    pkg_path = os.path.join(root_dir, "package.json")
    if os.path.isfile(pkg_path):
        try:
            with open(pkg_path, encoding="utf-8") as f:
                pkg = json.load(f)
            for sname, scmd in (pkg.get("scripts") or {}).items():
                if isinstance(scmd, str) and "eslint" in scmd and "--ext" in scmd:
                    findings.append(Finding("ESL011", "MEDIUM", "package.json", 1, f"Script '{sname}' passes removed '--ext' flag to ESLint v9 flat config."))
        except json.JSONDecodeError:
            pass

    return {
        "target": root_dir,
        "flat_configs": present_flat,
        "legacy_configs": present_legacy,
        "finding_count": len(findings),
        "findings": [asdict(f) for f in findings],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ESLint v9 Flat Config Migration Auditor")
    ap.add_argument("target", help="Path to project directory or eslint.config.* file")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    if os.path.isdir(args.target):
        res = audit_directory(args.target)
    else:
        with open(args.target, encoding="utf-8") as f:
            fl = audit_flat_config_text(f.read(), filename=args.target)
        res = {"target": args.target, "finding_count": len(fl), "findings": [asdict(x) for x in fl]}
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"ESLint Flat Audit: {res['target']} ({res['finding_count']} findings)")
        for item in res["findings"]:
            print(f"  [{item['severity']:8s}] {item['rule_id']} {item['file']}:L{item['line']}: {item['message']}")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res["findings"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
