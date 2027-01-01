#!/usr/bin/env python3
"""ESPHome IoT Firmware device.yaml Security Auditor (Batch 99 P06)."""
import argparse
import base64
import json
import re
import sys
from pathlib import Path

WEAK_PW = {"admin", "password", "1234", "12345678", "esphome", "changeme", "default", "secret", "ota"}

def strip_comment(line: str) -> str:
    in_sq = in_dq = False
    escaped = False
    for i, ch in enumerate(line):
        if escaped:
            escaped = False
            continue
        if ch == "\\" and (in_sq or in_dq):
            escaped = True
            continue
        if ch == "'" and not in_dq:
            in_sq = not in_sq
        elif ch == '"' and not in_sq:
            in_dq = not in_dq
        elif ch == "#" and not in_sq and not in_dq:
            return line[:i]
    return line

def unquote(val: str) -> str:
    v = val.strip()
    if len(v) >= 2 and ((v[0] == '"' and v[-1] == '"') or (v[0] == "'" and v[-1] == "'")):
        return v[1:-1]
    return v

def is_secret_ref(val: str) -> bool:
    return val.strip().startswith("!secret ")

def parse_sections(text: str):
    """Parse top-level YAML sections and their nested key-value entries with line numbers."""
    sections = {}
    cur_sec = None
    sub_stack = []
    for lineno, raw in enumerate(text.splitlines(), 1):
        cleaned = strip_comment(raw.expandtabs(2)).rstrip()
        if not cleaned.strip():
            continue
        indent = len(cleaned) - len(cleaned.lstrip(" "))
        s = cleaned.strip()
        if indent == 0 and ":" in s and not s.startswith("-"):
            k, v = s.split(":", 1)
            cur_sec = k.strip().lower()
            sections.setdefault(cur_sec, {"_line": lineno, "_val": v.strip(), "_items": []})
            sub_stack = []
            continue
        if cur_sec is not None:
            while sub_stack and sub_stack[-1][0] >= indent:
                sub_stack.pop()
            if ":" in s:
                k_raw, v_raw = s.split(":", 1)
                k = k_raw.lstrip("- ").strip().lower()
                v = v_raw.strip()
                prefix = ".".join([x[1] for x in sub_stack] + [k])
                sections[cur_sec]["_items"].append((lineno, prefix, v))
                if not v:
                    sub_stack.append((indent, k))
    return sections

def audit_text(text: str):
    findings = []
    secs = parse_sections(text)

    def add(rule_id, severity, line, message, remediation):
        findings.append({
            "rule_id": rule_id, "severity": severity, "line": line,
            "message": message, "remediation": remediation,
        })

    # ESP-001: Native API without Noise encryption
    if "api" in secs:
        items = {k: (ln, v) for ln, k, v in secs["api"]["_items"]}
        if "encryption.key" not in items:
            add("ESP-001", "CRITICAL", secs["api"]["_line"],
                "`api:` enabled without `encryption.key` (cleartext Home Assistant native API).",
                "Configure `api: encryption: key: !secret api_encryption_key` with a 32-byte Base64 key.")
        else:
            ln, kval = items["encryption.key"]
            if not is_secret_ref(kval):
                raw_v = unquote(kval)
                try:
                    decoded = base64.b64decode(raw_v, validate=True)
                    bad_len = len(decoded) != 32
                except Exception:
                    bad_len = True
                if bad_len:
                    add("ESP-001", "CRITICAL", ln,
                        "`api.encryption.key` is not a valid 32-byte Base64 Noise key.",
                        "Generate a 32-byte Base64 key and store it in `secrets.yaml`.")

    # ESP-002: OTA without password or weak/hardcoded password
    if "ota" in secs:
        items = {k: (ln, v) for ln, k, v in secs["ota"]["_items"]}
        if "password" not in items:
            add("ESP-002", "CRITICAL", secs["ota"]["_line"],
                "`ota:` enabled without `password:` — any LAN host can flash arbitrary firmware.",
                "Set `ota: password: !secret ota_password` with a strong random secret.")
        else:
            ln, pval = items["password"]
            if not is_secret_ref(pval):
                u = unquote(pval)
                if len(u) < 12 or u.lower() in WEAK_PW:
                    add("ESP-002", "CRITICAL", ln,
                        "`ota.password` is hardcoded and weak (< 12 chars or common dictionary word).",
                        "Move a strong random OTA password to `secrets.yaml` and reference `!secret ota_password`.")
                else:
                    add("ESP-004", "HIGH", ln,
                        "`ota.password` is hardcoded in plaintext instead of `!secret`.",
                        "Reference `!secret ota_password` so credentials are never committed to Git.")

    # ESP-003: web_server enabled without HTTP auth
    if "web_server" in secs:
        items = {k: (ln, v) for ln, k, v in secs["web_server"]["_items"]}
        if not unquote(items.get("auth.username", (0, ""))[1]).strip() or not unquote(items.get("auth.password", (0, ""))[1]).strip():
            add("ESP-003", "HIGH", secs["web_server"]["_line"],
                "`web_server:` enabled without `auth:` credentials, exposing device controls to the LAN.",
                "Disable `web_server` or configure `auth: username` and `password: !secret web_password`.")

    # ESP-004: Hardcoded Wi-Fi / AP / MQTT passwords instead of !secret
    for sec_name, key_paths in [("wifi", ("password", "ap.password")), ("mqtt", ("password",))]:
        if sec_name in secs:
            for ln, k, v in secs[sec_name]["_items"]:
                is_pw_key = (k in key_paths) or (sec_name == "wifi" and (k == "password" or k.endswith(".password")))
                if is_pw_key and v and not is_secret_ref(v):
                    add("ESP-004", "HIGH", ln,
                        f"`{sec_name}.{k}` is hardcoded in plaintext YAML instead of `!secret`.",
                        f"Move `{sec_name}.{k}` into `secrets.yaml` and reference via `!secret`.")

    # ESP-005: MQTT without TLS or skip_cert_cn_check
    if "mqtt" in secs:
        items = {k: (ln, v) for ln, k, v in secs["mqtt"]["_items"]}
        if not unquote(items.get("certificate_authority", (0, ""))[1]).strip():
            add("ESP-005", "HIGH", secs["mqtt"]["_line"],
                "`mqtt:` broker configured without `certificate_authority` (unencrypted MQTT transport).",
                "Configure TLS on the MQTT broker and specify `certificate_authority` in ESPHome.")
        if "skip_cert_cn_check" in items and unquote(items["skip_cert_cn_check"][1]).lower() == "true":
            add("ESP-005", "HIGH", items["skip_cert_cn_check"][0],
                "`mqtt.skip_cert_cn_check: true` weakens TLS hostname verification.",
                "Set `skip_cert_cn_check: false` and issue a certificate matching the broker hostname.")

    # ESP-006: Captive portal without AP password or VERY_VERBOSE logger
    if "captive_portal" in secs:
        wifi_items = {k: (ln, v) for ln, k, v in secs.get("wifi", {}).get("_items", [])}
        if "ap.password" not in wifi_items:
            add("ESP-006", "MEDIUM", secs["captive_portal"]["_line"],
                "`captive_portal:` enabled without a protected `wifi.ap.password` fallback AP.",
                "Configure `wifi: ap: password: !secret fallback_ap_password`.")
    if "logger" in secs:
        for ln, k, v in secs["logger"]["_items"]:
            if k == "level" and unquote(v).upper() == "VERY_VERBOSE":
                add("ESP-006", "MEDIUM", ln,
                    "`logger.level: VERY_VERBOSE` can leak sensitive payloads and tokens in logs.",
                    "Use `INFO` or `WARN` in production firmware.")

    return findings

def run_self_test():
    insecure = """
esphome:
  name: garage-sensor
wifi:
  ssid: "CorpIoT"
  password: "PlaintextWifiPassword"
captive_portal:
api:
ota:
  password: "admin"
web_server:
  port: 80
mqtt:
  broker: 10.0.0.10
  password: "mqtt_plain_password"
  skip_cert_cn_check: true
logger:
  level: VERY_VERBOSE
"""
    f_bad = audit_text(insecure)
    ids = {f["rule_id"] for f in f_bad}
    assert {"ESP-001", "ESP-002", "ESP-003", "ESP-004", "ESP-005", "ESP-006"}.issubset(ids), f"Missing rules: {ids}"

    secure = """
esphome:
  name: garage-sensor
wifi:
  ssid: !secret wifi_ssid
  password: !secret wifi_password
  ap:
    ssid: "Garage-Fallback"
    password: !secret fallback_ap_password
captive_portal:
api:
  encryption:
    key: !secret api_encryption_key
ota:
  - platform: esphome
    password: !secret ota_password
web_server:
  port: 80
  auth:
    username: !secret web_user
    password: !secret web_pass
mqtt:
  broker: mqtt.internal.local
  password: !secret mqtt_pass
  certificate_authority: !secret mqtt_ca
  skip_cert_cn_check: false
logger:
  level: INFO # comment mentioning VERY_VERBOSE
"""
    f_good = audit_text(secure)
    assert len(f_good) == 0, f"Expected 0 findings on hardened config, got: {f_good}"
    print(f"ESPHOME_SELF_TEST_PASS: insecure_findings={len(f_bad)}, secure_findings={len(f_good)}")

def main():
    ap = argparse.ArgumentParser(description="ESPHome IoT Firmware YAML Security Auditor")
    ap.add_argument("path", nargs="?", help="Path to ESPHome device.yaml")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fail-on", choices=["CRITICAL", "HIGH", "MEDIUM"], default="HIGH")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return 0
    if not args.path:
        ap.error("Provide a YAML path or --self-test")
    findings = audit_text(Path(args.path).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps({"file": args.path, "findings": findings}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}): {f['message']}")
        if not findings:
            print("PASS: 0 security findings.")
    order = {"MEDIUM": 1, "HIGH": 2, "CRITICAL": 3}
    return 1 if any(order[f["severity"]] >= order[args.fail_on] for f in findings) else 0

if __name__ == "__main__":
    sys.exit(main())
