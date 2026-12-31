#!/usr/bin/env python3
"""Self-hosted SigNoz Observability Stack .env / compose Security Auditor (Batch 72 P10).
Offline static security scanner for SigNoz .env and docker-compose configurations.
"""
from __future__ import annotations
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

WEAK_SECRETS = {"", "secret", "signoz", "changeme", "password", "clickhouse", "default", "my-secret-key"}


def _unescape_double_quoted(s: str) -> str:
    return re.sub(
        r'\\([\\nrt"])',
        lambda m: {"\\": "\\", "n": "\n", "r": "\r", "t": "\t", '"': '"'}.get(m.group(1), m.group(0)),
        s,
    )


def parse_env_text(text: str) -> dict[str, str]:
    env: dict[str, str] = {}
    for raw in text.lstrip("\ufeff").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip()
        if not k:
            continue
        if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
            q = v[0]
            v = v[1:-1]
            if q == '"':
                v = _unescape_double_quoted(v)
        else:
            v = re.sub(r"\s+#.*$", "", v).strip()
        env[k] = v
    return env


def is_truthy(v: str | None) -> bool:
    return (v or "").strip().lower() in ("true", "1", "yes", "on")


def _extract_host(host_or_hostport: str) -> str:
    s = (host_or_hostport or "").strip().lower()
    if not s:
        return ""
    if s.startswith("["):
        # IPv6 literal like [::1]:9000
        end = s.find("]")
        return s[1:end] if end != -1 else s.strip("[]")
    if s.count(":") == 1:
        return s.split(":", 1)[0]
    return s


def is_local(host: str) -> bool:
    h = _extract_host(host)
    if not h:
        return False
    return h in ("localhost", "127.0.0.1", "::1", "clickhouse", "alertmanager")


def _strip_yaml_comments(text: str) -> str:
    lines = []
    for raw in text.splitlines():
        stripped = raw.lstrip()
        if stripped.startswith("#"):
            continue
        # Remove trailing unquoted inline comment
        line = re.sub(r"\s+#.*$", "", raw)
        lines.append(line)
    return "\n".join(lines)


def audit_signoz(env: dict[str, str], compose_text: str = "") -> dict:
    findings: list[dict] = []

    def add(rule_id: str, severity: str, key: str, message: str, remediation: str):
        findings.append({
            "rule_id": rule_id,
            "severity": severity,
            "key": key,
            "message": message,
            "remediation": remediation,
        })

    # 1. JWT Secret
    jwt = env.get("SIGNOZ_JWT_SECRET", env.get("JWT_SECRET", ""))
    if not jwt or jwt.lower() in WEAK_SECRETS or len(jwt) < 32:
        add("SNZ-001", "CRITICAL", "SIGNOZ_JWT_SECRET", "SigNoz JWT 签名密钥缺失、为默认值或长度不足 32 字符。", "设置 >=32 字节的高熵随机 SIGNOZ_JWT_SECRET。")

    # 2. ClickHouse Password
    ch_pass = env.get("CLICKHOUSE_PASSWORD", "")
    if not ch_pass or ch_pass.lower() in WEAK_SECRETS or len(ch_pass) < 12:
        add("SNZ-002", "CRITICAL", "CLICKHOUSE_PASSWORD", "ClickHouse 后端存储密码缺失或过弱，可导致全量遥测日志与链路数据泄露。", "配置 >=12 位随机 CLICKHOUSE_PASSWORD 并禁用 default 空密码登录。")

    # 3. Remote ClickHouse TLS
    ch_host = env.get("CLICKHOUSE_HOST", "")
    if ch_host and not is_local(ch_host) and not is_truthy(env.get("CLICKHOUSE_SECURE", env.get("CLICKHOUSE_TLS", ""))):
        add("SNZ-003", "HIGH", "CLICKHOUSE_HOST", f"远程 ClickHouse ({ch_host}) 未开启 TLS 加密。", "启用 ClickHouse 9440/8443 TLS 端口并设置 CLICKHOUSE_SECURE=true。")

    # 4. OTLP insecure ingestion
    if is_truthy(env.get("OTEL_EXPORTER_OTLP_INSECURE")):
        add("SNZ-004", "HIGH", "OTEL_EXPORTER_OTLP_INSECURE", "OTEL_EXPORTER_OTLP_INSECURE=true 以明文传输 Traces/Logs/Metrics。", "生产跨主机采集应关闭 insecure 并配置 mTLS/TLS。")

    # 5. Auth / Anonymous access
    if env.get("SIGNOZ_AUTH_ENABLED", "").strip().lower() == "false" or is_truthy(env.get("ALLOW_ANONYMOUS")):
        add("SNZ-005", "CRITICAL", "SIGNOZ_AUTH_ENABLED", "关闭了 SigNoz 认证或允许匿名访问，任意用户可读取监控与告警配置。", "强制开启认证并接入 SSO/SAML。")

    # 6. Alertmanager / Frontend HTTP check (strict urlparse hostname check, blocks localhost.evil.com)
    for k in ("ALERTMANAGER_API_PREFIX", "FRONTEND_API_ENDPOINT"):
        val = env.get(k, "").strip()
        if not val:
            continue
        parsed = urlparse(val)
        if parsed.scheme.lower() == "http" and not is_local(parsed.hostname or ""):
            add("SNZ-006", "HIGH", k, f"{k} 对外部地址 ({parsed.hostname or val}) 使用明文 HTTP。", "改用 HTTPS 端点。")

    # 7. Compose exposed sensitive ports (0.0.0.0, [::], bare host:container, or remapped container port)
    if compose_text:
        clean_compose = _strip_yaml_comments(compose_text)
        for port, name in (("9000", "ClickHouse Native"), ("8123", "ClickHouse HTTP"), ("4317", "OTLP gRPC"), ("4318", "OTLP HTTP")):
            exposed = False
            for line in clean_compose.splitlines():
                m = re.search(rf'^\s*-\s*["\']?([^"\'\s]+)["\']?\s*$', line)
                if not m:
                    continue
                mapping = m.group(1).split("/")[0]
                # Skip loopback-bound mappings
                if mapping.startswith(("127.0.0.1:", "localhost:", "[::1]:")):
                    continue
                if re.search(rf'(?:^(?:0\.0\.0\.0:|\[::\]:)?\d+:){port}$', mapping) or mapping == f"{port}:{port}":
                    exposed = True
                    break
            if exposed:
                sev = "CRITICAL" if port in ("9000", "8123") else "HIGH"
                add("SNZ-007", sev, f"compose:port_{port}", f"docker-compose 将 {name} ({port}) 直接暴露到公网/0.0.0.0。", f"绑定至 127.0.0.1:{port}:{port} 或仅保留 Docker 内网通信。")

    weights = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(weights.get(f["severity"], 0) for f in findings))
    return {
        "score": score,
        "finding_count": len(findings),
        "severity_counts": {s: sum(1 for f in findings if f["severity"] == s) for s in ("CRITICAL", "HIGH", "MEDIUM", "LOW")},
        "findings": findings,
    }


def self_test() -> None:
    vuln_env = """
    SIGNOZ_JWT_SECRET=secret
    CLICKHOUSE_PASSWORD=
    CLICKHOUSE_HOST=ch.prod.internal:9000
    OTEL_EXPORTER_OTLP_INSECURE=true
    SIGNOZ_AUTH_ENABLED=false
    FRONTEND_API_ENDPOINT=http://localhost.evil.com
    """
    vuln_compose = 'services:\n  clickhouse:\n    ports:\n      - 19000:9000\n      - "[::]:4317:4317"\n'
    rv = audit_signoz(parse_env_text(vuln_env), vuln_compose)
    assert rv["severity_counts"]["CRITICAL"] >= 4 and rv["score"] == 0, rv
    assert any(f["rule_id"] == "SNZ-006" for f in rv["findings"]), rv
    assert any(f["key"] == "compose:port_9000" for f in rv["findings"]), rv
    assert any(f["key"] == "compose:port_4317" for f in rv["findings"]), rv

    hard_env = """
    SIGNOZ_JWT_SECRET="e4d909c290d0fb1ca068ffaddf22cbd0a1b2c3d4"
    CLICKHOUSE_PASSWORD="P8!mK3@qR7#vX2$zN9"
    CLICKHOUSE_HOST=localhost:9000
    OTEL_EXPORTER_OTLP_INSECURE=false
    SIGNOZ_AUTH_ENABLED=true
    FRONTEND_API_ENDPOINT=https://obs.example.com
    """
    hard_compose = 'services:\n  clickhouse:\n    ports:\n      # - "0.0.0.0:9000:9000"\n      - "127.0.0.1:9000:9000"\n'
    rh = audit_signoz(parse_env_text(hard_env), hard_compose)
    assert rh["finding_count"] == 0 and rh["score"] == 100, rh
    print(f"SIGNOZ AUDIT SELF-TEST PASS: vuln_findings={rv['finding_count']}, hardened_score={rh['score']}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Self-hosted SigNoz Security Auditor")
    ap.add_argument("env_file", nargs="?")
    ap.add_argument("--compose", help="Optional docker-compose.yaml path")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.env_file:
        ap.error("Provide env_file or --self-test")
    env = parse_env_text(Path(args.env_file).read_text(encoding="utf-8"))
    comp = Path(args.compose).read_text(encoding="utf-8") if args.compose else ""
    res = audit_signoz(env, comp)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"Security Score: {res['score']}/100 | Findings: {res['finding_count']}")
        for f in res["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} ({f['key']}): {f['message']} -> {f['remediation']}")
    sys.exit(1 if res["severity_counts"]["CRITICAL"] > 0 else 0)


if __name__ == "__main__":
    main()
