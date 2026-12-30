"""Offline Jenkins Configuration as Code (JCasC jenkins.yaml) Security Auditor (V2 Red-Team Hardened)."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

import yaml

RULE_CATALOG = {
    "JCASC-AUTH-001": "Missing or unrestricted authorizationStrategy.",
    "JCASC-CSRF-001": "CSRF crumbIssuer disabled, dummy, or excludeClientIPFromCrumb=true.",
    "JCASC-AGENT-001": "Legacy insecure JNLP agent protocol enabled.",
    "JCASC-AGENT-002": "Agent-to-controller security subsystem (s2m) disabled.",
    "JCASC-CRED-001": "Plaintext or fallback-default secret hardcoded in JCasC YAML.",
}


def _as_bool(v: Any) -> bool | None:
    if isinstance(v, bool):
        return v
    if isinstance(v, str):
        s = v.strip().lower()
        if s in ("true", "yes", "on", "1"):
            return True
        if s in ("false", "no", "off", "0"):
            return False
    return None


def _is_env_ref_only(val: str) -> bool:
    return bool(re.fullmatch(r"\$\{[A-Za-z_][A-Za-z0-9_]*\}", val.strip()))


def audit_jcasc_yaml(text: str) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    data = yaml.safe_load(text) or {}
    if not isinstance(data, dict):
        return findings

    jk = data.get("jenkins") or {}
    if isinstance(jk, dict):
        authz = jk.get("authorizationStrategy")
        if not isinstance(authz, dict) or not authz:
            findings.append({"rule_id": "JCASC-AUTH-001", "severity": "HIGH", "line": 1,
                             "message": "authorizationStrategy is missing or empty."})
        elif "unsecured" in authz:
            findings.append({"rule_id": "JCASC-AUTH-001", "severity": "CRITICAL", "line": 1,
                             "message": "authorizationStrategy is 'unsecured'."})
        elif "loggedInUsersCanDoAnything" in authz:
            sub = authz["loggedInUsersCanDoAnything"]
            if not isinstance(sub, dict) or _as_bool(sub.get("allowAnonymousRead")) is not False:
                findings.append({"rule_id": "JCASC-AUTH-001", "severity": "HIGH", "line": 1,
                                 "message": "loggedInUsersCanDoAnything permits anonymous read by default or explicitly."})

        if "crumbIssuer" in jk:
            ci = jk["crumbIssuer"]
            if ci is None or (isinstance(ci, dict) and "none" in ci) or not isinstance(ci, dict) or not ci:
                findings.append({"rule_id": "JCASC-CSRF-001", "severity": "CRITICAL", "line": 1,
                                 "message": "CSRF crumbIssuer explicitly disabled or invalid."})
            elif isinstance(ci, dict):
                std = ci.get("standard") or {}
                if isinstance(std, dict) and _as_bool(std.get("excludeClientIPFromCrumb")) is True:
                    findings.append({"rule_id": "JCASC-CSRF-001", "severity": "MEDIUM", "line": 1,
                                     "message": "crumbIssuer.standard.excludeClientIPFromCrumb is true."})

        protos = jk.get("agentProtocols") or []
        if isinstance(protos, list):
            for p in protos:
                if isinstance(p, str) and re.search(r"JNLP[1-3]?-connect", p, re.IGNORECASE):
                    findings.append({"rule_id": "JCASC-AGENT-001", "severity": "HIGH", "line": 1,
                                     "message": f"Legacy insecure agent protocol '{p}' enabled; use JNLP4-connect."})

    sec = data.get("security") or {}
    if isinstance(sec, dict):
        s2m = sec.get("s2m") or {}
        if isinstance(s2m, dict) and _as_bool(s2m.get("masterKillSwitchDisabled")) is False:
            findings.append({"rule_id": "JCASC-AGENT-002", "severity": "CRITICAL", "line": 1,
                             "message": "Agent-to-controller security disabled."})

    for idx, raw in enumerate(text.splitlines(), 1):
        m = re.match(r"^\s*(password|secret|apiToken|privateKey)\s*:\s*(.+?)\s*$", raw, re.IGNORECASE)
        if m:
            val = m.group(2).strip().strip('"').strip("'")
            is_real_aqaa = bool(re.fullmatch(r"\{AQAA[A-Za-z0-9+/=]{16,}\}", val))
            if val and not _is_env_ref_only(val) and not is_real_aqaa:
                findings.append({"rule_id": "JCASC-CRED-001", "severity": "CRITICAL", "line": idx,
                                 "message": f"Plaintext or fallback-default '{m.group(1)}' in JCasC YAML."})

    return findings

def to_sarif(findings: List[Dict[str, Any]], target: str, tool_name: str = "security-auditor") -> Dict[str, Any]:
    return {
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "rules": [{"id": k, "shortDescription": {"text": v}} for k, v in RULE_CATALOG.items()]}},
            "results": [{"ruleId": f["rule_id"], "level": "error" if f["severity"] in ("CRITICAL", "HIGH") else "warning",
                         "message": {"text": f["message"]},
                         "locations": [{"physicalLocation": {"artifactLocation": {"uri": target}, "region": {"startLine": max(1, int(f.get("line", 1)))}}}]} for f in findings],
        }],
    }


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Audit Jenkins JCasC YAML security.")
    ap.add_argument("config", type=Path)
    ap.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    args = ap.parse_args(argv)
    findings = audit_jcasc_yaml(args.config.read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps(findings, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif(findings, str(args.config), "jenkins-jcasc-security-auditor"), indent=2))
    else:
        print("\n".join(f"[{f['severity']}] {f['rule_id']}: {f['message']}" for f in findings))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
