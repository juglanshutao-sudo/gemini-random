#!/usr/bin/env python3
"""
P07: PeerTube Self-Hosted Federated Video (production.yaml) Security Auditor
Batch: 20261231-gem-60f3 (gem60f3) — V3 Hardened
"""
import argparse
import json
import sys
from pathlib import Path
import yaml

WEAK_SECRETS = {"", "peertube", "changeme", "secret", "password", "123456"}
TRUE_STRS = {"true", "1", "yes", "on"}
FALSE_STRS = {"false", "0", "no", "off"}


def _get(d: dict, *keys, default=None):
    cur = d
    for k in keys:
        if not isinstance(cur, dict) or k not in cur:
            return default
        cur = cur[k]
    return cur


def _as_bool(val, default: bool = False) -> bool:
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return bool(val)
    if isinstance(val, str):
        s = val.strip().lower()
        if s in TRUE_STRS:
            return True
        if s in FALSE_STRS:
            return False
    return default


def audit_config(cfg: dict) -> list:
    if not isinstance(cfg, dict):
        raise ValueError("YAML root must be a mapping")
    findings = []

    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    # 1. Weak secrets.peertube
    sec = str(_get(cfg, "secrets", "peertube", default="") or "")
    if sec.lower() in WEAK_SECRETS or len(sec) < 32:
        add("PT-WEAK-SECRET", "CRITICAL", f"secrets.peertube is missing, default, or < 32 chars (len={len(sec)}).",
            "Generate a 32-byte hex secret (`openssl rand -hex 32`).")

    # 2. HTTPS disabled on public webserver
    if not _as_bool(_get(cfg, "webserver", "https", default=True), default=True):
        add("PT-NO-HTTPS", "HIGH", "webserver.https is false; federation and logins require HTTPS.",
            "Set webserver.https: true behind TLS reverse proxy.")

    # 3. Trust proxy wildcard / true / all
    tp = _get(cfg, "trust_proxy", default=["loopback"])
    tp_list = tp if isinstance(tp, list) else [tp]
    if any(x is True or str(x).strip().lower() in {"true", "*", "all", "0.0.0.0/0", "::/0"} for x in tp_list):
        add("PT-TRUST-PROXY-ALL", "HIGH", f"trust_proxy={tp_list} trusts spoofed X-Forwarded-For from any host.",
            "Restrict trust_proxy to ['loopback'] or exact reverse-proxy CIDRs.")

    # 4. Weak database password
    db_pw = str(_get(cfg, "database", "password", default="") or "")
    if db_pw.lower() in WEAK_SECRETS or len(db_pw) < 12:
        add("PT-WEAK-DB-PASS", "CRITICAL", "database.password is missing, weak, or < 12 chars.",
            "Use a >= 16-char random PostgreSQL password.")

    # 5. Open signup without manual approval
    if _as_bool(_get(cfg, "signup", "enabled", default=False), default=False) and not _as_bool(
        _get(cfg, "signup", "requires_approval", default=False), default=False
    ):
        add("PT-OPEN-SIGNUP-NO-APPROVAL", "MEDIUM", "signup.enabled=true without signup.requires_approval=true risks spam/abuse.",
            "Enable signup.requires_approval: true or disable public signup.")

    # 6. Video import SSRF risk: HTTP import enabled with internal/private IP allowed
    if _as_bool(_get(cfg, "import", "videos", "http", "enabled", default=False), default=False):
        allow_internal = _as_bool(_get(cfg, "import", "videos", "http", "allow_internal_ip", default=False), default=False)
        allow_private = _as_bool(_get(cfg, "import", "videos", "http", "private_ip", default=False), default=False)
        if allow_internal or allow_private:
            add("PT-IMPORT-SSRF", "HIGH", "import.videos.http permits fetching internal/private IPs (SSRF risk).",
                "Disable allow_internal_ip/private_ip or restrict HTTP video imports.")

    # 7. Frameguard disabled
    if not _as_bool(_get(cfg, "security", "frameguard", "enabled", default=True), default=True):
        add("PT-FRAMEGUARD-OFF", "MEDIUM", "security.frameguard.enabled=false exposes instance to clickjacking.",
            "Keep security.frameguard.enabled: true.")

    # 8. Verbose debug/trace/silly logging
    if str(_get(cfg, "log", "level", default="info") or "info").strip().lower() in {"debug", "trace", "silly"}:
        add("PT-DEBUG-LOG", "LOW", f"log.level='{_get(cfg, 'log', 'level')}' may expose sensitive request/token data in logs.",
            "Set log.level: 'info' in production.")

    return findings


def self_test() -> int:
    bad = """
webserver:
  https: "false"
trust_proxy:
  - "all"
database:
  password: "peertube"
secrets:
  peertube: "changeme"
signup:
  enabled: "true"
  requires_approval: false
import:
  videos:
    http:
      enabled: true
      allow_internal_ip: true
security:
  frameguard:
    enabled: false
log:
  level: trace
"""
    good = """
webserver:
  https: true
trust_proxy:
  - loopback
database:
  password: "K9xR4mQ7vL2pZ8wN5yB3"
secrets:
  peertube: "9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d3e2f1a0b"
signup:
  enabled: false
  requires_approval: true
import:
  videos:
    http:
      enabled: true
      allow_internal_ip: false
security:
  frameguard:
    enabled: true
log:
  level: info
"""
    fb, fg = audit_config(yaml.safe_load(bad)), audit_config(yaml.safe_load(good))
    assert len(fb) == 8, f"Expected 8, got {len(fb)}: {[x['id'] for x in fb]}"
    assert len(fg) == 0, f"Expected 0, got {len(fg)}: {[x['id'] for x in fg]}"
    print(f"PEERTUBE SELF-TEST PASS: insecure={len(fb)}, hardened={len(fg)}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="PeerTube production.yaml Security Auditor")
    ap.add_argument("config", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(self_test())
    if not args.config:
        ap.error("Provide YAML path or --self-test")
    try:
        cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
        findings = audit_config(cfg)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(2)
    if args.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['id']}: {f['message']}")
    sys.exit(1 if any(f["severity"] in {"CRITICAL", "HIGH"} for f in findings) else 0)


if __name__ == "__main__":
    main()
