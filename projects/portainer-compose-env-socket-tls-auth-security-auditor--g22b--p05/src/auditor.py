#!/usr/bin/env python3
"""Offline defensive Portainer docker-compose / env security auditor."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
import yaml

RANK = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}


def audit_portainer_compose(text: str) -> list[dict]:
    data = yaml.safe_load(text) or {}
    findings: list[dict] = []
    services = data.get("services") if isinstance(data, dict) else {}
    if not isinstance(services, dict):
        return findings
    for svc_name, svc in services.items():
        if not isinstance(svc, dict):
            continue
        img = str(svc.get("image", "")).lower()
        if "portainer" not in img and "portainer" not in str(svc_name).lower():
            continue
        for vol in svc.get("volumes") or []:
            if "/var/run/docker.sock" in str(vol) and ":ro" not in str(vol):
                findings.append({"id": "PORT-SOCK-001", "severity": "CRITICAL", "line": 1, "message": f"Service '{svc_name}' mounts /var/run/docker.sock read-write without socket proxy."})
        for port in svc.get("ports") or []:
            p = str(port).strip()
            if re.search(r"(^|0\.0\.0\.0:)9000:9000", p):
                findings.append({"id": "PORT-TLS-001", "severity": "HIGH", "line": 1, "message": f"Service '{svc_name}' exposes plaintext HTTP port 9000 ({p})."})
        cmd = " ".join(svc.get("command") or []) if isinstance(svc.get("command"), list) else str(svc.get("command") or "")
        if "--no-auth" in cmd:
            findings.append({"id": "PORT-AUTH-001", "severity": "CRITICAL", "line": 1, "message": f"Service '{svc_name}' runs with --no-auth."})
        if "--ssl" not in cmd and any("9443" not in str(p) for p in (svc.get("ports") or [])):
            findings.append({"id": "PORT-TLS-002", "severity": "MEDIUM", "line": 1, "message": f"Service '{svc_name}' does not expose HTTPS port 9443 or --ssl."})
        env = svc.get("environment") or {}
        env_str = json.dumps(env)
        if "EDGE_INSECURE_POLL" in env_str and ("1" in env_str or "true" in env_str.lower()):
            findings.append({"id": "PORT-EDGE-001", "severity": "HIGH", "line": 1, "message": f"Service '{svc_name}' enables EDGE_INSECURE_POLL."})
    return findings


def main() -> None:
    ap = argparse.ArgumentParser(description="Offline Portainer compose security auditor")
    ap.add_argument("config")
    ap.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    ap.add_argument("--fail-on", choices=("LOW", "MEDIUM", "HIGH", "CRITICAL"), default=None)
    args = ap.parse_args()
    findings = audit_portainer_compose(Path(args.config).read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps({"findings": findings}, indent=2))
    elif args.format == "sarif":
        print(json.dumps({"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "portainer-auditor"}}, "results": [{"ruleId": f["id"], "message": {"text": f["message"]}} for f in findings]}]}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['id']}: {f['message']}")
    if args.fail_on and any(RANK[f["severity"]] >= RANK[args.fail_on] for f in findings):
        sys.exit(1)


if __name__ == "__main__":
    main()
