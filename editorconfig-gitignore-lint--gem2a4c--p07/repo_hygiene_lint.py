#!/usr/bin/env python3
"""Offline .gitignore & .editorconfig Repository Hygiene Auditor CLI (V3)."""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List

SENSITIVE_NEG_RE = re.compile(r"^!/?(?:\*\*/)?(?:\.env(?:\..*)?|\*\.(?:pem|key|p12|pfx)|id_(?:rsa|ed25519))$", re.I)
MAKEFILE_SEC_RE = re.compile(r"(?:^|/|\{)(?:gnu)?makefile(?:\}|$)|\*\.mk$", re.I)


def audit_gitignore(text: str) -> List[Dict]:
    findings: List[Dict] = []
    lines = text.splitlines()
    patterns = []
    seen = {}

    for lno, raw in enumerate(lines, 1):
        s = raw.strip()
        if not s or (s.startswith("#") and not raw.startswith("\\#")):
            continue
        patterns.append((lno, s))
        if s in seen:
            findings.append({"rule": "GIT001", "severity": "LOW", "line": lno, "message": f"Duplicate .gitignore pattern '{s}' (already at L{seen[s]})."})
        else:
            seen[s] = lno
        if SENSITIVE_NEG_RE.match(s):
            findings.append({"rule": "GIT002", "severity": "CRITICAL", "line": lno, "message": f"Negation rule '{s}' explicitly un-ignores sensitive secret file!"})
        if raw.endswith(" ") and not raw.endswith("\\ "):
            findings.append({"rule": "GIT003", "severity": "LOW", "line": lno, "message": "Trailing unescaped space in .gitignore pattern (silently stripped by Git)."})

    pat_set = {re.sub(r"^(?:\*\*/|/)", "", p) for _, p in patterns if not p.startswith("!")}
    has_env = any(p in (".env", ".env*") for p in pat_set)
    if not has_env:
        findings.append({"rule": "GIT004", "severity": "HIGH", "line": 1, "message": "Missing base '.env' ignore rule (high risk of committing local secrets)."})
    has_keys = any(k in pat_set for k in ("*.pem", "*.key", "*.p12", "*.pfx", "id_rsa", "id_ed25519"))
    if not has_keys:
        findings.append({"rule": "GIT005", "severity": "MEDIUM", "line": 1, "message": "Missing private key ignore rules (*.pem / *.key)."})
    return findings


def audit_editorconfig(text: str) -> List[Dict]:
    findings: List[Dict] = []
    has_root_true = False
    cur_sec = None
    in_preamble = True

    for lno, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        if not s or s.startswith(("#", ";")):
            continue
        if s.startswith("[") and "]" in s and "=" not in s:
            cur_sec = s[1:s.rfind("]")].strip()
            in_preamble = False
            continue
        if "=" not in s:
            findings.append({"rule": "ED001", "severity": "HIGH", "line": lno, "message": f"Malformed .editorconfig directive (missing '='): '{s}'."})
            continue
        k, _, v = s.partition("=")
        k, v = k.strip().lower(), v.strip().lower()
        if k == "root":
            if not in_preamble:
                findings.append({"rule": "ED002", "severity": "HIGH", "line": lno, "message": "'root = true' must appear in the top preamble before any [section]."})
            elif v == "true":
                has_root_true = True
        elif k == "indent_style" and v not in ("space", "tab"):
            findings.append({"rule": "ED003", "severity": "MEDIUM", "line": lno, "message": f"Invalid indent_style '{v}' (expected 'space' or 'tab')."})
        elif k == "end_of_line" and v not in ("lf", "crlf", "cr"):
            findings.append({"rule": "ED004", "severity": "MEDIUM", "line": lno, "message": f"Invalid end_of_line '{v}' (expected 'lf', 'crlf', or 'cr')."})
        elif k == "indent_size" and v != "tab":
            if not re.match(r"^[1-9]\d*$", v):
                findings.append({"rule": "ED005", "severity": "MEDIUM", "line": lno, "message": f"Invalid indent_size '{v}' (expected positive integer or 'tab')."})
        if cur_sec and MAKEFILE_SEC_RE.search(cur_sec) and k == "indent_style" and v == "space":
            findings.append({"rule": "ED006", "severity": "HIGH", "line": lno, "message": "Makefile section sets indent_style = space (GNU Make requires hard TABs!)."})

    if not has_root_true:
        findings.append({"rule": "ED007", "severity": "MEDIUM", "line": 1, "message": "Missing 'root = true' in .editorconfig preamble (editors will walk up parent dirs)."})
    return findings


def run_self_tests() -> int:
    f1 = audit_gitignore("node_modules/\nnode_modules/\n!.env.local\n.env.local\n")
    r1 = {x["rule"] for x in f1}
    assert {"GIT001", "GIT002", "GIT004", "GIT005"}.issubset(r1), f"Missing: {r1}"
    assert audit_gitignore("**/.env\n.env.*\n**/*.pem\n*.key\ndist/\n") == []

    bad_ec = "[*]\nroot = true\nindent_style = spaces\nend_of_line = unix\n[Makefile]\nindent_style = space\n"
    f2 = audit_editorconfig(bad_ec)
    r2 = {x["rule"] for x in f2}
    assert {"ED002", "ED003", "ED004", "ED006", "ED007"}.issubset(r2), f"Missing: {r2}"

    good_ec = "root = true\n\n[*]\ncharset = utf-8\nend_of_line = lf\nindent_style = space\nindent_size = 2\n\n[Makefile.md]\nindent_style = space\n\n[Makefile]\nindent_style = tab\n"
    assert audit_editorconfig(good_ec) == [], f"False positive: {audit_editorconfig(good_ec)}"
    print("repo_hygiene_lint self-test: 4/4 PASS")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline .gitignore & .editorconfig hygiene auditor.")
    ap.add_argument("files", nargs="*")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_tests()
    if not args.files:
        ap.error("Provide .gitignore/.editorconfig paths or --self-test")
    all_f = []
    for fp in args.files:
        p = Path(fp)
        txt = p.read_text(encoding="utf-8")
        nm = p.name.lower()
        if nm == ".editorconfig" or nm.endswith(".editorconfig"):
            fs = audit_editorconfig(txt)
        elif nm == ".gitignore" or nm.endswith(".gitignore"):
            fs = audit_gitignore(txt)
        else:
            fs = audit_editorconfig(txt) if ("root =" in txt or "[*]" in txt) else audit_gitignore(txt)
        for f in fs:
            f["file"] = fp
        all_f.extend(fs)
    if args.json:
        print(json.dumps(all_f, indent=2))
    else:
        for f in all_f:
            print(f"[{f['severity']}] {f['rule']} {f['file']}:L{f['line']} {f['message']}")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in all_f) else 0


if __name__ == "__main__":
    sys.exit(main())
