#!/usr/bin/env python3
"""Argo CD (argocd-cm / argocd-rbac-cm YAML) Security & RBAC Configuration Auditor."""
import argparse, json, re, sys
from dataclasses import asdict, dataclass
from typing import List
import yaml

ARGO_SECRET_REF_RE = re.compile(r"^\$[a-z0-9_-]+\.[a-zA-Z0-9_.-]+$|^\$\{[A-Z0-9_]+\}$")

@dataclass
class Finding:
    rule_id: str
    severity: str
    path: str
    message: str
    remediation: str

def _strip_yaml_comments(block: str) -> str:
    return "\n".join(line for line in block.splitlines() if not line.lstrip().startswith("#"))

def _audit_doc(doc: dict, idx: int, findings: List[Finding]) -> None:
    if not isinstance(doc, dict):
        return
    meta = doc.get("metadata") or {}
    cname = str(meta.get("name") or f"doc[{idx}]")
    data = doc.get("data") if isinstance(doc.get("data"), dict) else doc

    # ARGO-001: policy.default grants role:admin
    pdef = str(data.get("policy.default") or "").strip().lower()
    if pdef in ("role:admin", "admin"):
        findings.append(Finding("ARGO-001", "CRITICAL", f"{cname}.data.policy.default", "policy.default grants cluster-wide 'role:admin' to all authenticated users.", "Set policy.default: 'role:readonly' or empty string ''."))

    # ARGO-002: policy.csv overly permissive wildcard rules or group admin bindings
    pcsv = str(data.get("policy.csv") or "")
    for ln, raw in enumerate(pcsv.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        cols = [c.strip().lower() for c in line.split(",")]
        if len(cols) >= 6 and cols[0] == "p" and cols[5] == "allow":
            res, act, obj = cols[2], cols[3], cols[4]
            if (res == "*" and act == "*") or (res in ("applications", "clusters", "projects", "*") and act == "*" and obj in ("*", "*/*")) or (res == "exec" and act in ("create", "*") and obj in ("*", "*/*")):
                findings.append(Finding("ARGO-002", "CRITICAL", f"{cname}.policy.csv:L{ln}", f"Overly permissive RBAC rule: '{line}'.", "Scope resource, action, and project/app object explicitly."))
        elif len(cols) >= 3 and cols[0] == "g" and cols[2] in ("role:admin", "admin"):
            if cols[1] in ("*", "everyone", "all", "authenticated"):
                findings.append(Finding("ARGO-002", "CRITICAL", f"{cname}.policy.csv:L{ln}", f"Broad group '{cols[1]}' bound to 'role:admin'.", "Restrict role:admin bindings to dedicated break-glass security groups."))

    # ARGO-003: users.anonymous.enabled: true
    if str(data.get("users.anonymous.enabled") or "").strip().lower() == "true":
        findings.append(Finding("ARGO-003", "HIGH", f"{cname}.data.users.anonymous.enabled", "Anonymous unauthenticated access is enabled in argocd-cm.", "Set users.anonymous.enabled: 'false'."))

    # ARGO-004: admin.enabled: true
    if str(data.get("admin.enabled") or "").strip().lower() == "true":
        findings.append(Finding("ARGO-004", "MEDIUM", f"{cname}.data.admin.enabled", "Built-in superuser 'admin' account is enabled.", "Disable built-in admin ('admin.enabled: \"false\"') after SSO/OIDC onboarding."))

    # ARGO-005: exec.enabled: true
    if str(data.get("exec.enabled") or "").strip().lower() == "true":
        findings.append(Finding("ARGO-005", "HIGH", f"{cname}.data.exec.enabled", "Web terminal pod exec ('exec.enabled: true') expands lateral-movement blast radius.", "Set exec.enabled: 'false' unless strictly required and RBAC-gated."))

    # ARGO-006: Hardcoded dex.config clientSecret (must be $secret.key or ${ENV})
    dex_cfg = _strip_yaml_comments(str(data.get("dex.config") or ""))
    for m in re.finditer(r"clientSecret\s*:\s*[\"']?([^\s\"'#]+)[\"']?", dex_cfg):
        val = m.group(1)
        if not ARGO_SECRET_REF_RE.match(val):
            findings.append(Finding("ARGO-006", "CRITICAL", f"{cname}.data.dex.config", "Hardcoded plaintext OIDC/Dex clientSecret in argocd-cm.", "Reference secret via '$dex.oidc.clientSecret' stored in argocd-secret."))

    # ARGO-007: Insecure TLS in repositories / cluster config (handles quoted 'true'/"true", ignores comments)
    for k, v in data.items():
        if isinstance(v, str):
            cleaned = _strip_yaml_comments(v)
            if re.search(r"\binsecure\s*:\s*[\"']?true[\"']?\b", cleaned, re.I):
                findings.append(Finding("ARGO-007", "HIGH", f"{cname}.data.{k}", f"TLS verification disabled (insecure: true) inside '{k}'.", "Remove insecure: true and configure trusted CA bundle in argocd-tls-certs-cm."))

def audit_argocd(yaml_text: str) -> List[Finding]:
    findings: List[Finding] = []
    for idx, doc in enumerate(yaml.safe_load_all(yaml_text)):
        if isinstance(doc, dict):
            _audit_doc(doc, idx, findings)
    return findings

def run_self_test() -> int:
    hardened = """
apiVersion: v1
kind: ConfigMap
metadata:
  name: argocd-cm
data:
  admin.enabled: "false"
  users.anonymous.enabled: "false"
  exec.enabled: "false"
  repositories: |
    # insecure: true (commented out)
    - url: https://git.internal/repo.git
  dex.config: |
    connectors:
      - type: oidc
        config:
          clientSecret: $dex.oidc.clientSecret
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: argocd-rbac-cm
data:
  policy.default: ""
  policy.csv: |
    p, role:dev, applications, get, dev/*, allow
"""
    vuln = """
apiVersion: v1
kind: ConfigMap
metadata:
  name: argocd-cm
data:
  admin.enabled: "true"
  users.anonymous.enabled: "true"
  exec.enabled: "true"
  repositories: |
    - url: https://git.internal/repo.git
      insecure: "true"
  dex.config: |
    connectors:
      - type: oidc
        config:
          clientSecret: "$uperSecretPassword123"
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: argocd-rbac-cm
data:
  policy.default: role:admin
  policy.csv: |
    p, role:dev, applications, *, */*, allow
"""
    f1 = audit_argocd(hardened)
    assert len(f1) == 0, f"Hardened failed: {f1}"
    f2 = audit_argocd(vuln)
    ids = {f.rule_id for f in f2}
    assert {"ARGO-001", "ARGO-002", "ARGO-003", "ARGO-004", "ARGO-005", "ARGO-006", "ARGO-007"}.issubset(ids), f"Missing: {ids}"
    print("SELF-TEST PASSED: 2/2 Argo CD RBAC/ConfigMap security audit suites verified (incl. partial wildcards, $password, quoted insecure).")
    return 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(run_self_test())
    if args.file:
        with open(args.file, encoding="utf-8") as fh:
            text = fh.read()
    else:
        text = sys.stdin.read()
    res = audit_argocd(text)
    if args.json:
        print(json.dumps([asdict(x) for x in res], indent=2, ensure_ascii=False))
    else:
        for f in res:
            print(f"[{f.severity}] {f.rule_id} ({f.path}): {f.message}")
    sys.exit(1 if any(f.severity in ("CRITICAL", "HIGH") for f in res) else 0)

if __name__ == "__main__":
    main()
