#!/usr/bin/env python3
"""Offline security auditor for InfluxDB v2 config.toml and .env files."""
from __future__ import annotations
import argparse, json, re, tomllib
from pathlib import Path
from typing import Any

WEAK_SECRETS = {"admin", "password", "influxdb", "changeme", "my-super-secret-auth-token", "test", "root"}

def parse_env(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip()
        m_dq = re.match(r'^"((?:\\.|[^"\\])*)"(?:\s+#.*)?$', v)
        m_sq = re.match(r"^'([^']*)'(?:\s+#.*)?$", v)
        if m_dq:
            v = m_dq.group(1)
        elif m_sq:
            v = m_sq.group(1)
        else:
            v = re.split(r"\s+#", v, maxsplit=1)[0].strip()
        out[k] = v
    return out

def _get(cfg: dict[str, Any], env: dict[str, str], toml_key: str, env_key: str, default: Any = None) -> Any:
    if toml_key in cfg:
        return cfg[toml_key]
    if env_key in env:
        return env[env_key]
    return default

def _as_bool(v: Any, default: bool = False) -> bool:
    if v is None:
        return default
    if isinstance(v, bool):
        return v
    return str(v).strip().lower() in {"1", "true", "yes", "on"}

def _parse_session_minutes(val: Any, default: int = 60) -> int:
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        return int(val)
    s = str(val or "").strip().lower()
    if not s:
        return default
    m = re.match(r"^(\d+)\s*([smhd]?)$", s)
    if not m:
        return default
    num, unit = int(m.group(1)), m.group(2)
    if unit == "h":
        return num * 60
    if unit == "d":
        return num * 1440
    if unit == "s":
        return max(1, num // 60)
    return num

def _parse_int(val: Any, default: int = 0) -> int:
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        return int(val)
    s = str(val or "").strip()
    try:
        return int(s)
    except ValueError:
        return default

def _is_public_bind(bind_addr: str) -> bool:
    s = bind_addr.strip()
    return (
        s in {"0.0.0.0", "::", "[::]", ""}
        or s.startswith(":")
        or s.startswith("0.0.0.0:")
        or s.startswith("[::]:")
    )

def audit_influxdb(toml_text: str = "", env_text: str = "") -> dict[str, Any]:
    cfg = tomllib.loads(toml_text) if toml_text.strip() else {}
    env = parse_env(env_text) if env_text.strip() else {}
    findings: list[dict[str, str]] = []

    def add(rule_id: str, severity: str, title: str, detail: str, remediation: str) -> None:
        findings.append({"rule_id": rule_id, "severity": severity, "title": title, "detail": detail, "remediation": remediation})

    tls_cert = _get(cfg, env, "tls-cert", "INFLUXD_TLS_CERT", "")
    tls_key = _get(cfg, env, "tls-key", "INFLUXD_TLS_KEY", "")
    bind_addr = str(_get(cfg, env, "http-bind-address", "INFLUXD_HTTP_BIND_ADDRESS", ":8086"))
    public_bind = _is_public_bind(bind_addr)

    if not (tls_cert and tls_key):
        add("INFLUX-001", "CRITICAL", "TLS disabled on InfluxDB HTTP API",
            f"http-bind-address={bind_addr!r} runs plaintext HTTP without tls-cert and tls-key.",
            "Configure tls-cert and tls-key (or terminate TLS on a loopback-only reverse proxy).")

    tls_min = str(_get(cfg, env, "tls-min-version", "INFLUXD_TLS_MIN_VERSION", "1.2"))
    if tls_min in {"1.0", "1.1"}:
        add("INFLUX-002", "HIGH", "Deprecated TLS minimum version",
            f"tls-min-version={tls_min!r} permits deprecated TLS protocols.",
            "Set tls-min-version = '1.2' or '1.3' and enable tls-strict-ciphers = true.")

    if not _as_bool(_get(cfg, env, "pprof-disabled", "INFLUXD_PPROF_DISABLED", False)):
        add("INFLUX-003", "HIGH", "Profiling endpoint /debug/pprof enabled",
            "pprof-disabled is false or omitted, exposing Go runtime profiling data.",
            "Set pprof-disabled = true in production config.toml.")

    if not _as_bool(_get(cfg, env, "hardening-enabled", "INFLUXD_HARDENING_ENABLED", False)):
        add("INFLUX-004", "HIGH", "SSRF/Flux hardening disabled",
            "hardening-enabled is false; Flux http.post/sql.from can target loopback/private metadata IPs.",
            "Set hardening-enabled = true to restrict outbound private-network requests.")

    init_tok = env.get("DOCKER_INFLUXDB_INIT_ADMIN_TOKEN", "")
    init_pwd = env.get("DOCKER_INFLUXDB_INIT_PASSWORD", "")
    if (init_tok and (len(init_tok) < 24 or init_tok.lower() in WEAK_SECRETS)) or (init_pwd and (len(init_pwd) < 12 or init_pwd.lower() in WEAK_SECRETS)):
        add("INFLUX-005", "CRITICAL", "Weak or hardcoded bootstrap admin credentials",
            "DOCKER_INFLUXDB_INIT_ADMIN_TOKEN or DOCKER_INFLUXDB_INIT_PASSWORD is weak or hardcoded.",
            "Use Docker/K8s secret files (*_FILE) with high-entropy >= 32-char tokens.")

    if public_bind and not _as_bool(_get(cfg, env, "ui-disabled", "INFLUXD_UI_DISABLED", False)):
        add("INFLUX-006", "MEDIUM", "Web UI exposed on public interface",
            f"UI is enabled on public bind address {bind_addr!r}.",
            "Set ui-disabled = true on public API nodes or restrict access to loopback/VPN.")

    if not _as_bool(_get(cfg, env, "reporting-disabled", "INFLUXD_REPORTING_DISABLED", False)):
        add("INFLUX-007", "LOW", "Usage telemetry reporting enabled",
            "reporting-disabled is false/omitted, sending periodic telemetry to InfluxData.",
            "Set reporting-disabled = true for air-gapped or privacy-sensitive deployments.")

    sess_len = _parse_session_minutes(_get(cfg, env, "session-length", "INFLUXD_SESSION_LENGTH", 60), 60)
    q_mem = _parse_int(_get(cfg, env, "query-memory-bytes", "INFLUXD_QUERY_MEMORY_BYTES", 0), 0)
    if sess_len > 60 or q_mem <= 0:
        add("INFLUX-008", "MEDIUM", "Excessive session timeout or unbounded query memory",
            f"session-length={sess_len}m, query-memory-bytes={q_mem} (<=0 means unbounded OOM risk).",
            "Cap session-length <= 60 and set a positive query-memory-bytes limit.")

    weights = {"CRITICAL": 30, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(weights.get(f["severity"], 5) for f in findings))
    return {"score": score, "findings_count": len(findings), "findings": findings}

def _self_test() -> None:
    bad_toml = """
http-bind-address = "0.0.0.0"
tls-min-version = "1.0"
pprof-disabled = false
hardening-enabled = false
session-length = "2h"
query-memory-bytes = -1
"""
    bad_env = 'DOCKER_INFLUXDB_INIT_ADMIN_TOKEN="my-super-secret-auth-token" # bad\nDOCKER_INFLUXDB_INIT_PASSWORD=admin\n'
    r_bad = audit_influxdb(bad_toml, bad_env)
    ids = {f["rule_id"] for f in r_bad["findings"]}
    expected = {f"INFLUX-00{i}" for i in range(1, 9)}
    assert expected == ids, f"Mismatch: {expected ^ ids}"
    assert r_bad["score"] == 0

    good_toml = """
http-bind-address = "127.0.0.1:8086"
tls-cert = "/etc/influxdb/tls.crt"
tls-key = "/etc/influxdb/tls.key"
tls-min-version = "1.3"
pprof-disabled = true
hardening-enabled = true
ui-disabled = true
reporting-disabled = true
session-length = "30m"
query-memory-bytes = 1073741824
"""
    r_good = audit_influxdb(good_toml, "")
    assert r_good["findings_count"] == 0 and r_good["score"] == 100, f"Unexpected: {r_good}"
    print(f"P06 INFLUXDB AUDITOR SELF-TEST PASS (insecure={len(ids)} rules, secure_score={r_good['score']})")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="InfluxDB v2 Security Config Auditor")
    ap.add_argument("--toml", help="Path to config.toml")
    ap.add_argument("--env", help="Path to .env file")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test or (not args.toml and not args.env):
        _self_test()
    else:
        tt = Path(args.toml).read_text(encoding="utf-8") if args.toml else ""
        et = Path(args.env).read_text(encoding="utf-8") if args.env else ""
        print(json.dumps(audit_influxdb(tt, et), indent=2, ensure_ascii=False))
