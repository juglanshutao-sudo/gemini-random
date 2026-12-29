"""Docker Compose production-readiness and security auditor (V2)."""
from __future__ import annotations
import argparse
import json
import posixpath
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
SENSITIVE_PATHS = {".", "/", "/var/run/docker.sock", "/etc", "/proc", "/sys", "/root"}


def _is_pure_env_ref(val: str) -> bool:
    # Matches $VAR or ${VAR} without a hardcoded default like ${VAR:-secret}
    return bool(re.fullmatch(r"\$[A-Za-z_]\w*|\$\{[A-Za-z_]\w*\}", val.strip()))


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
        if svc.get("network_mode") == "host" or svc.get("pid") == "host" or svc.get("ipc") == "host":
            findings.append(Finding("CMP003", "HIGH", sname, "Container shares host namespace (network_mode/pid/ipc: host)."))
        if any(str(c).upper() in ("ALL", "SYS_ADMIN", "NET_ADMIN") for c in (svc.get("cap_add") or [])):
            findings.append(Finding("CMP011", "HIGH", sname, "Dangerous Linux capability added via 'cap_add'."))

        img = str(svc.get("image", ""))
        if img:
            last_seg = img.split("@")[0].rsplit("/", 1)[-1]
            if ":" not in last_seg or last_seg.endswith(":latest"):
                findings.append(Finding("CMP004", "MEDIUM", sname, f"Image '{img}' is unpinned or uses ':latest'."))

        # Short, int, IPv6, and long-syntax ports
        for p in svc.get("ports") or []:
            if isinstance(p, dict):
                hip = str(p.get("host_ip") or "")
                if hip in ("", "0.0.0.0", "::", "[::]"):
                    findings.append(Finding("CMP005", "MEDIUM", sname, f"Long-syntax port {p.get('published')} binds to all interfaces."))
            elif isinstance(p, int):
                findings.append(Finding("CMP005", "MEDIUM", sname, f"Port '{p}' binds to all host interfaces (0.0.0.0)."))
            elif isinstance(p, str):
                if p.startswith("[::]:") or p.startswith(":::") or len(p.split(":")) <= 2 or p.startswith("0.0.0.0:"):
                    findings.append(Finding("CMP005", "MEDIUM", sname, f"Port mapping '{p}' binds to all host interfaces."))

        # Short and long-syntax volumes
        for v in svc.get("volumes") or []:
            src = v.get("source", "") if isinstance(v, dict) else (v.split(":")[0] if isinstance(v, str) else "")
            if src:
                norm_src = posixpath.normpath(src)
                if norm_src in SENSITIVE_PATHS:
                    findings.append(Finding("CMP006", "HIGH", sname, f"Broad or sensitive host bind mount '{src}'."))

        # Plaintext secrets & ${VAR:-fallback}, ignoring null host pass-through
        env = svc.get("environment") or {}
        env_items: List[tuple[str, Optional[str]]] = []
        if isinstance(env, dict):
            env_items = [(str(k), None if v is None else str(v)) for k, v in env.items()]
        elif isinstance(env, list):
            for item in env:
                s = str(item)
                if "=" in s:
                    k, v = s.split("=", 1)
                    env_items.append((k, v))
        for k, v in env_items:
            if v is None:
                continue  # host pass-through
            if SECRET_PAT.search(k):
                if not _is_pure_env_ref(v):
                    findings.append(Finding("CMP007", "HIGH", sname, f"Hardcoded secret, fallback default, or empty password in env var '{k}'."))

        hc = svc.get("healthcheck")
        if not hc or (isinstance(hc, dict) and hc.get("disable") is True):
            findings.append(Finding("CMP008", "MEDIUM", sname, "Missing or disabled 'healthcheck' definition."))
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
