#!/usr/bin/env python3
"""Offline Apache Kafka server.properties Security Auditor CLI (rules KFK-001 to KFK-006, V3)."""
import argparse, json, re

def parse_props(text: str) -> dict:
    props = {}
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        i += 1
        if not line or line.startswith("#") or line.startswith("!"):
            continue
        while line.endswith("\\") and i < len(lines):
            line = line[:-1] + lines[i].lstrip()
            i += 1
        m = re.split(r"\s*[=:]\s*", line, maxsplit=1)
        if len(m) == 2:
            props[m[0].strip()] = m[1].strip()
    return props

def parse_protocol_map(sec_map_str: str) -> dict:
    out = {}
    for entry in sec_map_str.split(","):
        if ":" in entry:
            k, v = entry.split(":", 1)
            out[k.strip().upper()] = v.strip().upper()
    return out

def audit_kafka(text: str):
    p = parse_props(text)
    findings = []
    listeners = p.get("listeners", "")
    sec_map_str = p.get("listener.security.protocol.map", "")
    pmap = parse_protocol_map(sec_map_str)

    # KFK-001: PLAINTEXT or SASL_PLAINTEXT listener exposed
    if re.search(r"\b(?:SASL_)?PLAINTEXT://", listeners, re.I) or any(v in ("PLAINTEXT", "SASL_PLAINTEXT") for v in pmap.values()):
        findings.append({"rule": "KFK-001", "severity": "CRITICAL", "msg": "存在 PLAINTEXT 或 SASL_PLAINTEXT 明文监听协议，流量未加密。"})

    # KFK-002: Unencrypted inter-broker communication (resolve inter.broker.listener.name if set)
    ib_name = p.get("inter.broker.listener.name", "").strip().upper()
    if ib_name:
        ib = pmap.get(ib_name, ib_name)
    else:
        ib = p.get("security.inter.broker.protocol", "PLAINTEXT").upper()
    if ib in ("PLAINTEXT", "SASL_PLAINTEXT"):
        findings.append({"rule": "KFK-002", "severity": "HIGH", "msg": f"Broker 间复制协议为 {ib}，未启用 TLS 加密。"})

    # KFK-003: Authorizer missing/empty or allow.everyone=true
    if not p.get("authorizer.class.name", "").strip():
        findings.append({"rule": "KFK-003", "severity": "HIGH", "msg": "未配置有效的 authorizer.class.name，缺少 ACL 鉴权。"})
    if p.get("allow.everyone.if.no.acl.found", "false").lower() == "true":
        findings.append({"rule": "KFK-003B", "severity": "CRITICAL", "msg": "allow.everyone.if.no.acl.found=true 将对未显式设 ACL 的 Topic 全员放行。"})

    # KFK-004: ssl.client.auth not required when SSL is used
    has_ssl = ("SSL" in listeners.upper()) or any("SSL" in v for v in pmap.values())
    if has_ssl and p.get("ssl.client.auth", "none").lower() != "required":
        findings.append({"rule": "KFK-004", "severity": "MEDIUM", "msg": "已启用 SSL 但 ssl.client.auth 未设为 required，缺少双向 mTLS 校验。"})

    # KFK-005: auto.create.topics.enable = true
    if p.get("auto.create.topics.enable", "true").lower() == "true":
        findings.append({"rule": "KFK-005", "severity": "MEDIUM", "msg": "auto.create.topics.enable=true 允许任意客户端自动创建 Topic。"})

    # KFK-006: Plaintext SSL or sasl.jaas.config passwords hardcoded
    for k in ("ssl.keystore.password", "ssl.key.password", "ssl.truststore.password"):
        if k in p and p[k] and not p[k].startswith("${"):
            findings.append({"rule": "KFK-006", "severity": "HIGH", "msg": f"{k} 以明文硬编码在 server.properties 中，应使用 ConfigProvider 外部注入。"})
    for k, v in p.items():
        if k.endswith("sasl.jaas.config") and re.search(r'password\s*=\s*"(?!\$\{)[^"]+"', v, re.I):
            findings.append({"rule": "KFK-006B", "severity": "HIGH", "msg": f"{k} 包含硬编码明文 JAAS password。"})

    return findings

BAD_SAMPLE = """
listeners=SASL_PLAINTEXT://0.0.0.0:9092,\
  SSL://0.0.0.0:9093
inter.broker.listener.name=SASL_PLAINTEXT
authorizer.class.name=
allow.everyone.if.no.acl.found=true
ssl.client.auth=none
auto.create.topics.enable=true
ssl.keystore.password=changeit123
listener.name.sasl_plaintext.plain.sasl.jaas.config=org.apache.kafka.common.security.plain.PlainLoginModule required username="admin" password="secret";
"""

GOOD_SAMPLE = """
listeners=SASL_SSL://10.0.1.5:9093
listener.security.protocol.map=SASL_SSL:SASL_SSL
security.inter.broker.protocol=SASL_SSL
authorizer.class.name=org.apache.kafka.metadata.authorizer.StandardAuthorizer
allow.everyone.if.no.acl.found=false
ssl.client.auth=required
auto.create.topics.enable=false
ssl.keystore.password=${file:/etc/kafka/secrets.properties:keystore_pass}
"""

def main():
    ap = argparse.ArgumentParser(description="Offline Apache Kafka server.properties Security Auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        b = audit_kafka(BAD_SAMPLE)
        g = audit_kafka(GOOD_SAMPLE)
        assert len(b) == 8, f"Expected 8 bad findings, got {len(b)}: {b}"
        assert len(g) == 0, f"Expected 0 good findings, got {g}"
        print(json.dumps({"self_test": "PASS", "bad": len(b), "good": len(g)}))
        return
    if not args.file:
        ap.error("Provide server.properties path or --self-test")
    with open(args.file, "r", encoding="utf-8") as f:
        res = audit_kafka(f.read())
    print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else "\n".join(f"[{r['severity']}] {r['rule']}: {r['msg']}" for r in res) or "PASS: 0 issues found.")

if __name__ == "__main__":
    main()
