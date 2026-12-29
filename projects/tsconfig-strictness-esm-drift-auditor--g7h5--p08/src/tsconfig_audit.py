import argparse
import json
import re
import sys
from pathlib import Path

def strip_jsonc(text):
    # Remove // and /* */ comments outside strings and trailing commas
    out = []
    i, n = 0, len(text)
    in_str = False
    while i < n:
        ch = text[i]
        if in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == '"':
                in_str = False
            i += 1
        else:
            if ch == '"':
                in_str = True
                out.append(ch)
                i += 1
            elif ch == "/" and i + 1 < n and text[i + 1] == "/":
                while i < n and text[i] != "\n":
                    i += 1
            elif ch == "/" and i + 1 < n and text[i + 1] == "*":
                i += 2
                while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                    i += 1
                i += 2
            else:
                out.append(ch)
                i += 1
    cleaned = "".join(out)
    cleaned = re.sub(r",(\s*[}\]])", r"\1", cleaned)
    return cleaned

def audit_tsconfig(tsconfig_text, pkg_json=None):
    findings = []
    cfg = json.loads(strip_jsonc(tsconfig_text))
    co = cfg.get("compilerOptions", {})
    if not isinstance(co, dict):
        return [{"id": "TS000", "severity": "CRITICAL", "msg": "compilerOptions must be a JSON object"}]

    mod = str(co.get("module", "")).lower()
    mres = str(co.get("moduleResolution", "")).lower()
    pkg_type = (pkg_json or {}).get("type", "commonjs")

    if not co.get("strict", False):
        findings.append({"id": "TS001", "severity": "HIGH", "msg": "compilerOptions.strict is not enabled"})
    if not co.get("noUncheckedIndexedAccess", False):
        findings.append({"id": "TS002", "severity": "MEDIUM", "msg": "noUncheckedIndexedAccess is disabled (array/record lookups may be undefined)"})
    if pkg_type == "module" and mod in ("commonjs", "amd", "umd", "system"):
        findings.append({"id": "TS003", "severity": "CRITICAL", "msg": f"package.json has type='module' but tsconfig module='{co.get('module')}'"})
    if mres in ("node", "node10", "classic"):
        findings.append({"id": "TS004", "severity": "HIGH", "msg": f"Legacy moduleResolution='{co.get('moduleResolution')}' ignores package.json 'exports' field (prefer 'node16', 'nodenext', or 'bundler')"})
    if mod in ("nodenext", "node16") and mres and mres not in ("nodenext", "node16"):
        findings.append({"id": "TS005", "severity": "HIGH", "msg": f"module='{co.get('module')}' paired with incompatible moduleResolution='{co.get('moduleResolution')}'"})
    if mres == "bundler" and not co.get("noEmit", False) and not co.get("emitDeclarationOnly", False):
        findings.append({"id": "TS006", "severity": "MEDIUM", "msg": "moduleResolution='bundler' without noEmit/emitDeclarationOnly may emit extensionless ESM imports broken in Node"})
    if not co.get("isolatedModules", False) and not co.get("verbatimModuleSyntax", False):
        findings.append({"id": "TS007", "severity": "LOW", "msg": "Neither isolatedModules nor verbatimModuleSyntax enabled (esbuild/swc/Vite transpiler drift risk)"})
    if co.get("skipLibCheck", None) is False:
        findings.append({"id": "TS008", "severity": "LOW", "msg": "skipLibCheck=false slows CI and fails on third-party @types conflicts"})
    return findings

def main():
    ap = argparse.ArgumentParser(description="tsconfig.json strictness & ESM/CJS drift auditor")
    ap.add_argument("tsconfig")
    ap.add_argument("--package-json", default=None)
    args = ap.parse_args()
    pkg = json.loads(Path(args.package_json).read_text()) if args.package_json else None
    res = audit_tsconfig(Path(args.tsconfig).read_text(), pkg)
    print(json.dumps(res, indent=2))
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res) else 0)

if __name__ == "__main__":
    main()
