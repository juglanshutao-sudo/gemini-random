#!/usr/bin/env python3
"""Offline docker-compose.yml Security & Production Readiness Linter CLI."""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List

SECRET_ENV_RE = re.compile(
    r"(?:^|[\s-])([A-Z0-9_]*(?:PASSWORD|PASSWD|SECRET|API[_-]?KEY|TOKEN|PRIVATE[_-]?KEY))\s*[:=]\s*['\"]?([^'\"\n]{3,})['\"]?",
    re.I,
)
SAFE_KEY_SUFFIXES = ("_file", "_path", "_ttl", "_expiry", "_expires", "_timeout", "_header", "_name")
SOCKET_PATTERNS = ("/var/run/docker.sock", "/run/docker.sock", "podman.sock", "containerd.sock")


def _strip_yaml_comment(line: str) -> str:
    in_s = in_d = False
    out = []
    for i, ch in enumerate(line):
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s and (i == 0 or line[i - 1] != '\\'):
            in_d = not in_d
        elif ch == '#' and not in_s and not in_d and (i == 0 or line[i - 1].isspace()):
            break
        out.append(ch)
    return "".join(out).rstrip()


def _is_unpinned_image(img: str) -> bool:
    img = img.strip().strip("'\"")
    if "@sha256:" in img:
        return False
    # Strip registry host[:port]/ prefix before checking :tag
    last_seg = img.rsplit("/", 1)[-1]
    if ":" not in last_seg:
        return True
    tag = last_seg.rsplit(":", 1)[1].lower()
    return tag == "latest" or tag == ""


def audit_compose(text: str) -> List[Dict]:
    findings: List[Dict] = []
    has_healthcheck = False
    has_mem_limit = False

    for lno, raw in enumerate(text.splitlines(), 1):
        code = _strip_yaml_comment(raw)
        s = code.strip()
        if not s:
            continue
        low = s.lower()

        if re.match(r"^privileged\s*:\s*['\"]?true['\"]?$", low):
            findings.append({"rule": "CMP001", "severity": "CRITICAL", "line": lno, "message": "Service runs with privileged: true (full host root access)."})
        if re.match(r"^(?:network_mode|pid|ipc|uts|cgroup|userns_mode)\s*:\s*['\"]?host['\"]?$", low):
            findings.append({"rule": "CMP002", "severity": "CRITICAL", "line": lno, "message": f"Host namespace sharing enabled ({s})."})
        if any(sock in low for sock in SOCKET_PATTERNS):
            findings.append({"rule": "CMP003", "severity": "CRITICAL", "line": lno, "message": f"Container runtime socket mounted ({s})."})
        m_img = re.match(r"^image\s*:\s*(.+)$", s, re.I)
        if m_img and _is_unpinned_image(m_img.group(1)):
            findings.append({"rule": "CMP004", "severity": "HIGH", "line": lno, "message": f"Unpinned or :latest container image ({s})."})
        if re.match(r"^user\s*:\s*['\"]?(?:0|root)(?::[^'\"\s]+)?['\"]?$", low):
            findings.append({"rule": "CMP005", "severity": "HIGH", "line": lno, "message": "Container explicitly runs as root (UID 0)."})
        if re.match(r"^healthcheck\s*:", low):
            has_healthcheck = True
        if re.match(r"^(?:mem_limit|memory)\s*:", low):
            has_mem_limit = True

        sm = SECRET_ENV_RE.search(s)
        if sm:
            key_low = sm.group(1).lower()
            val = sm.group(2).strip()
            is_env_ref = bool(re.match(r"^\$\{?[A-Za-z_][A-Za-z0-9_]*\}?$", val)) or ("{{" in val) or ("/run/secrets/" in val)
            if not key_low.endswith(SAFE_KEY_SUFFIXES) and not is_env_ref:
                findings.append({"rule": "CMP006", "severity": "CRITICAL", "line": lno, "message": f"Hardcoded secret detected in environment/config ({sm.group(1)})."})

    if not has_healthcheck:
        findings.append({"rule": "CMP007", "severity": "MEDIUM", "line": 1, "message": "No healthcheck defined for services."})
    if not has_mem_limit:
        findings.append({"rule": "CMP008", "severity": "MEDIUM", "line": 1, "message": "No memory limit (deploy.resources.limits.memory / mem_limit) configured."})
    return findings


def run_self_tests() -> int:
    bad = """
services:
  web:
    image: registry.example.com:5000/app:latest
    privileged: "true"
    uts: host
    user: "0:1000"
    volumes:
      - /run/docker.sock:/run/docker.sock
    environment:
      - DB_PASSWORD=$upers3cret!
"""
    r1 = {f["rule"] for f in audit_compose(bad)}
    assert {"CMP001", "CMP002", "CMP003", "CMP004", "CMP005", "CMP006", "CMP007", "CMP008"}.issubset(r1), f"Missing: {r1}"

    good = """
services:
  web:
    image: registry.example.com:5000/app:1.27.2-alpine
    privileged: false # avoid privileged: true
    user: "1000:1000"
    environment:
      - DB_PASSWORD=${DB_PASSWORD}
      - DB_PASSWORD_FILE=/run/secrets/db_pass
      - TOKEN_TTL=3600
    deploy:
      resources:
        limits:
          memory: 256M
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8080/health"]
"""
    assert audit_compose(good) == [], f"Unexpected: {audit_compose(good)}"
    print("compose_lint self-test: 2/2 PASS")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline docker-compose.yml security linter.")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_tests()
    if not args.file:
        ap.error("Provide a docker-compose.yml path or --self-test")
    findings = audit_compose(Path(args.file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']} L{f['line']}: {f['message']}")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
