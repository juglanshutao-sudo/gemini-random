#!/usr/bin/env python3
"""OpenSearch opensearch.yml Cluster Security Auditor (V3 hardened)."""
import argparse, json, re, sys

TRUE_VALS = {"true", "yes", "on"}
FALSE_VALS = {"false", "no", "off"}

def strip_yaml_val(raw_v):
    v = raw_v.strip()
    if not v:
        return ""
    if v[0] in ("'", '"'):
        q = v[0]
        end = v.find(q, 1)
        return v[1:end] if end != -1 else v[1:]
    return re.split(r"\s+#", v, maxsplit=1)[0].strip()

def parse_yaml_flattened(text):
    cfg = {}
    stack = []  # list of (indent, key)
    for lineno, raw in enumerate(text.splitlines(), 1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#") or ":" not in stripped:
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        k, v_raw = stripped.split(":", 1)
        k = k.strip().lower()
        v = strip_yaml_val(v_raw)
        while stack and stack[-1][0] >= indent:
            stack.pop()
        full_key = ".".join([item[1] for item in stack] + [k])
        if v == "":
            stack.append((indent, k))
        else:
            cfg[full_key] = (v, lineno)
    return cfg

def is_true(val):
    return val.strip().lower() in TRUE_VALS

def is_false(val):
    return val.strip().lower() in FALSE_VALS

def audit_opensearch(text):
    cfg = parse_yaml_flattened(text)
    findings = []
    def add(rule, sev, ln, msg):
        findings.append({"rule": rule, "severity": sev, "line": ln, "message": msg})

    if is_true(cfg.get("plugins.security.disabled", ("false", 0))[0]):
        add("OS-001", "CRITICAL", cfg["plugins.security.disabled"][1], "plugins.security.disabled=true disables authentication and authorization.")
    if is_false(cfg.get("plugins.security.ssl.http.enabled", ("true", 0))[0]):
        add("OS-002", "CRITICAL", cfg["plugins.security.ssl.http.enabled"][1], "HTTP REST API TLS is disabled.")
    if is_false(cfg.get("plugins.security.ssl.transport.enforce_hostname_verification", ("true", 0))[0]):
        add("OS-003", "HIGH", cfg["plugins.security.ssl.transport.enforce_hostname_verification"][1], "Transport TLS hostname verification disabled.")
    if is_true(cfg.get("plugins.security.allow_unsafe_democertificates", ("false", 0))[0]):
        add("OS-004", "CRITICAL", cfg["plugins.security.allow_unsafe_democertificates"][1], "Demo certificates enabled in production config.")
    if is_true(cfg.get("plugins.security.allow_default_init_securityindex", ("false", 0))[0]):
        add("OS-005", "HIGH", cfg["plugins.security.allow_default_init_securityindex"][1], "allow_default_init_securityindex=true permits automatic default credentials initialization.")
    if is_true(cfg.get("http.cors.enabled", ("false", 0))[0]):
        orig, ln = cfg.get("http.cors.allow-origin", ("", 0))
        if orig in ("*", "/*", "/.*/", '["*"]', "['*']"):
            add("OS-006", "HIGH", ln, f"Wildcard CORS origin ({orig}) enabled on OpenSearch HTTP API.")
    nh, nh_ln = cfg.get("network.host", ("127.0.0.1", 0))
    if any(tok in nh for tok in ("0.0.0.0", "_global_", "::")) and is_false(cfg.get("plugins.security.ssl.http.enabled", ("true", 0))[0]):
        add("OS-007", "CRITICAL", nh_ln, f"Wildcard network.host ({nh}) exposed without HTTP TLS.")
    return findings

def self_test():
    bad_nested = """
    network.host: ["0.0.0.0"]
    plugins:
      security:
        disabled: yes
        ssl:
          http:
            enabled: false
          transport:
            enforce_hostname_verification: no
        allow_unsafe_democertificates: true
        allow_default_init_securityindex: on
    http.cors.enabled: true
    http.cors.allow-origin: "/.*/"
    """
    good = """
    network.host: 10.0.1.15
    plugins:
      security:
        disabled: false
        ssl:
          http:
            enabled: true
          transport:
            enforce_hostname_verification: true
        allow_unsafe_democertificates: false
        allow_default_init_securityindex: false
    http.cors.enabled: false
    """
    f1 = {x["rule"] for x in audit_opensearch(bad_nested)}
    f2 = audit_opensearch(good)
    assert f1 == {"OS-001", "OS-002", "OS-003", "OS-004", "OS-005", "OS-006", "OS-007"}, f"Got {f1}"
    assert len(f2) == 0, f"Expected 0 findings, got {f2}"
    print("OpenSearch auditor --self-test: 2/2 PASSED (V3)")

def main():
    ap = argparse.ArgumentParser(description="OpenSearch opensearch.yml security auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test(); return
    if not args.file:
        ap.error("Provide an opensearch.yml file or --self-test")
    with open(args.file, "r", encoding="utf-8") as fh:
        res = audit_opensearch(fh.read())
    print(json.dumps({"findings": res, "count": len(res)}, indent=2))
    sys.exit(1 if res else 0)

if __name__ == "__main__":
    main()
