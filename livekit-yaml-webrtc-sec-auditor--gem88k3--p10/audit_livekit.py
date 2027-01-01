#!/usr/bin/env python3
"""Offline security auditor for LiveKit livekit.yaml WebRTC server configurations."""
import argparse
import json
import sys
import yaml

WEAK_SECRETS = {"", "secret", "changeme", "devsecret", "password", "livekit", "123456"}
LOOPBACK_HOSTS = {"127.0.0.1", "::1", "localhost"}
WILDCARD_HOSTS = {"0.0.0.0", "::", "*", ""}


def _extract_host(addr: str) -> str:
    s = (addr or "").strip()
    if not s:
        return ""
    if s.startswith("["):
        end = s.find("]")
        return s[1:end].strip().lower() if end != -1 else s.lower()
    if s.startswith(":"):
        return "" if s[1:].isdigit() else s.lower()
    if s.count(":") == 1:
        return s.rsplit(":", 1)[0].strip().lower()
    return s.lower()


def audit_livekit_text(text: str) -> dict:
    try:
        raw = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML: {exc}") from exc
    if raw is None:
        cfg = {}
    elif isinstance(raw, dict):
        cfg = raw
    else:
        raise ValueError(f"Expected YAML mapping at root, got {type(raw).__name__}")

    findings = []

    def add(rid, sev, title, detail, fix):
        findings.append({"id": rid, "severity": sev, "title": title, "detail": detail, "remediation": fix})

    keys = cfg.get("keys") if isinstance(cfg.get("keys"), dict) else {}
    turn = cfg.get("turn") if isinstance(cfg.get("turn"), dict) else {}
    rtc = cfg.get("rtc") if isinstance(cfg.get("rtc"), dict) else {}
    webhook = cfg.get("webhook") if isinstance(cfg.get("webhook"), dict) else {}
    redis = cfg.get("redis") if isinstance(cfg.get("redis"), dict) else {}
    room = cfg.get("room") if isinstance(cfg.get("room"), dict) else {}
    logging_cfg = cfg.get("logging") if isinstance(cfg.get("logging"), dict) else {}

    # LK-001: Default devkey (case-insensitive) or missing keys
    if not keys or any(str(k).strip().lower() == "devkey" for k in keys):
        add("LK-001", "CRITICAL", "Default 'devkey' or missing API keys",
            "keys contains 'devkey' or is empty, allowing anyone to mint room JWTs.",
            "Remove devkey and generate unique production API keys via livekit-server generate-keys.")

    # LK-002: Short or weak API secret
    for k, sec in keys.items():
        s = str(sec or "")
        if s.lower() in WEAK_SECRETS or len(s) < 32:
            add("LK-002", "CRITICAL", f"Weak LiveKit API secret for key '{k}'",
                f"Secret length={len(s)} (<32 chars) or matches a known weak value.",
                "Use a >=32-char cryptographically random secret per API key.")
            break

    # LK-003: Embedded TURN without TLS
    if turn.get("enabled", False):
        if not turn.get("domain") or (not turn.get("external_tls", False) and not (turn.get("cert_file") and turn.get("key_file"))):
            add("LK-003", "HIGH", "TURN server enabled without TLS certificate/domain",
                "turn.enabled=true lacks domain or cert_file/key_file (or external_tls=true).",
                "Configure turn.domain and valid TLS certificates for TURNS (port 5349/443).")

    # LK-004: Plaintext HTTP webhook endpoints (case-insensitive)
    wh_urls = webhook.get("urls") or []
    if any(str(u).strip().lower().startswith("http://") for u in wh_urls):
        add("LK-004", "HIGH", "Plaintext HTTP webhook URL configured",
            f"webhook.urls includes non-TLS endpoint(s): {wh_urls}.",
            "Use https:// URLs for all LiveKit webhooks.")

    # LK-005: Redis without password
    if redis and redis.get("address") and not redis.get("password"):
        add("LK-005", "HIGH", "Redis configured without authentication password",
            f"redis.address={redis.get('address')} has empty redis.password.",
            "Set a strong redis.password and enable TLS if traversing untrusted networks.")

    # LK-006: Redis TLS disabled on non-loopback address (exact host parsing)
    r_addr = str(redis.get("address", ""))
    r_host = _extract_host(r_addr)
    if r_addr and r_host not in LOOPBACK_HOSTS and not redis.get("use_tls", False):
        add("LK-006", "MEDIUM", "Remote Redis connection without TLS",
            f"redis.address='{r_addr}' (host='{r_host}') has use_tls=false.",
            "Enable redis.use_tls: true for non-loopback Redis clusters.")

    # LK-007: Unbounded or non-positive room.max_participants with auto_create
    mp_raw = room.get("max_participants")
    try:
        mp_ok = mp_raw is not None and int(mp_raw) > 0
    except (TypeError, ValueError):
        mp_ok = False
    if room.get("auto_create", True) and not mp_ok:
        add("LK-007", "MEDIUM", "Unbounded room.max_participants with auto_create=true",
            f"room.max_participants={mp_raw!r}; a single room can exhaust SFU CPU/bandwidth.",
            "Set room.max_participants to a positive integer (e.g. 50-200) or disable room.auto_create.")

    # LK-008: RTC UDP port range missing or too wide/invalid
    p_start_raw, p_end_raw = rtc.get("port_range_start"), rtc.get("port_range_end")
    if p_start_raw is not None and p_end_raw is not None:
        try:
            p_start, p_end = int(p_start_raw), int(p_end_raw)
            if p_end <= p_start or (p_end - p_start) > 20000:
                add("LK-008", "MEDIUM", "Misconfigured RTC UDP port range",
                    f"rtc.port_range_start={p_start}, port_range_end={p_end}.",
                    "Use a bounded dedicated UDP range such as 50000-60000.")
        except (TypeError, ValueError):
            add("LK-008", "MEDIUM", "Non-numeric RTC UDP port range",
                f"rtc.port_range_start={p_start_raw!r}, port_range_end={p_end_raw!r}.",
                "Use integer port bounds such as 50000 and 60000.")

    # LK-009: Debug logging in production
    lvl = str(logging_cfg.get("level", "info")).lower()
    if lvl in ("debug", "trace"):
        add("LK-009", "LOW", "Verbose LiveKit logging level",
            f"logging.level='{lvl}' increases log volume and may capture signaling metadata.",
            "Set logging.level to 'info' or 'warn' in production.")

    # LK-010: Prometheus port exposed on missing or wildcard bind_addresses
    bind_addrs = cfg.get("bind_addresses") or []
    has_wildcard_bind = not bind_addrs or any(_extract_host(str(a)) in WILDCARD_HOSTS for a in bind_addrs)
    if cfg.get("prometheus_port") and has_wildcard_bind:
        add("LK-010", "LOW", "Prometheus port enabled without restricted bind_addresses",
            f"prometheus_port={cfg.get('prometheus_port')} with bind_addresses={bind_addrs} may expose metrics publicly.",
            "Restrict bind_addresses to internal interfaces or firewall prometheus_port.")

    sev_weight = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(sev_weight[f["severity"]] for f in findings))
    return {"score": score, "total_findings": len(findings), "findings": findings}


def self_test():
    insecure = """
bind_addresses:
  - 0.0.0.0
keys:
  DevKey: secret
turn:
  enabled: true
webhook:
  urls:
    - HTTP://hooks.internal.local/livekit
redis:
  address: 127.0.0.1.evil.com:6379
room:
  auto_create: true
  max_participants: -1
rtc:
  port_range_start: "10000"
  port_range_end: "60000"
logging:
  level: debug
prometheus_port: 6789
"""
    res_bad = audit_livekit_text(insecure)
    ids = {f["id"] for f in res_bad["findings"]}
    expected = {f"LK-{i:03d}" for i in range(1, 11)}
    assert expected == ids, f"Missing rules: {expected - ids}"

    hardened = """
bind_addresses:
  - 10.10.0.2
keys:
  APIprod987654321: 9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d3e2f1a0b
turn:
  enabled: true
  domain: turn.example.org
  cert_file: /etc/livekit/turn.crt
  key_file: /etc/livekit/turn.key
webhook:
  api_key: APIprod987654321
  urls:
    - https://hooks.example.org/livekit
redis:
  address: "[::1]:6379"
  password: strong-redis-secret-value-2027
  use_tls: false
room:
  auto_create: false
  max_participants: 100
rtc:
  port_range_start: 50000
  port_range_end: 60000
logging:
  level: info
prometheus_port: 6789
"""
    res_ok = audit_livekit_text(hardened)
    assert res_ok["total_findings"] == 0 and res_ok["score"] == 100, f"Hardened failed: {res_ok}"
    print(f"LIVEKIT AUDITOR SELF-TEST PASS: insecure_findings={res_bad['total_findings']}, hardened_score={res_ok['score']}")


def main():
    p = argparse.ArgumentParser(description="Offline LiveKit livekit.yaml security auditor")
    p.add_argument("config", nargs="?", help="Path to livekit.yaml")
    p.add_argument("--json", action="store_true")
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.config:
        p.error("Provide path to livekit.yaml or use --self-test")
    try:
        with open(args.config, "r", encoding="utf-8") as fh:
            res = audit_livekit_text(fh.read())
    except (OSError, ValueError) as exc:
        print(f"Error reading/auditing {args.config}: {exc}", file=sys.stderr)
        sys.exit(2)
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"LiveKit Security Score: {res['score']}/100 ({res['total_findings']} findings)")
        for f in res["findings"]:
            print(f"[{f['severity']}] {f['id']} {f['title']}: {f['detail']} -> {f['remediation']}")


if __name__ == "__main__":
    main()
