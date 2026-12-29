"""Docker Compose production-readiness and security auditor CLI."""
from __future__ import annotations
import argparse
import json
import re
import sys
from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Optional
import yaml


@dataclass
class Finding:
    rule_id: str
    severity: str  # HIGH | MEDIUM | LOW
    service: str
    message: str


SECRET_PAT = re.compile(r"(PASSWORD|SECRET|TOKEN|API_KEY|PRIVATE_KEY|ALLOW_EMPTY_PASSWORD)", re.I)


def audit_compose(yaml_text: str) -> List[Finding]:
    doc = yaml.safe_load(yaml_text) or {}
    findings: List[Finding] = []
    if "version" in doc:
        findings.append(Finding("CMP001", "LOW", "<root>", "Top-level 'version:' key is obsolete in Compose Spec."))

    services: Dict[str, Any] = doc.get("services") or {}
    for sname, svc in services.items():
        if not isinstance(svc, dict):
            continue
        if svc.get("privileged") is True:
            findings.append(Finding("CMP002", "HIGH", sname, "Container runs with 'privileged: true'."))
        if svc.get("network_mode") == "host":
            findings.append(Finding("CMP003", "HIGH", sname, "Container shares host network namespace ('network_mode: host')."))

        img = str(svc.get("image", ""))
        if img and (":" not in img or img.endswith(":latest")):
            findings.append(Finding("CMP004", "MEDIUM", sname, f"Image '{img}' is unpinned or uses ':latest'."))

        # Exposed 0.0.0.0 ports (addresses trivy#8729)
        for p in svc.get("ports") or []:
            if isinstance(p, str):
                parts = p.split(":")
                if len(parts) == 2 or (len(parts) == 3 and parts[0] in ("0.0.0.0", "")):
                    findings.append(Finding("CMP005", "MEDIUM", sname, f"Port mapping '{p}' binds to all host interfaces (0.0.0.0); bind 127.0.0.1 if internal."))

        # Risky host bind mounts (addresses docker/compose#13215)
        for v in svc.get("volumes") or []:
            if isinstance(v, str):
                src = v.split(":")[0]
                if src in (".", "./", "/", "/var/run/docker.sock"):
                    findings.append(Finding("CMP006", "HIGH", sname, f"Broad or sensitive host bind mount '{v}'."))

        # Plaintext secrets / empty-password env vars
        env = svc.get("environment") or {}
        env_items = []
        if isinstance(env, dict):
            env_items = [(str(k), str(v)) for k, v in env.items()]
        elif isinstance(env, list):
            for item in env:
                if "=" in str(item):
                    k, v = str(item).split("=", 1)
                    env_items.append((k, v))
        for k, v in env_items:
            if SECRET_PAT.search(k) and v and not v.startswith("${"):
                findings.append(Finding("CMP007", "HIGH", sname, f"Hardcoded secret or insecure password env var '{k}' in environment."))

        # Healthcheck validation (addresses docker/compose#10155)
        hc = svc.get("healthcheck")
        if not hc:
            findings.append(Finding("CMP008", "MEDIUM", sname, "Missing 'healthcheck' definition."))
        elif isinstance(hc, dict) and isinstance(hc.get("test"), list) and hc["test"]:
            first = str(hc["test"][0])
            if first not in ("CMD", "CMD-SHELL", "NONE"):
                findings.append(Finding("CMP009", "HIGH", sname, f"healthcheck.test list must start with 'CMD', 'CMD-SHELL', or 'NONE' (got '{first}')."))

        if not svc.get("restart") and not (isinstance(svc.get("deploy"), dict) and svc["deploy"].get("restart_policy")):
            findings.append(Finding("CMP010", "LOW", sname, "Missing 'restart' policy."))

    return findings


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Docker Compose production-readiness auditor")
    ap.add_argument("compose_file")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    with open(args.compose_file, encoding="utf-8") as f:
        findings = audit_compose(f.read())
    if args.json:
        print(json.dumps([asdict(x) for x in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} {f.service}: {f.message}")
    return 1 if any(f.severity == "HIGH" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
