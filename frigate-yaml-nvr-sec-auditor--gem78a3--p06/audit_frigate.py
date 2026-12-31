#!/usr/bin/env python3
"""
P06: Frigate Self-Hosted AI NVR config.yml Security Configuration Auditor
Checks Frigate NVR config.yml for real-world self-hosting vulnerabilities:
- FR-01 (CRITICAL): auth.enabled is not true (unauthenticated camera live view & recordings)
- FR-02 (CRITICAL): Plaintext camera credentials in cameras.*.ffmpeg.inputs[].path (rtsp/rtsps/http/https/onvif) instead of {FRIGATE_*} env vars
- FR-03 (HIGH): MQTT password hardcoded in plaintext instead of {FRIGATE_*} or missing auth on non-localhost broker
- FR-04 (HIGH): TLS disabled or tls_insecure: true on non-local MQTT broker
- FR-05 (HIGH): auth.cookie_secure is not true
- FR-06 (MEDIUM): go2rtc streams containing plaintext credentials across all configured streams
- FR-07 (MEDIUM): Excessive record.retain.days (> 90) risking unbounded storage exhaustion
"""
import argparse
import json
import re
import sys
from urllib.parse import urlparse

try:
    import yaml
except ImportError:
    yaml = None

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "mqtt", "mosquitto"}
SECRET_PLACEHOLDER_RE = re.compile(r"^\{FRIGATE_[A-Z0-9_]+\}$")
STREAM_SCHEMES = {"rtsp", "rtsps", "http", "https", "onvif"}


def _has_plaintext_url_creds(raw_url: str) -> bool:
    s = str(raw_url or "").strip()
    if not s or "://" not in s:
        return False
    # Handle go2rtc prefixes like "ffmpeg:rtsp://..."
    if not any(s.lower().startswith(sc + "://") for sc in STREAM_SCHEMES):
        for sc in STREAM_SCHEMES:
            idx = s.lower().find(sc + "://")
            if idx != -1:
                s = s[idx:]
                break
    parsed = urlparse(s)
    if parsed.scheme.lower() not in STREAM_SCHEMES:
        return False
    if parsed.password is None:
        return False
    return not bool(SECRET_PLACEHOLDER_RE.match(parsed.password))


def audit_frigate_config(text: str) -> dict:
    if yaml is not None:
        try:
            cfg = yaml.safe_load(text)
        except yaml.YAMLError as exc:
            return {
                "score": 0,
                "finding_count": 1,
                "findings": [{"id": "FR-PARSE", "severity": "CRITICAL", "key": "yaml", "message": f"YAML parse error: {exc}"}],
            }
    else:
        cfg = {}
    if not isinstance(cfg, dict):
        cfg = {}
    findings = []

    auth = cfg.get("auth") if isinstance(cfg.get("auth"), dict) else {}
    if auth.get("enabled") is not True:
        findings.append({
            "id": "FR-01", "severity": "CRITICAL", "key": "auth.enabled",
            "message": "Frigate built-in authentication (auth.enabled) is not explicitly enabled, risking unauthenticated CCTV stream access."
        })
    if auth.get("cookie_secure") is not True:
        findings.append({
            "id": "FR-05", "severity": "HIGH", "key": "auth.cookie_secure",
            "message": "auth.cookie_secure is not explicitly true; session JWT cookies may be transmitted over unencrypted HTTP."
        })

    # Collect all cameras with plaintext URL credentials (no premature break)
    cameras = cfg.get("cameras") if isinstance(cfg.get("cameras"), dict) else {}
    rtsp_plain_cams = []
    for cname, cdata in cameras.items():
        if not isinstance(cdata, dict):
            continue
        ffmpeg = cdata.get("ffmpeg") if isinstance(cdata.get("ffmpeg"), dict) else {}
        for inp in ffmpeg.get("inputs") or []:
            path = str(inp.get("path", "")) if isinstance(inp, dict) else ""
            if _has_plaintext_url_creds(path):
                if cname not in rtsp_plain_cams:
                    rtsp_plain_cams.append(cname)
    if rtsp_plain_cams:
        findings.append({
            "id": "FR-02", "severity": "CRITICAL", "key": "cameras.*.ffmpeg.inputs.path",
            "message": f"Hardcoded plaintext credentials found in camera stream URL(s) for {rtsp_plain_cams}; use {{FRIGATE_*}} secret substitution."
        })

    mqtt = cfg.get("mqtt") if isinstance(cfg.get("mqtt"), dict) else {}
    if mqtt.get("enabled", True):
        mhost = str(mqtt.get("host", "") or "").strip()
        mpass = str(mqtt.get("password", "") or "").strip()
        if mpass and not SECRET_PLACEHOLDER_RE.match(mpass):
            findings.append({
                "id": "FR-03", "severity": "HIGH", "key": "mqtt.password",
                "message": "MQTT password is hardcoded in plaintext instead of using a {FRIGATE_*} environment variable."
            })
        elif not mpass and mhost and mhost not in LOCAL_HOSTS:
            findings.append({
                "id": "FR-03", "severity": "HIGH", "key": "mqtt.password",
                "message": f"Remote MQTT broker '{mhost}' configured without authentication password."
            })
        if mqtt.get("tls_insecure") is True:
            findings.append({
                "id": "FR-04", "severity": "HIGH", "key": "mqtt.tls_insecure",
                "message": "mqtt.tls_insecure is true, disabling TLS certificate hostname/chain verification (MITM risk)."
            })
        elif mhost and mhost not in LOCAL_HOSTS and not mqtt.get("tls_ca_certs"):
            findings.append({
                "id": "FR-04", "severity": "HIGH", "key": "mqtt.tls_ca_certs",
                "message": f"Remote MQTT broker '{mhost}' lacks tls_ca_certs; camera events and credentials travel in cleartext."
            })

    go2rtc = cfg.get("go2rtc") if isinstance(cfg.get("go2rtc"), dict) else {}
    streams = go2rtc.get("streams") if isinstance(go2rtc.get("streams"), dict) else {}
    go2rtc_plain = []
    for sname, sval in streams.items():
        slist = sval if isinstance(sval, list) else [sval]
        if any(_has_plaintext_url_creds(str(x)) for x in slist):
            go2rtc_plain.append(sname)
    if go2rtc_plain:
        findings.append({
            "id": "FR-06", "severity": "MEDIUM", "key": "go2rtc.streams",
            "message": f"Plaintext camera credentials found in go2rtc.streams ({go2rtc_plain}); substitute via {{FRIGATE_*}} environment variables."
        })

    record = cfg.get("record") if isinstance(cfg.get("record"), dict) else {}
    retain = record.get("retain") if isinstance(record.get("retain"), dict) else {}
    days = retain.get("days")
    if isinstance(days, (int, float)) and days > 90:
        findings.append({
            "id": "FR-07", "severity": "MEDIUM", "key": "record.retain.days",
            "message": f"record.retain.days={days} exceeds 90 days, risking unbounded storage exhaustion and privacy compliance issues."
        })

    score = max(0, 100 - sum(30 if f["severity"] == "CRITICAL" else 18 if f["severity"] == "HIGH" else 10 for f in findings))
    return {"score": score, "finding_count": len(findings), "findings": findings}


INSECURE_SAMPLE = """
auth:
  enabled: false
  cookie_secure: false
mqtt:
  enabled: true
  host: mqtt.remote.example.com
  user: frigate
  password: superSecretMqttPassword
  tls_insecure: true
go2rtc:
  streams:
    front_door:
      - rtsp://admin:CamPass123@192.168.1.50:554/stream1
    backyard:
      - http://cam:Pass{123}@192.168.1.51/mjpeg
cameras:
  front_door:
    ffmpeg:
      inputs:
        - path: rtsp://admin:CamPass123@192.168.1.50:554/stream1
          roles: [detect, record]
  garage:
    ffmpeg:
      inputs:
        - path: onvif://admin:GaragePass@192.168.1.52:8000/stream
          roles: [detect]
record:
  enabled: true
  retain:
    days: 365
"""

HARDENED_SAMPLE = """
auth:
  enabled: true
  cookie_secure: true
mqtt:
  enabled: true
  host: mqtt.remote.example.com
  user: frigate
  password: "{FRIGATE_MQTT_PASSWORD}"
  tls_ca_certs: /etc/ssl/certs/ca-certificates.crt
  tls_insecure: false
go2rtc:
  streams:
    front_door:
      - rtsp://admin:{FRIGATE_RTSP_PASSWORD}@192.168.1.50:554/stream1
cameras:
  front_door:
    ffmpeg:
      inputs:
        - path: rtsp://admin:{FRIGATE_RTSP_PASSWORD}@192.168.1.50:554/stream1
          roles: [detect, record]
record:
  enabled: true
  retain:
    days: 14
"""


def run_self_test():
    bad = audit_frigate_config(INSECURE_SAMPLE)
    good = audit_frigate_config(HARDENED_SAMPLE)
    malformed = audit_frigate_config("cameras: [bad")
    bad_ids = {f["id"] for f in bad["findings"]}
    expected = {"FR-01", "FR-02", "FR-03", "FR-04", "FR-05", "FR-06", "FR-07"}
    assert bad_ids == expected, f"Expected {expected}, got {bad_ids}"
    assert "garage" in next(f["message"] for f in bad["findings"] if f["id"] == "FR-02")
    assert "backyard" in next(f["message"] for f in bad["findings"] if f["id"] == "FR-06")
    assert good["finding_count"] == 0 and good["score"] == 100, f"Hardened false positive: {good}"
    assert malformed["findings"][0]["id"] == "FR-PARSE"
    print(f"FRIGATE AUDITOR SELF-TEST PASS: insecure_findings={bad['finding_count']} (score={bad['score']}), hardened_findings={good['finding_count']} (score={good['score']})")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Frigate NVR config.yml Security Auditor")
    p.add_argument("file", nargs="?", help="Path to config.yml")
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args()
    if args.self_test:
        run_self_test()
    elif args.file:
        with open(args.file, "r", encoding="utf-8") as fh:
            print(json.dumps(audit_frigate_config(fh.read()), ensure_ascii=False, indent=2))
    else:
        p.print_help()
        sys.exit(1)
