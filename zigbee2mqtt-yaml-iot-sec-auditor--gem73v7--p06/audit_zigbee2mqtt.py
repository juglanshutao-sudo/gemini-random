#!/usr/bin/env python3
"""Offline security auditor for Zigbee2MQTT configuration.yaml."""
import argparse, json, sys
from pathlib import Path
from urllib.parse import urlparse
import yaml

class Z2MLoader(yaml.SafeLoader):
    pass

class SecretRef:
    def __init__(self, key):
        self.key = key

Z2MLoader.add_constructor("!secret", lambda l, n: SecretRef(l.construct_scalar(n)))

DEFAULT_NETWORK_KEY = [1, 3, 5, 7, 9, 11, 13, 15, 0, 2, 4, 6, 8, 10, 12, 13]
DEFAULT_PAN_ID = 6754  # 0x1a62
LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}

def _is_truthy_bool(v) -> bool:
    return v is True or (isinstance(v, str) and v.strip().lower() == "true")

def _is_default_pan_id(v) -> bool:
    if isinstance(v, int) and not isinstance(v, bool):
        return v == DEFAULT_PAN_ID
    if isinstance(v, str):
        s = v.strip().lower()
        try:
            return int(s, 0) == DEFAULT_PAN_ID
        except ValueError:
            return False
    return False

def audit_yaml_text(text: str):
    data = yaml.load(text, Loader=Z2MLoader) or {}
    if not isinstance(data, dict):
        raise ValueError("Top-level Zigbee2MQTT configuration must be a mapping.")
    findings = []

    if _is_truthy_bool(data.get("permit_join")):
        findings.append({"rule": "Z2M-001", "severity": "CRITICAL", "path": "permit_join",
                         "message": "permit_join is true; any nearby Zigbee device can join the mesh indefinitely."})

    mqtt = data.get("mqtt") or {}
    if isinstance(mqtt, dict):
        srv = str(mqtt.get("server") or "").strip()
        parsed = urlparse(srv)
        scheme = (parsed.scheme or "").lower()
        host = (parsed.hostname or "").lower()
        if scheme in {"mqtt", "ws"} and host not in LOOPBACK_HOSTS:
            findings.append({"rule": "Z2M-002", "severity": "HIGH", "path": "mqtt.server",
                             "message": f"Remote MQTT broker `{srv}` uses unencrypted {scheme}://; use mqtts:// or wss://."})
        if mqtt.get("reject_unauthorized") is False:
            findings.append({"rule": "Z2M-003", "severity": "HIGH", "path": "mqtt.reject_unauthorized",
                             "message": "TLS certificate verification is disabled (reject_unauthorized: false)."})
        pw = mqtt.get("password")
        if (isinstance(pw, str) and pw.strip()) or (isinstance(pw, (int, float)) and not isinstance(pw, bool)):
            findings.append({"rule": "Z2M-004", "severity": "HIGH", "path": "mqtt.password",
                             "message": "Plaintext MQTT password in configuration.yaml; use `!secret` reference."})

    fe = data.get("frontend")
    if fe is True:
        findings.append({"rule": "Z2M-005", "severity": "HIGH", "path": "frontend",
                         "message": "Frontend is enabled without auth_token; anyone on the LAN can control devices."})
    elif isinstance(fe, dict) and fe.get("enabled", True) is not False:
        if not fe.get("auth_token"):
            findings.append({"rule": "Z2M-005", "severity": "HIGH", "path": "frontend.auth_token",
                             "message": "Frontend is enabled without auth_token."})
        elif isinstance(fe.get("auth_token"), str):
            findings.append({"rule": "Z2M-006", "severity": "MEDIUM", "path": "frontend.auth_token",
                             "message": "Frontend auth_token is hardcoded; store in secret.yaml via !secret."})
        if str(fe.get("host") or "").strip() in ("0.0.0.0", "::"):
            findings.append({"rule": "Z2M-007", "severity": "MEDIUM", "path": "frontend.host",
                             "message": "Frontend binds to all interfaces (0.0.0.0/::); bind to 127.0.0.1 behind a TLS proxy."})

    adv = data.get("advanced") or {}
    if isinstance(adv, dict):
        nk = adv.get("network_key")
        if isinstance(nk, list) and nk == DEFAULT_NETWORK_KEY:
            findings.append({"rule": "Z2M-008", "severity": "CRITICAL", "path": "advanced.network_key",
                             "message": "Default public Zigbee network_key is in use; traffic can be decrypted trivially."})
        if _is_default_pan_id(adv.get("pan_id")):
            findings.append({"rule": "Z2M-009", "severity": "LOW", "path": "advanced.pan_id",
                             "message": "Default pan_id (0x1a62 / 6754) is used; set GENERATE or a unique PAN ID."})
        if str(adv.get("log_level") or "").lower() == "debug":
            findings.append({"rule": "Z2M-010", "severity": "LOW", "path": "advanced.log_level",
                             "message": "Debug logging may record sensitive MQTT payloads and device metadata."})

    return findings

def self_test():
    bad = """
permit_join: true
mqtt:
  server: mqtt://192.168.1.50:1883
  user: z2m
  password: hard_coded_password
  reject_unauthorized: false
frontend:
  port: 8080
  host: 0.0.0.0
advanced:
  network_key: [1, 3, 5, 7, 9, 11, 13, 15, 0, 2, 4, 6, 8, 10, 12, 13]
  pan_id: 6754
  log_level: debug
"""
    good = """
permit_join: false
mqtt:
  server: mqtts://192.168.1.50:8883
  user: !secret mqtt_user
  password: !secret mqtt_pass
  reject_unauthorized: true
frontend:
  port: 8080
  host: 127.0.0.1
  auth_token: !secret fe_token
advanced:
  network_key: !secret zigbee_net_key
  pan_id: 24511
  log_level: info
"""
    fb = audit_yaml_text(bad)
    rb = {f["rule"] for f in fb}
    for r in ("Z2M-001", "Z2M-002", "Z2M-003", "Z2M-004", "Z2M-005", "Z2M-007", "Z2M-008", "Z2M-009", "Z2M-010"):
        assert r in rb, f"Missing {r} in {rb}"
    fg = audit_yaml_text(good)
    assert len(fg) == 0, f"Expected 0 findings on secure config, got {fg}"
    # V3 regression checks: localhost.evil.com, ws://, string permit_join, numeric password, string hex pan_id
    fv3 = audit_yaml_text("""
permit_join: "true"
mqtt:
  server: mqtt://localhost.evil.com:1883
  password: 98765
advanced:
  pan_id: "0x1a62"
""")
    rv3 = {f["rule"] for f in fv3}
    for r in ("Z2M-001", "Z2M-002", "Z2M-004", "Z2M-009"):
        assert r in rv3, f"V3 regression missing {r}: {fv3}"
    assert any(f["rule"] == "Z2M-002" for f in audit_yaml_text("mqtt:\n  server: ws://10.0.0.5:9001\n"))
    assert len(audit_yaml_text("mqtt:\n  server: mqtt://localhost:1883\n")) == 0
    print(f"ZIGBEE2MQTT AUDITOR SELF-TEST PASS: insecure={len(fb)} findings, secure=0 findings, v3_edge=PASS")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Audit Zigbee2MQTT configuration.yaml")
    ap.add_argument("file", nargs="?")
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
