"""ESLint v9 Flat Config & legacy .eslintrc migration auditor (V2 with JS comment/string lexer)."""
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


LEGACY_FILES = (".eslintrc", ".eslintrc.js", ".eslintrc.cjs", ".eslintrc.json", ".eslintrc.yml", ".eslintrc.yaml", ".eslintignore")
FLAT_FILES = ("eslint.config.js", "eslint.config.mjs", "eslint.config.cjs", "eslint.config.ts")


def _strip_js_comments_preserving_lines(text: str) -> tuple[str, str]:
    """Return (code_without_comments, code_without_comments_or_string_bodies) preserving newlines."""
    no_comm = []
    no_str = []
    i, n = 0, len(text)
    state = "code"
    while i < n:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""
        if state == "code":
            if ch == "/" and nxt == "/":
                state = "line_comment"
                no_comm.append("  ")
                no_str.append("  ")
                i += 2
            elif ch == "/" and nxt == "*":
                state = "block_comment"
                no_comm.append("  ")
                no_str.append("  ")
                i += 2
            elif ch in ("'", '"', "`"):
                state = ch
                no_comm.append(ch)
                no_str.append(ch)
                i += 1
            else:
                no_comm.append(ch)
                no_str.append(ch)
                i += 1
        elif state == "line_comment":
            if ch == "\n":
                state = "code"
                no_comm.append("\n")
                no_str.append("\n")
            else:
                no_comm.append(" ")
                no_str.append(" ")
            i += 1
        elif state == "block_comment":
            if ch == "*" and nxt == "/":
                state = "code"
                no_comm.append("  ")
                no_str.append("  ")
                i += 2
            elif ch == "\n":
                no_comm.append("\n")
                no_str.append("\n")
                i += 1
            else:
                no_comm.append(" ")
                no_str.append(" ")
                i += 1
        else:
            # Inside string/template literal
            if ch == "\\" and i + 1 < n:
                no_comm.append(ch + nxt)
                no_str.append("  " if nxt != "\n" else " \n")
                i += 2
            elif ch == state:
                state = "code"
                no_comm.append(ch)
                no_str.append(ch)
                i += 1
            else:
                no_comm.append(ch)
                no_str.append("\n" if ch == "\n" else " ")
                i += 1
    return "".join(no_comm), "".join(no_str)


def audit_flat_config_text(text: str, filename: str = "eslint.config.mjs") -> list[Finding]:
    findings: list[Finding] = []
    code_nc, code_mask = _strip_js_comments_preserving_lines(text)
    lines = code_mask.splitlines()

    # Track whether we are inside a languageOptions: { ... } block by brace depth
    lang_opt_depths: list[int] = []
    brace_depth = 0
    uses_helper = bool(re.search(r"\b(defineConfig|tseslint\.config)\s*\(", code_mask))

    for idx, line in enumerate(lines, start=1):
        if re.search(r"\blanguageOptions\s*:\s*\{", line):
            lang_opt_depths.append(brace_depth + 1)
        if re.search(r"\bplugins\s*:\s*\[", line):
            findings.append(Finding("ESL001", "CRITICAL", filename, idx, "Flat config 'plugins' must be an object map { name: pluginObj }, not an array."))
        if re.search(r"\benv\s*:\s*\{", line):
            findings.append(Finding("ESL002", "HIGH", filename, idx, "Legacy 'env' key is invalid in flat config."))
        if re.search(r"\broot\s*:\s*true\b", line):
            findings.append(Finding("ESL003", "MEDIUM", filename, idx, "Legacy 'root: true' is removed in flat config."))
        if re.search(r"\boverrides\s*:\s*\[", line):
            findings.append(Finding("ESL004", "HIGH", filename, idx, "Legacy 'overrides' array is invalid in flat config."))
        if re.search(r"\bparserOptions\s*:\s*\{", line) and not lang_opt_depths:
            findings.append(Finding("ESL005", "HIGH", filename, idx, "Top-level 'parserOptions' must be nested inside 'languageOptions'."))
        if re.search(r"\bextends\s*:\s*\[", line) and not uses_helper:
            findings.append(Finding("ESL006", "HIGH", filename, idx, "Legacy 'extends' used outside defineConfig()/tseslint.config()."))

        brace_depth += line.count("{") - line.count("}")
        while lang_opt_depths and brace_depth < lang_opt_depths[-1]:
            lang_opt_depths.pop()

    # Brace-balanced scanner on comment- & string-masked text (no stray '{' in comments/strings!)
    i, n = 0, len(code_mask)
    while i < n:
        if code_mask[i] == "{":
            start = i
            depth = 1
            i += 1
            while i < n and depth > 0:
                if code_mask[i] == "{":
                    depth += 1
                elif code_mask[i] == "}":
                    depth -= 1
                i += 1
            block_mask = code_mask[start + 1 : i - 1]
            block_orig = code_nc[start + 1 : i - 1]
            if re.search(r"\bignores\s*:\s*\[", block_mask):
                lineno = code_mask[:start].count("\n") + 1
                other_keys = re.findall(r"\b(rules|plugins|languageOptions|linterOptions|processor|settings)\s*:", block_mask)
                if other_keys and not re.search(r"\bfiles\s*:", block_mask):
                    findings.append(Finding("ESL007", "HIGH", filename, lineno, f"Object combines 'ignores' with {other_keys} without 'files': global ignores must be standalone."))
                m_arr = re.search(r"ignores\s*:\s*\[([^\]]*)\]", block_orig, re.DOTALL)
                if m_arr:
                    for s in re.findall(r"['\"]([^'\"]+)['\"]", m_arr.group(1)):
                        if "/" not in s and "*" not in s and "." not in s:
                            findings.append(Finding("ESL008", "MEDIUM", filename, lineno, f"Ignore pattern '{s}' uses .gitignore-style bare dir name; use '{s}/**'."))
        else:
            i += 1

    return findings


def audit_directory(root_dir: str) -> dict:
    findings: list[Finding] = []
    entries = set(os.listdir(root_dir))
    present_flat = [f for f in FLAT_FILES if f in entries]
    present_legacy = [f for f in LEGACY_FILES if f in entries]

    if present_flat and present_legacy:
        findings.append(Finding("ESL009", "HIGH", present_legacy[0], 1, f"Coexisting legacy files {present_legacy} alongside flat config {present_flat}."))
    elif not present_flat and present_legacy:
        findings.append(Finding("ESL010", "HIGH", present_legacy[0], 1, f"Only legacy ESLint config found ({present_legacy})."))

    for fname in present_flat:
        with open(os.path.join(root_dir, fname), encoding="utf-8") as f:
            findings.extend(audit_flat_config_text(f.read(), filename=fname))

    pkg_path = os.path.join(root_dir, "package.json")
    if os.path.isfile(pkg_path):
        try:
            with open(pkg_path, encoding="utf-8") as f:
                pkg = json.load(f)
            if isinstance(pkg, dict) and isinstance(pkg.get("scripts"), dict):
                for sname, scmd in pkg["scripts"].items():
                    if isinstance(scmd, str) and "eslint" in scmd and "--ext" in scmd:
                        findings.append(Finding("ESL011", "MEDIUM", "package.json", 1, f"Script '{sname}' passes removed '--ext' flag."))
        except (OSError, json.JSONDecodeError):
            pass

    return {"target": root_dir, "flat_configs": present_flat, "legacy_configs": present_legacy, "finding_count": len(findings), "findings": [asdict(f) for f in findings]}
