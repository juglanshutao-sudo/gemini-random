#!/usr/bin/env python3
"""Offline security auditor for Zot OCI Registry config.json files."""
import argparse
import json
import sys

LOOPBACK_HOSTS = {"127.0.0.1", "::1", "localhost"}


def _has_auth_backend(auth: dict) -> bool:
    if not isinstance(auth, dict):
        return False
    htp = auth.get("htpasswd")
    if isinstance(htp, dict) and htp.get("path"):
        return True
    ldap = auth.get("ldap")
    if isinstance(ldap, dict) and ldap.get("address"):
        return True
    oidc = auth.get("openid")
    if isinstance(oidc, dict) and oidc.get("providers"):
        return True
    bearer = auth.get("bearer")
    if isinstance(bearer, dict) and (bearer.get("realm") or bearer.get("cert")):
        return True
    return False


def audit_zot_text(text: str) -> dict:
    try:
        cfg = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON: {exc}") from exc
    if not isinstance(cfg, dict):
        raise ValueError(f"Expected JSON object at root, got {type(cfg).__name__}")

    findings = []

    def add(rid, sev, title, detail, fix):
        findings.append({"id": rid, "severity": sev, "title": title, "detail": detail, "remediation": fix})

    http = cfg.get("http") if isinstance(cfg.get("http"), dict) else {}
    tls = http.get("tls") if isinstance(http.get("tls"), dict) else {}
    auth = http.get("auth") if isinstance(http.get("auth"), dict) else {}
    ac = http.get("accessControl") if isinstance(http.get("accessControl"), dict) else {}
    rl = http.get("ratelimit") if isinstance(http.get("ratelimit"), dict) else {}
    storage = cfg.get("storage") if isinstance(cfg.get("storage"), dict) else {}
    ext = cfg.get("extensions") if isinstance(cfg.get("extensions"), dict) else {}
    log = cfg.get("log") if isinstance(cfg.get("log"), dict) else {}

    # ZOT-001: Plaintext HTTP on wildcard/non-loopback (strip IPv6 brackets)
    addr = str(http.get("address", "127.0.0.1")).strip().strip("[]").lower()
    has_tls = bool(tls.get("cert") and tls.get("key"))
    if addr not in LOOPBACK_HOSTS and not has_tls:
        add("ZOT-001", "CRITICAL", "Registry exposed without TLS",
            f"http.address='{addr}' has no http.tls.cert/key configured.",
            "Configure http.tls.cert and http.tls.key (and cacert for mTLS).")

    # ZOT-002: Missing authentication provider (must have non-empty config fields)
    if not _has_auth_backend(auth):
        add("ZOT-002", "CRITICAL", "No valid authentication mechanism configured",
            "http.auth lacks populated htpasswd, ldap, openid, or bearer configuration.",
            "Enable and populate at least one authentication backend under http.auth.")

    # ZOT-003: Over-permissive anonymous accessControl (case-insensitive, report all patterns)
    repos = ac.get("repositories") if isinstance(ac.get("repositories"), dict) else {}
    for pattern, pol in repos.items():
        anon = (pol or {}).get("anonymousPolicy") if isinstance(pol, dict) else []
        if isinstance(anon, list) and any(str(p).lower() in ("create", "update", "delete") for p in anon):
            add("ZOT-003", "CRITICAL", "Anonymous write/delete permitted in accessControl",
                f"Repository pattern '{pattern}' grants anonymousPolicy={anon}.",
                "Restrict anonymousPolicy to [] or ['read'] for public mirrors only.")

    # ZOT-004: Missing or non-positive rate limiting
    rate_val = rl.get("rate")
    try:
        rate_ok = rate_val is not None and float(rate_val) > 0
    except (TypeError, ValueError):
        rate_ok = False
    if not rate_ok:
        add("ZOT-004", "MEDIUM", "HTTP rate limiting disabled or invalid",
            f"http.ratelimit.rate={rate_val!r} is unset or <= 0, leaving APIs open to brute-force/DoS.",
            "Set http.ratelimit.rate to a positive value (e.g. 50-100 req/s).")

    # ZOT-005: Storage garbage collection disabled
    gc_val = storage.get("gc")
    if gc_val is False or str(gc_val).strip().lower() == "false":
        add("ZOT-005", "MEDIUM", "Storage garbage collection disabled",
            "storage.gc=false allows unreferenced blobs to accumulate and exhaust disk.",
            "Set storage.gc: true with an appropriate gcDelay/gcInterval.")

    # ZOT-006: Storage commit fsync disabled
    commit_val = storage.get("commit")
    if commit_val is False or str(commit_val).strip().lower() == "false":
        add("ZOT-006", "LOW", "Storage fsync commit disabled",
            "storage.commit=false risks manifest/blob corruption on sudden power loss.",
            "Set storage.commit: true for durable OCI storage.")

    # ZOT-007: CVE vulnerability scanning disabled
    search = ext.get("search") if isinstance(ext.get("search"), dict) else {}
    cve = search.get("cve") if isinstance(search.get("cve"), dict) else {}
    if not (search.get("enable") and cve):
        add("ZOT-007", "HIGH", "CVE vulnerability scanning extension disabled",
            "extensions.search.cve is not enabled.",
            "Enable extensions.search.enable=true with cve.updateInterval.")

    # ZOT-008: Image signature trust extension disabled
    trust = ext.get("trust") if isinstance(ext.get("trust"), dict) else {}
    if not trust.get("enable", False):
        add("ZOT-008", "HIGH", "Cosign/Notation image signature verification disabled",
            "extensions.trust.enable is false or unset.",
            "Enable extensions.trust.enable=true to verify OCI image signatures.")

    # ZOT-009: Insecure upstream sync registries (case-insensitive http://, report all)
    sync = ext.get("sync") if isinstance(ext.get("sync"), dict) else {}
    for reg in (sync.get("registries") or []):
        if not isinstance(reg, dict):
            continue
        urls = reg.get("urls") or []
        if reg.get("tlsVerify") is False or any(str(u).strip().lower().startswith("http://") for u in urls):
            add("ZOT-009", "HIGH", "Insecure upstream sync registry configuration",
                f"Sync registry {urls} disables tlsVerify or uses plaintext http://.",
                "Use https:// upstream URLs with tlsVerify: true.")

    # ZOT-010: Debug/Trace logging in production
    lvl = str(log.get("level", "info")).lower()
    if lvl in ("debug", "trace"):
        add("ZOT-010", "LOW", "Verbose registry log level",
            f"log.level='{lvl}' may expose sensitive headers or degrade I/O throughput.",
            "Set log.level to 'info' or 'warn'.")

    sev_weight = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(sev_weight[f["severity"]] for f in findings))
    return {"score": score, "total_findings": len(findings), "findings": findings}


def self_test():
    insecure = json.dumps({
        "storage": {"rootDirectory": "/var/lib/zot", "gc": "false", "commit": False},
        "http": {
            "address": "0.0.0.0", "port": "5000",
            "auth": {"htpasswd": {}},
            "ratelimit": {"rate": 0},
            "accessControl": {"repositories": {"**": {"anonymousPolicy": ["READ", "CREATE"]}}},
        },
        "log": {"level": "debug"},
        "extensions": {
            "sync": {"enable": True, "registries": [{"urls": ["HTTP://upstream.local"], "tlsVerify": False}]}
        },
    })
    res_bad = audit_zot_text(insecure)
    ids = {f["id"] for f in res_bad["findings"]}
    expected = {f"ZOT-{i:03d}" for i in range(1, 11)}
    assert expected == ids, f"Rule mismatch: missing={expected - ids}"

    hardened = json.dumps({
        "storage": {"rootDirectory": "/var/lib/zot", "gc": True, "commit": True},
        "http": {
            "address": "[::1]", "port": "5000",
            "auth": {"htpasswd": {"path": "/etc/zot/htpasswd"}},
            "accessControl": {"repositories": {"**": {"anonymousPolicy": []}}},
            "ratelimit": {"rate": 100},
        },
        "log": {"level": "info"},
        "extensions": {
            "search": {"enable": True, "cve": {"updateInterval": "24h"}},
            "trust": {"enable": True, "cosign": True},
            "sync": {"enable": True, "registries": [{"urls": ["https://ghcr.io"], "tlsVerify": True}]},
        },
    })
    res_ok = audit_zot_text(hardened)
    assert res_ok["total_findings"] == 0 and res_ok["score"] == 100, f"Hardened failed: {res_ok}"
    print(f"ZOT AUDITOR SELF-TEST PASS: insecure_findings={res_bad['total_findings']}, hardened_score={res_ok['score']}")


def main():
    p = argparse.ArgumentParser(description="Offline Zot OCI Registry config.json security auditor")
    p.add_argument("config", nargs="?", help="Path to config.json")
    p.add_argument("--json", action="store_true")
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.config:
        p.error("Provide path to config.json or use --self-test")
    try:
        with open(args.config, "r", encoding="utf-8") as fh:
            res = audit_zot_text(fh.read())
    except (OSError, ValueError) as exc:
        print(f"Error reading/auditing {args.config}: {exc}", file=sys.stderr)
        sys.exit(2)
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"Zot Registry Security Score: {res['score']}/100 ({res['total_findings']} findings)")
        for f in res["findings"]:
            print(f"[{f['severity']}] {f['id']} {f['title']}: {f['detail']} -> {f['remediation']}")


if __name__ == "__main__":
    main()
