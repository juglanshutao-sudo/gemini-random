import argparse
import json
import sys
from pathlib import Path

STRICT_SUBFLAGS = (
    "strictNullChecks", "noImplicitAny", "strictFunctionTypes",
    "strictBindCallApply", "strictPropertyInitialization",
    "noImplicitThis", "alwaysStrict", "useUnknownInCatchVariables",
)

def strip_jsonc(text):
    # Single-pass state machine: strips //, /* */, and trailing commas ONLY outside strings
    out = []
    i, n = 0, len(text)
    in_str = False
    while i < n:
        ch = text[i]
        if in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1]); i += 2; continue
            if ch == '"':
                in_str = False
            i += 1
        else:
            if ch == '"':
                in_str = True; out.append(ch); i += 1
            elif ch == "/" and i + 1 < n and text[i + 1] == "/":
                while i < n and text[i] != "\n":
                    i += 1
            elif ch == "/" and i + 1 < n and text[i + 1] == "*":
                i += 2
                while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                    i += 1
                i += 2
            elif ch == ",":
                # Peek ahead past whitespace and comments for '}' or ']'
                j = i + 1
                while j < n:
                    if text[j] in " \t\r\n":
                        j += 1
                    elif text[j] == "/" and j + 1 < n and text[j + 1] == "/":
                        while j < n and text[j] != "\n":
                            j += 1
                    elif text[j] == "/" and j + 1 < n and text[j + 1] == "*":
                        j += 2
                        while j + 1 < n and not (text[j] == "*" and text[j + 1] == "/"):
                            j += 1
                        j += 2
                    else:
                        break
                if j < n and text[j] in "}]":
                    i += 1  # drop trailing comma
                else:
                    out.append(ch); i += 1
            else:
                out.append(ch); i += 1
    return "".join(out)

def audit_tsconfig(tsconfig_text, pkg_json=None):
    try:
        cfg = json.loads(strip_jsonc(tsconfig_text))
    except json.JSONDecodeError as exc:
        return [{"id": "TS000", "severity": "CRITICAL", "msg": f"Invalid JSONC syntax: {exc}"}]
    if not isinstance(cfg, dict):
        return [{"id": "TS000", "severity": "CRITICAL", "msg": "tsconfig.json root must be a JSON object"}]
    co = cfg.get("compilerOptions", {})
    if not isinstance(co, dict):
        return [{"id": "TS000", "severity": "CRITICAL", "msg": "compilerOptions must be a JSON object"}]

    findings = []
    mod = str(co.get("module", "")).lower()
    mres = str(co.get("moduleResolution", "")).lower()
    pkg_type = (pkg_json or {}).get("type", "commonjs")

    if not co.get("strict", False):
        findings.append({"id": "TS001", "severity": "HIGH", "msg": "compilerOptions.strict is not enabled"})
    else:
        for sf in STRICT_SUBFLAGS:
            if co.get(sf, None) is False:
                findings.append({"id": "TS009", "severity": "HIGH", "msg": f"strict=true weakened by {sf}=false"})
    if not co.get("noUncheckedIndexedAccess", False):
        findings.append({"id": "TS002", "severity": "MEDIUM", "msg": "noUncheckedIndexedAccess is disabled"})
    if pkg_type == "module" and (not mod or mod in ("commonjs", "amd", "umd", "system")):
        findings.append({"id": "TS003", "severity": "CRITICAL", "msg": f"package.json has type='module' but tsconfig module='{co.get('module', '<omitted>')}'"})
    if mres in ("node", "node10", "classic"):
        findings.append({"id": "TS004", "severity": "HIGH", "msg": f"Legacy moduleResolution='{co.get('moduleResolution')}' ignores package.json exports"})
    if mod in ("nodenext", "node16") and mres and mres not in ("nodenext", "node16"):
        findings.append({"id": "TS005", "severity": "HIGH", "msg": f"module='{co.get('module')}' incompatible with moduleResolution='{co.get('moduleResolution')}'"})
    if mres == "bundler" and not co.get("noEmit", False) and not co.get("emitDeclarationOnly", False):
        findings.append({"id": "TS006", "severity": "MEDIUM", "msg": "moduleResolution='bundler' without noEmit/emitDeclarationOnly"})
    if not co.get("isolatedModules", False) and not co.get("verbatimModuleSyntax", False):
        findings.append({"id": "TS007", "severity": "LOW", "msg": "Neither isolatedModules nor verbatimModuleSyntax enabled"})
    if co.get("skipLibCheck", None) is False:
        findings.append({"id": "TS008", "severity": "LOW", "msg": "skipLibCheck=false slows CI and risks @types conflicts"})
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
