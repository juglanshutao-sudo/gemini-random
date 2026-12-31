#!/usr/bin/env python3
"""Offline security auditor for Home Assistant configuration.yaml (PyYAML + !secret tag aware)."""
import argparse, ipaddress, json, re, sys
from pathlib import Path
import yaml

class HALoader(yaml.SafeLoader):
    pass

class SecretRef:
    def __init__(self, key):
        self.key = key

def _construct_any(loader, node):
    if isinstance(node, yaml.ScalarNode):
        return loader.construct_scalar(node)
    if isinstance(node, yaml.SequenceNode):
        return loader.construct_sequence(node, deep=True)
    if isinstance(node, yaml.MappingNode):
        return loader.construct_mapping(node, deep=True)
    return str(node.value)

def _secret_ctor(loader, node):
    return SecretRef(_construct_any(loader, node))

def _include_ctor(loader, node):
    return f"<!include {_construct_any(loader, node)}>"

HALoader.add_constructor("!secret", _secret_ctor)
HALoader.add_constructor("!include", _include_ctor)
HALoader.add_constructor("!include_dir_named", _include_ctor)
HALoader.add_constructor("!include_dir_merge_named", _include_ctor)
HALoader.add_constructor("!include_dir_list", _include_ctor)
HALoader.add_constructor("!include_dir_merge_list", _include_ctor)
HALoader.add_constructor("!env_var", _secret_ctor)

SENSITIVE_KEYS = {"password", "api_key", "access_token", "client_secret", "token", "secret"}

def _is_broad_or_wildcard_net(entry) -> bool:
    s = str(entry).strip()
    if s in {"*", "0.0.0.0/0", "::/0"}:
        return True
    try:
        net = ipaddress.ip_network(s, strict=False)
        return net.prefixlen <= 1
    except ValueError:
        return False

def _walk_secrets(obj, path, findings):
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{path}.{k}" if path else str(k)
            if str(k).lower() in SENSITIVE_KEYS:
                if isinstance(v, str) and v.strip() and not v.startswith("<!include"):
                    findings.append({
                        "rule": "HA-005",
                        "severity": "HIGH",
                        "path": p,
                        "message": f"Hardcoded credential in `{p}`; replace with `!secret <key>`."
                    })
                    continue
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    findings.append({
                        "rule": "HA-005",
                        "severity": "HIGH",
                        "path": p,
                        "message": f"Hardcoded numeric credential in `{p}`; replace with `!secret <key>`."
                    })
                    continue
            _walk_secrets(v, p, findings)
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            _walk_secrets(item, f"{path}[{idx}]", findings)

def audit_yaml_text(text: str):
    data = yaml.load(text, Loader=HALoader)
    if data is None:
        data = {}
    if not isinstance(data, dict):
        raise ValueError("Top-level configuration.yaml must be a YAML mapping.")
    findings = []

    http = data.get("http") or {}
    if isinstance(http, dict):
        if http.get("use_x_forwarded_for") is True:
            proxies = http.get("trusted_proxies")
            if not proxies:
                findings.append({"rule": "HA-001", "severity": "HIGH", "path": "http.trusted_proxies",
                                 "message": "use_x_forwarded_for is enabled without trusted_proxies."})
            else:
                plist = proxies if isinstance(proxies, list) else [proxies]
                if any(_is_broad_or_wildcard_net(p) for p in plist):
                    findings.append({"rule": "HA-002", "severity": "CRITICAL", "path": "http.trusted_proxies",
                                     "message": "Wildcard or overly broad proxy range (prefixlen <= 1) allows X-Forwarded-For spoofing."})
        if http.get("ip_ban_enabled") is False:
            findings.append({"rule": "HA-003", "severity": "MEDIUM", "path": "http.ip_ban_enabled",
                             "message": "IP banning is explicitly disabled; brute-force logins will not be throttled."})
        cors = http.get("cors_allowed_origins")
        if cors:
            clist = cors if isinstance(cors, list) else [cors]
            if any(str(c).strip() == "*" for c in clist):
                findings.append({"rule": "HA-004", "severity": "HIGH", "path": "http.cors_allowed_origins",
                                 "message": "Wildcard CORS origin '*' exposes Home Assistant API to cross-origin scripts."})

    ha = data.get("homeassistant") or {}
    if isinstance(ha, dict):
        ext_url = str(ha.get("external_url") or "")
        if ext_url.lower().startswith("http://"):
            findings.append({"rule": "HA-006", "severity": "HIGH", "path": "homeassistant.external_url",
                             "message": "external_url uses plaintext http://; use https:// with TLS."})
        auth_providers = ha.get("auth_providers") or []
        if isinstance(auth_providers, list):
            for idx, prov in enumerate(auth_providers):
                if isinstance(prov, dict) and prov.get("type") == "trusted_networks":
                    nets = prov.get("trusted_networks") or []
                    nlist = nets if isinstance(nets, list) else [nets]
                    if any(_is_broad_or_wildcard_net(n) for n in nlist):
                        findings.append({"rule": "HA-007", "severity": "CRITICAL",
                                         "path": f"homeassistant.auth_providers[{idx}].trusted_networks",
                                         "message": "trusted_networks contains wildcard or overly broad CIDR (prefixlen <= 1)."})
                    if prov.get("allow_bypass_login") is True:
                        findings.append({"rule": "HA-008", "severity": "HIGH",
                                         "path": f"homeassistant.auth_providers[{idx}].allow_bypass_login",
                                         "message": "allow_bypass_login is enabled; any device on trusted_networks skips login."})

    rec = data.get("recorder") or {}
    if isinstance(rec, dict):
        db_url = rec.get("db_url")
        if isinstance(db_url, str) and re.search(r"://[^/\s:@]+:[^/\s@]+@", db_url):
            findings.append({"rule": "HA-009", "severity": "HIGH", "path": "recorder.db_url",
                             "message": "recorder.db_url embeds plaintext database credentials; move to !secret."})

    _walk_secrets(data, "", findings)
    return findings

def self_test():
    insecure = """
homeassistant:
  external_url: http://ha.example.com:8123
  auth_providers:
    - type: trusted_networks
      trusted_networks:
        - 0.0.0.0/0
      allow_bypass_login: true
http:
  use_x_forwarded_for: true
  trusted_proxies:
    - 0.0.0.0/0
  ip_ban_enabled: false
  cors_allowed_origins:
    - "*"
recorder:
  db_url: mysql://ha_user:SuperSecret123@127.0.0.1/ha
mqtt:
  password: plaintext_mqtt_pass
"""
    secure = """
homeassistant:
  external_url: https://ha.example.com
  auth_providers:
    - type: homeassistant
http:
  use_x_forwarded_for: true
  trusted_proxies:
    - 172.30.33.0/24
  ip_ban_enabled: true
  login_attempts_threshold: 5
recorder:
  db_url: !secret recorder_db_url
mqtt:
  # password: commented_out_should_not_trigger
  password: !env_var [MQTT_PASS, fallback_unused]
"""
    f_bad = audit_yaml_text(insecure)
    rules_bad = {f["rule"] for f in f_bad}
    for r in ("HA-002", "HA-003", "HA-004", "HA-005", "HA-006", "HA-007", "HA-008", "HA-009"):
        assert r in rules_bad, f"Missing expected rule {r} in {rules_bad}"
    f_good = audit_yaml_text(secure)
    assert len(f_good) == 0, f"Expected 0 findings on secure config, got {f_good}"
    # Missing trusted_proxies case
    f_miss = audit_yaml_text("http:\n  use_x_forwarded_for: true\n")
    assert any(f["rule"] == "HA-001" for f in f_miss)
    # V3 regression checks: numeric password + overly broad /1 CIDR + sequence !env_var
    f_v3 = audit_yaml_text("http:\n  use_x_forwarded_for: true\n  trusted_proxies: ['0.0.0.0/1']\nmqtt:\n  password: 123456\n")
    r_v3 = {f["rule"] for f in f_v3}
    assert "HA-002" in r_v3 and "HA-005" in r_v3, f"V3 regression failed: {f_v3}"
    print(f"HOMEASSISTANT AUDITOR SELF-TEST PASS: insecure={len(f_bad)} findings, secure=0 findings, v3_edge=PASS")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Audit Home Assistant configuration.yaml")
    ap.add_argument("file", nargs="?", help="Path to configuration.yaml")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if args.self_test or not args.file:
        self_test()
    else:
        res = audit_yaml_text(Path(args.file).read_text(encoding="utf-8"))
        if args.json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            for f in res:
                print(f"[{f['severity']}] {f['rule']} ({f['path']}): {f['message']}")
        sys.exit(1 if res else 0)
