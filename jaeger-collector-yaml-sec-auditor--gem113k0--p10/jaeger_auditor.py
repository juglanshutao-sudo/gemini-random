#!/usr/bin/env python3
"""Offline security auditor for Jaeger v2 (OTel-based) config.yaml and .env files."""
from __future__ import annotations
import argparse, json, re
from pathlib import Path
from typing import Any
import yaml

SECRET_KEY_RE = re.compile(r"(password|secret|token|api_key|authorization|bearer|credential|private_key)", re.I)
ENV_REF_RE = re.compile(r"\$\{env:([A-Za-z_][A-Za-z0-9_]*)\}")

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

def _expand_env(val: Any, env: dict[str, str]) -> Any:
    if isinstance(val, str):
        return ENV_REF_RE.sub(lambda m: env.get(m.group(1), m.group(0)), val)
    if isinstance(val, dict):
        return {k: _expand_env(v, env) for k, v in val.items()}
    if isinstance(val, list):
        return [_expand_env(v, env) for v in val]
    return val

def _is_public_ep(ep: str) -> bool:
    s = str(ep or "").strip()
    if not s:
        return False
    # Strip scheme if present
    s = re.sub(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", "", s)
    if s.startswith("["):
        end = s.find("]")
        host = s[1:end].lower() if end != -1 else s.lower()
    elif s.startswith("::1"):
        host = "::1"
    elif s.startswith(":"):
        host = "" if not s.startswith("::") else "::"
    else:
        host = s.rsplit(":", 1)[0].lower() if ":" in s else s.lower()
    if host in {"127.0.0.1", "localhost", "::1"}:
        return False
    return host in {"", "0.0.0.0", "::", "*"}

def _truthy(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    return str(val).strip().lower() in {"true", "1", "yes"}

def audit_jaeger(yaml_text: str = "", env_text: str = "") -> dict[str, Any]:
    raw_cfg = yaml.safe_load(yaml_text) if yaml_text.strip() else {}
    if not isinstance(raw_cfg, dict):
        raw_cfg = {}
    env = parse_env(env_text) if env_text.strip() else {}
    cfg = _expand_env(raw_cfg, env)
    findings: list[dict[str, str]] = []

    def add(rule_id: str, severity: str, title: str, detail: str, remediation: str) -> None:
        findings.append({"rule_id": rule_id, "severity": severity, "title": title, "detail": detail, "remediation": remediation})

    receivers = cfg.get("receivers") if isinstance(cfg.get("receivers"), dict) else {}
    exporters = cfg.get("exporters") if isinstance(cfg.get("exporters"), dict) else {}
    extensions = cfg.get("extensions") if isinstance(cfg.get("extensions"), dict) else {}
    service = cfg.get("service") if isinstance(cfg.get("service"), dict) else {}

    pub_notls: list[str] = []
    cors_wildcard = False
    for rname, rval in receivers.items():
        if not isinstance(rval, dict):
            continue
        protos = rval.get("protocols") if isinstance(rval.get("protocols"), dict) else {"default": rval}
        for pname, pval in protos.items():
            if not isinstance(pval, dict):
                continue
            ep = str(pval.get("endpoint") or "")
            tls = pval.get("tls")
            has_tls = isinstance(tls, dict) and bool(tls.get("cert_file") and tls.get("key_file")) and not _truthy(tls.get("insecure", False))
            if _is_public_ep(ep) and not has_tls:
                pub_notls.append(f"{rname}.{pname}({ep})")
            cors = pval.get("cors") or {}
            if isinstance(cors, dict) and "*" in (cors.get("allowed_origins") or []):
                cors_wildcard = True
    if pub_notls:
        add("JAEGER-001", "HIGH", "Trace receiver exposed publicly without TLS",
            f"Plaintext public receivers: {', '.join(pub_notls)}.",
            "Bind receivers to loopback/internal VPC IP or configure tls.cert_file & tls.key_file.")

    jq = extensions.get("jaeger_query") or {}
    if isinstance(jq, dict):
        http_cfg = jq.get("http") if isinstance(jq.get("http"), dict) else jq
        q_ep = str(http_cfg.get("endpoint") or "")
        q_tls = http_cfg.get("tls")
        q_has_tls = isinstance(q_tls, dict) and bool(q_tls.get("cert_file") and q_tls.get("key_file")) and not _truthy(q_tls.get("insecure", False))
        q_has_auth = bool(http_cfg.get("auth"))
        if _is_public_ep(q_ep) and (not q_has_tls or not q_has_auth):
            add("JAEGER-002", "HIGH", "Jaeger Query UI/API publicly exposed without TLS/Auth",
                f"jaeger_query endpoint={q_ep!r}, tls={q_has_tls}, auth={q_has_auth}.",
                "Require TLS and OIDC/bearer auth extension or place Jaeger Query behind an authenticating proxy.")
        q_cors = http_cfg.get("cors") or {}
        if isinstance(q_cors, dict) and "*" in (q_cors.get("allowed_origins") or []):
            cors_wildcard = True

    skip_verify_hits: list[str] = []
    def _scan_skip_verify(obj: Any, path: str) -> None:
        if isinstance(obj, dict):
            for k, v in obj.items():
                kp = f"{path}.{k}"
                if str(k) == "insecure_skip_verify" and _truthy(v):
                    skip_verify_hits.append(kp)
                else:
                    _scan_skip_verify(v, kp)
        elif isinstance(obj, list):
            for idx, it in enumerate(obj):
                _scan_skip_verify(it, f"{path}[{idx}]")
    for section_name, section in (("receivers", receivers), ("exporters", exporters), ("extensions", extensions)):
        _scan_skip_verify(section, section_name)
    if skip_verify_hits:
        add("JAEGER-003", "CRITICAL", "TLS certificate verification disabled (insecure_skip_verify)",
            f"Found insecure_skip_verify=true in {', '.join(skip_verify_hits)}.",
            "Remove insecure_skip_verify and supply a trusted ca_file for storage/exporter TLS.")

    if cors_wildcard:
        add("JAEGER-004", "HIGH", "Wildcard CORS allowed_origins",
            "allowed_origins contains '*' on OTLP/Query HTTP endpoint.",
            "Restrict cors.allowed_origins to explicit trusted frontend origins.")

    secret_hits: list[str] = []
    def _scan_secrets(obj: Any, path: str = "") -> None:
        if isinstance(obj, dict):
            for k, v in obj.items():
                kp = f"{path}.{k}" if path else str(k)
                if SECRET_KEY_RE.search(str(k)) and isinstance(v, str):
                    if v and not v.startswith("${"):
                        secret_hits.append(kp)
                else:
                    _scan_secrets(v, kp)
        elif isinstance(obj, list):
            for idx, it in enumerate(obj):
                _scan_secrets(it, f"{path}[{idx}]")
    _scan_secrets(raw_cfg)
    for ek, ev in env.items():
        if SECRET_KEY_RE.search(ek) and ev and not ev.startswith("${"):
            secret_hits.append(f"env:{ek}")
    if secret_hits:
        add("JAEGER-005", "CRITICAL", "Plaintext credentials hardcoded in Jaeger config/.env",
            f"Hardcoded secret fields: {', '.join(secret_hits)}.",
            "Reference secrets via ${env:VAR} injected by a secret manager or mounted secret files.")

    dbg_hits: list[str] = []
    for ext_name in ("pprof", "zpages"):
        ext = extensions.get(ext_name)
        if isinstance(ext, dict) and _is_public_ep(str(ext.get("endpoint") or "")):
            dbg_hits.append(f"{ext_name}({ext.get('endpoint')})")
    if dbg_hits:
        add("JAEGER-006", "HIGH", "Debug extensions exposed on public interface",
            f"Public debug endpoints: {', '.join(dbg_hits)}.",
            "Bind pprof/zpages strictly to 127.0.0.1 or remove them from production service.extensions.")

    pipelines = service.get("pipelines") if isinstance(service.get("pipelines"), dict) else {}
    traces_pipe = pipelines.get("traces") if isinstance(pipelines.get("traces"), dict) else {}
    procs = traces_pipe.get("processors")
    if not isinstance(procs, list) or not any("memory_limiter" in str(p) for p in procs):
        add("JAEGER-007", "MEDIUM", "Missing memory_limiter processor in traces pipeline",
            f"service.pipelines.traces.processors={procs} lacks memory_limiter (OOM DoS risk).",
            "Add memory_limiter as the first processor in the traces pipeline.")

    telemetry = service.get("telemetry") if isinstance(service.get("telemetry"), dict) else {}
    telemetry_logs = telemetry.get("logs") if isinstance(telemetry.get("logs"), dict) else {}
    if str(telemetry_logs.get("level") or "").lower() == "debug":
        add("JAEGER-008", "MEDIUM", "Verbose debug telemetry logging enabled",
            "service.telemetry.logs.level=debug may leak span attributes and sensitive headers.",
            "Set telemetry.logs.level to 'info' or 'warn' in production.")

    weights = {"CRITICAL": 30, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(weights.get(f["severity"], 5) for f in findings))
    return {"score": score, "findings_count": len(findings), "findings": findings}

def _self_test() -> None:
    assert not _is_public_ep("::1:4317") and not _is_public_ep("[::1]:4317")
    assert _is_public_ep("[::]:4317") and _is_public_ep("0.0.0.0:4317")

    bad_yaml = """
extensions:
  jaeger_query:
    http:
      endpoint: ${env:QUERY_BIND}
      tls:
        cert_file: /etc/jaeger/tls.crt
        key_file: /etc/jaeger/tls.key
        insecure: true
      cors:
        allowed_origins: ["*"]
  pprof:
    endpoint: 0.0.0.0:1777
  jaeger_storage:
    backends:
      es_store:
        elasticsearch:
          server_urls: ["https://es.internal:9200"]
          auth:
            basic:
              username: elastic
              password: PlaintextPassword123!
          tls:
            insecure_skip_verify: "true"
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
service:
  telemetry:
    logs:
      level: debug
  pipelines:
    traces:
      receivers: [otlp]
      processors: [batch]
"""
    bad_env = 'QUERY_BIND="0.0.0.0:16686" # public\nES_PASSWORD=$ecret123\n'
    r_bad = audit_jaeger(bad_yaml, bad_env)
    ids = {f["rule_id"] for f in r_bad["findings"]}
    expected = {f"JAEGER-00{i}" for i in range(1, 9)}
    assert expected == ids, f"Mismatch: {expected ^ ids}"
    assert r_bad["score"] == 0

    good_yaml = """
extensions:
  oidc: {}
  jaeger_query:
    http:
      endpoint: "[::1]:16686"
      auth:
        authenticator: oidc
      tls:
        cert_file: /etc/jaeger/tls.crt
        key_file: /etc/jaeger/tls.key
      cors:
        allowed_origins: ["https://tracing.internal.example"]
  pprof:
    endpoint: 127.0.0.1:1777
  jaeger_storage:
    backends:
      es_store:
        elasticsearch:
          server_urls: ["https://es.internal:9200"]
          auth:
            basic:
              username: elastic
              password: ${env:ES_PASSWORD}
          tls:
            ca_file: /etc/jaeger/ca.crt
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: "::1:4317"
service:
  telemetry:
    logs:
      level: info
  pipelines:
    traces:
      receivers: [otlp]
      processors: [memory_limiter, batch]
"""
    r_good = audit_jaeger(good_yaml, "")
    assert r_good["findings_count"] == 0 and r_good["score"] == 100, f"Unexpected: {r_good}"
    print(f"P10 JAEGER AUDITOR SELF-TEST PASS (insecure={len(ids)} rules, secure_score={r_good['score']})")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Jaeger Collector YAML/.env Security Auditor")
    ap.add_argument("--yaml", dest="yaml_path", help="Path to Jaeger config.yaml")
    ap.add_argument("--env", dest="env_path", help="Path to .env file")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test or (not args.yaml_path and not args.env_path):
        _self_test()
    else:
        yt = Path(args.yaml_path).read_text(encoding="utf-8") if args.yaml_path else ""
        et = Path(args.env_path).read_text(encoding="utf-8") if args.env_path else ""
        print(json.dumps(audit_jaeger(yt, et), indent=2, ensure_ascii=False))
