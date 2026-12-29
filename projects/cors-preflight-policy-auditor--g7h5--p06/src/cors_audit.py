import argparse
import json
import re
import sys
from pathlib import Path

def audit_cors_policy(cfg):
    findings = []
    origins = cfg.get("allowed_origins", [])
    if isinstance(origins, str):
        origins = [origins]
    creds = bool(cfg.get("allow_credentials", False))
    methods = [m.upper() for m in cfg.get("allowed_methods", [])]
    headers = [h.lower() for h in cfg.get("allowed_headers", [])]
    max_age = cfg.get("max_age", None)
    origin_regex = cfg.get("origin_regex", None)

    if "*" in origins and creds:
        findings.append({"id": "CORS001", "severity": "CRITICAL", "msg": "Wildcard origin '*' combined with allow_credentials=true (browser-rejected or reflection vulnerability)"})
    if "null" in [o.lower() for o in origins]:
        findings.append({"id": "CORS002", "severity": "HIGH", "msg": "Origin 'null' allowed (exploitable via sandboxed iframes)"})
    for o in origins:
        if o.startswith("http://") and not any(h in o for h in ("localhost", "127.0.0.1", "[::1]")):
            findings.append({"id": "CORS003", "severity": "MEDIUM", "msg": f"Plaintext HTTP origin allowed: {o}"})
        if "*" in o and o != "*":
            findings.append({"id": "CORS004", "severity": "HIGH", "msg": f"Subdomain/partial wildcard '{o}' in static origins list"})
    if origin_regex:
        # Check unescaped dots or missing anchors
        if not origin_regex.startswith("^") or not origin_regex.endswith("$"):
            findings.append({"id": "CORS005", "severity": "CRITICAL", "msg": f"Unanchored origin_regex '{origin_regex}' allows prefix/suffix domain bypass (e.g. trusted.com.evil.org)"})
        if re.search(r"(?<!\\)\.", origin_regex):
            findings.append({"id": "CORS006", "severity": "HIGH", "msg": f"Unescaped '.' in origin_regex '{origin_regex}' matches arbitrary character (e.g. trustedXcom)"})
        if ".*" in origin_regex and creds:
            findings.append({"id": "CORS007", "severity": "CRITICAL", "msg": "Overly permissive '.*' in origin_regex with credentials enabled"})
    if "*" in methods and creds:
        findings.append({"id": "CORS008", "severity": "MEDIUM", "msg": "Wildcard allowed_methods '*' with credentials is ignored by Fetch spec"})
    if "*" in headers and creds:
        findings.append({"id": "CORS009", "severity": "MEDIUM", "msg": "Wildcard allowed_headers '*' with credentials does not cover Authorization"})
    if max_age is not None:
        if not isinstance(max_age, int) or isinstance(max_age, bool) or max_age < 0:
            findings.append({"id": "CORS010", "severity": "LOW", "msg": f"Invalid max_age={max_age}"})
        elif max_age > 86400:
            findings.append({"id": "CORS010", "severity": "LOW", "msg": f"max_age={max_age}s exceeds browser caps (Chrome 7200s / Firefox 86400s)"})
    return findings

def main():
    ap = argparse.ArgumentParser(description="Static CORS policy & regex security auditor")
    ap.add_argument("file", help="Path to JSON CORS config")
    args = ap.parse_args()
    cfg = json.loads(Path(args.file).read_text())
    res = audit_cors_policy(cfg)
    print(json.dumps(res, indent=2))
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res) else 0)

if __name__ == "__main__":
    main()
