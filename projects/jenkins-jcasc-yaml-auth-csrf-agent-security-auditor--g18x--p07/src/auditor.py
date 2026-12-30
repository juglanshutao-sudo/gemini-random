"""Offline Jenkins Configuration as Code (JCasC jenkins.yaml) Security Auditor (V1)."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

import yaml

RULE_CATALOG = {
    "JCASC-AUTH-001": "Unrestricted authorizationStrategy (unsecured or loggedInUsersCanDoAnything with anonymous read).",
    "JCASC-CSRF-001": "CSRF protection (crumbIssuer) disabled or excludeClientIPFromCrumb=true.",
    "JCASC-AGENT-001": "Legacy insecure JNLP1/JNLP2/JNLP3 agent protocol enabled.",
    "JCASC-AGENT-002": "Agent-to-controller security subsystem (s2m) disabled.",
    "JCASC-CRED-001": "Plaintext password/secret hardcoded without ${...} JCasC secret interpolation.",
}


def audit_jcasc_yaml(text: str) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    data = yaml.safe_load(text) or {}
    if not isinstance(data, dict):
        return findings

    jk = data.get("jenkins") or {}
    if isinstance(jk, dict):
        authz = jk.get("authorizationStrategy") or {}
        if isinstance(authz, dict):
            if "unsecured" in authz:
                findings.append({"rule_id": "JCASC-AUTH-001", "severity": "CRITICAL", "line": 1,
                                 "message": "authorizationStrategy is 'unsecured' (anonymous full admin)."})
            elif "loggedInUsersCanDoAnything" in authz:
                sub = authz["loggedInUsersCanDoAnything"] or {}
                if isinstance(sub, dict) and sub.get("allowAnonymousRead") is True:
                    findings.append({"rule_id": "JCASC-AUTH-001", "severity": "HIGH", "line": 1,
                                     "message": "loggedInUsersCanDoAnything allows anonymous read."})

        if "crumbIssuer" in jk and jk["crumbIssuer"] is None:
            findings.append({"rule_id": "JCASC-CSRF-001", "severity": "CRITICAL", "line": 1,
                             "message": "CSRF crumbIssuer explicitly disabled."})
        elif isinstance(jk.get("crumbIssuer"), dict):
            std = jk["crumbIssuer"].get("standard") or {}
            if isinstance(std, dict) and std.get("excludeClientIPFromCrumb") is True:
                findings.append({"rule_id": "JCASC-CSRF-001", "severity": "MEDIUM", "line": 1,
                                 "message": "crumbIssuer.standard.excludeClientIPFromCrumb is true."})

        protos = jk.get("agentProtocols") or []
        if isinstance(protos, list):
            for p in protos:
                if isinstance(p, str) and re.search(r"JNLP[1-3]-connect", p, re.IGNORECASE):
                    findings.append({"rule_id": "JCASC-AGENT-001", "severity": "HIGH", "line": 1,
                                     "message": f"Legacy insecure agent protocol '{p}' enabled; use JNLP4-connect."})

    sec = data.get("security") or {}
    if isinstance(sec, dict):
        s2m = sec.get("s2m") or {}
        if isinstance(s2m, dict) and s2m.get("masterKillSwitchDisabled") is False:
            findings.append({"rule_id": "JCASC-AGENT-002", "severity": "CRITICAL", "line": 1,
                             "message": "Agent-to-controller security disabled (masterKillSwitchDisabled: false)."})

    for idx, raw in enumerate(text.splitlines(), 1):
        m = re.match(r"^\s*(password|secret|apiToken|privateKey)\s*:\s*[\"']?([^\"'#\s]+)[\"']?", raw, re.IGNORECASE)
        if m and not m.group(2).startswith("${") and not m.group(2).startswith("{AQAA"):
            findings.append({"rule_id": "JCASC-CRED-001", "severity": "CRITICAL", "line": idx,
                             "message": f"Plaintext '{m.group(1)}' in JCasC YAML; use ${{SECRET}} interpolation."})

    return findings


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Audit Jenkins JCasC YAML security.")
    ap.add_argument("config", type=Path)
    ap.add_argument("--format", choices=["text", "json"], default="text")
    args = ap.parse_args(argv)
    findings = audit_jcasc_yaml(args.config.read_text(encoding="utf-8"))
    print(json.dumps(findings, indent=2) if args.format == "json" else "\n".join(f"[{f['severity']}] {f['rule_id']}: {f['message']}" for f in findings))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
