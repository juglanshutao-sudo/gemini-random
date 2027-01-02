import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

def _has_unescaped_dot(pattern):
    in_class = False
    i, n = 0, len(pattern)
    while i < n:
        ch = pattern[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "[" and not in_class:
            in_class = True
        elif ch == "]" and in_class:
            in_class = False
        elif ch == "." and not in_class:
            return True
        i += 1
    return False

def _split_top_level_alternations(pattern):
    parts, cur = [], []
    depth, in_class = 0, False
    i, n = 0, len(pattern)
    while i < n:
        ch = pattern[i]
        if ch == "\\" and i + 1 < n:
            cur.append(pattern[i:i+2]); i += 2; continue
        if ch == "[" and not in_class:
            in_class = True
        elif ch == "]" and in_class:
            in_class = False
        elif not in_class:
            if ch == "(":
                depth += 1
            elif ch == ")" and depth > 0:
                depth -= 1
            elif ch == "|" and depth == 0:
                parts.append("".join(cur)); cur = []; i += 1; continue
        cur.append(ch); i += 1
    parts.append("".join(cur))
    return parts

def audit_cors_policy(cfg):
    if not isinstance(cfg, dict):
        return [{"id": "CORS000", "severity": "CRITICAL", "msg": "CORS config root must be a JSON object"}]
    findings = []
    origins = cfg.get("allowed_origins", [])
    if isinstance(origins, str):
        origins = [origins]
    if not isinstance(origins, list) or not all(isinstance(o, str) for o in origins):
        return [{"id": "CORS000", "severity": "CRITICAL", "msg": "allowed_origins must be a list of strings"}]
    creds = bool(cfg.get("allow_credentials", False))
    methods_raw = cfg.get("allowed_methods", [])
    if not isinstance(methods_raw, list) or not all(isinstance(m, str) for m in methods_raw):
        findings.append({"id": "CORS000", "severity": "MEDIUM", "msg": "allowed_methods must be a list of strings"})
        methods = []
    else:
        methods = [m.upper() for m in methods_raw]
    headers_raw = cfg.get("allowed_headers", [])
    headers = [h.lower() for h in headers_raw] if isinstance(headers_raw, list) and all(isinstance(h, str) for h in headers_raw) else []
    max_age = cfg.get("max_age", None)
    origin_regex = cfg.get("origin_regex", None)

    if "*" in origins and creds:
        findings.append({"id": "CORS001", "severity": "CRITICAL", "msg": "Wildcard origin '*' combined with allow_credentials=true"})
    elif "*" in origins:
        findings.append({"id": "CORS011", "severity": "LOW", "msg": "Wildcard origin '*' exposes responses to any origin"})
    if "null" in [o.lower() for o in origins]:
        findings.append({"id": "CORS002", "severity": "HIGH", "msg": "Origin 'null' allowed (sandboxed iframe bypass)"})
    for o in origins:
        if o.startswith("http://"):
            host = (urlsplit(o).hostname or "").lower()
            if host not in ("localhost", "127.0.0.1", "::1"):
                findings.append({"id": "CORS003", "severity": "MEDIUM", "msg": f"Plaintext HTTP origin allowed: {o}"})
        if "*" in o and o != "*":
            findings.append({"id": "CORS004", "severity": "HIGH", "msg": f"Partial wildcard '{o}' in static origins list"})
    if origin_regex is not None:
        if not isinstance(origin_regex, str):
            findings.append({"id": "CORS000", "severity": "HIGH", "msg": "origin_regex must be a string"})
        else:
            try:
                re.compile(origin_regex)
            except re.error as exc:
                findings.append({"id": "CORS000", "severity": "HIGH", "msg": f"Invalid origin_regex: {exc}"})
            branches = _split_top_level_alternations(origin_regex)
            if any(not (b.startswith(("^", "\\A")) and b.endswith(("$", "\\Z"))) for b in branches):
                findings.append({"id": "CORS005", "severity": "CRITICAL", "msg": f"Unanchored branch in origin_regex '{origin_regex}'"})
            if _has_unescaped_dot(origin_regex):
                findings.append({"id": "CORS006", "severity": "HIGH", "msg": f"Unescaped '.' outside character class in origin_regex '{origin_regex}'"})
            if ".*" in origin_regex and creds:
                findings.append({"id": "CORS007", "severity": "CRITICAL", "msg": "Permissive '.*' in origin_regex with credentials"})
    if "*" in methods and creds:
        findings.append({"id": "CORS008", "severity": "MEDIUM", "msg": "Wildcard allowed_methods '*' with credentials"})
    if "*" in headers and creds:
        findings.append({"id": "CORS009", "severity": "MEDIUM", "msg": "Wildcard allowed_headers '*' with credentials"})
    if max_age is not None:
        if not isinstance(max_age, int) or isinstance(max_age, bool) or max_age < 0 or max_age > 86400:
            findings.append({"id": "CORS010", "severity": "LOW", "msg": f"Invalid or excessive max_age={max_age}"})
    return findings

def main():
    ap = argparse.ArgumentParser(description="Static CORS policy & regex security auditor")
    ap.add_argument("file")
    args = ap.parse_args()
    res = audit_cors_policy(json.loads(Path(args.file).read_text()))
    print(json.dumps(res, indent=2))
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res) else 0)

if __name__ == "__main__":
    main()
