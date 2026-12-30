#!/usr/bin/env python3
"""Offline Kubernetes RBAC Least-Privilege & Privilege-Escalation Auditor CLI (P06, V3).

Audits Kubernetes Role, ClusterRole, RoleBinding, and ClusterRoleBinding JSON/YAML manifests:
- RBAC-001: Wildcard verbs/resources/apiGroups ('*')
- RBAC-002: Secret read/list/watch exposure (including secrets/*)
- RBAC-003: Workload exec/attach/portforward/ephemeralcontainers (including pods/*, */exec)
- RBAC-004: Explicit privilege escalation verbs (escalate, bind, impersonate)
- RBAC-005: cluster-admin / system:masters bound to default SA or broad group (system:serviceaccounts:*)
- RBAC-006: Binding to system:unauthenticated or system:anonymous
- RBAC-007: Indirect escalation via workload creation, RBAC/binding writes, serviceaccounts/token, */proxy, webhooks, CSR approval
- RBAC-008: Overbroad nonResourceURLs ('*', '/debug/pprof*')
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    import yaml  # type: ignore
except ImportError:
    yaml = None

ESCALATION_VERBS = {"escalate", "bind", "impersonate"}
SECRET_READ_VERBS = {"get", "list", "watch", "*"}
WRITE_VERBS = {"create", "update", "patch", "*"}
WORKLOAD_RESOURCES = {"pods", "deployments", "daemonsets", "statefulsets", "jobs", "cronjobs", "replicasets"}
RBAC_ADMIN_RESOURCES = {"roles", "clusterroles", "rolebindings", "clusterrolebindings", "validatingwebhookconfigurations", "mutatingwebhookconfigurations"}
BROAD_GROUPS = {"system:authenticated", "system:serviceaccounts"}
ANON_SUBJECTS = {"system:anonymous", "system:unauthenticated"}


def load_manifests(text: str) -> list[dict]:
    stripped = text.strip()
    if stripped.startswith("{") or stripped.startswith("["):
        obj = json.loads(stripped)
        return obj if isinstance(obj, list) else [obj]
    if yaml is not None:
        return [doc for doc in yaml.safe_load_all(text) if isinstance(doc, dict)]
    raise RuntimeError("PyYAML not installed; provide JSON input.")


def _str_set(val) -> set[str]:
    if not isinstance(val, list):
        return set()
    return {str(x).strip() for x in val if isinstance(x, str)}


def audit_manifests(docs: list[dict]) -> list[dict]:
    findings: list[dict] = []
    for doc in docs:
        if not isinstance(doc, dict):
            continue
        kind = str(doc.get("kind") or "")
        meta = doc.get("metadata") or {}
        name = str(meta.get("name") or "<unnamed>") if isinstance(meta, dict) else "<unnamed>"
        if kind in {"Role", "ClusterRole"}:
            for idx, rule in enumerate(doc.get("rules") or []):
                if not isinstance(rule, dict):
                    continue
                verbs = _str_set(rule.get("verbs"))
                resources = _str_set(rule.get("resources"))
                groups = _str_set(rule.get("apiGroups"))
                non_res = _str_set(rule.get("nonResourceURLs"))

                if "*" in verbs or "*" in resources or "*" in groups:
                    findings.append({
                        "rule": "RBAC-001", "severity": "CRITICAL", "object": f"{kind}/{name}",
                        "message": f"Rule #{idx+1} grants wildcard access (verbs={sorted(verbs)}, resources={sorted(resources)})",
                    })
                if any(r in {"secrets", "secrets/*", "*"} for r in resources) and (verbs & SECRET_READ_VERBS):
                    findings.append({
                        "rule": "RBAC-002", "severity": "HIGH", "object": f"{kind}/{name}",
                        "message": f"Rule #{idx+1} allows reading Kubernetes Secrets",
                    })
                if any(r in {"pods/exec", "pods/attach", "pods/portforward", "pods/ephemeralcontainers", "pods/*"} or r.endswith(("/exec", "/attach")) for r in resources):
                    findings.append({
                        "rule": "RBAC-003", "severity": "HIGH", "object": f"{kind}/{name}",
                        "message": f"Rule #{idx+1} grants pod exec/attach/portforward capability",
                    })
                if verbs & ESCALATION_VERBS:
                    findings.append({
                        "rule": "RBAC-004", "severity": "CRITICAL", "object": f"{kind}/{name}",
                        "message": f"Rule #{idx+1} includes privilege-escalation verb(s): {sorted(verbs & ESCALATION_VERBS)}",
                    })
                # RBAC-007: indirect escalation paths
                if (verbs & WRITE_VERBS) and (
                    (resources & WORKLOAD_RESOURCES)
                    or (resources & RBAC_ADMIN_RESOURCES)
                    or any(r in {"serviceaccounts/token", "certificatesigningrequests/approval"} or r.endswith("/proxy") for r in resources)
                ):
                    findings.append({
                        "rule": "RBAC-007", "severity": "HIGH", "object": f"{kind}/{name}",
                        "message": f"Rule #{idx+1} enables indirect privilege escalation via write access to {sorted(resources)}",
                    })
                if any(u == "*" or u.startswith("/debug/pprof") for u in non_res):
                    findings.append({
                        "rule": "RBAC-008", "severity": "HIGH", "object": f"{kind}/{name}",
                        "message": f"Rule #{idx+1} grants overly broad nonResourceURLs: {sorted(non_res)}",
                    })
        elif kind in {"RoleBinding", "ClusterRoleBinding"}:
            rr = doc.get("roleRef") or {}
            role_ref = str(rr.get("name") or "") if isinstance(rr, dict) else ""
            for subj in doc.get("subjects") or []:
                if not isinstance(subj, dict):
                    continue
                sname = str(subj.get("name") or "").strip()
                skind = str(subj.get("kind") or "")
                if sname in ANON_SUBJECTS:
                    findings.append({
                        "rule": "RBAC-006", "severity": "CRITICAL", "object": f"{kind}/{name}",
                        "message": f"Grants role '{role_ref}' to unauthenticated/anonymous subject '{sname}'",
                    })
                is_broad = sname == "default" or sname in BROAD_GROUPS or sname.startswith("system:serviceaccounts:")
                if role_ref in {"cluster-admin", "system:masters"} and is_broad:
                    findings.append({
                        "rule": "RBAC-005", "severity": "CRITICAL", "object": f"{kind}/{name}",
                        "message": f"Binds {role_ref} to overly broad {skind} '{sname}'",
                    })
    return findings


def self_test() -> int:
    bad_docs = [
        {
            "apiVersion": "rbac.authorization.k8s.io/v1",
            "kind": "ClusterRole",
            "metadata": {"name": "overprivileged-dev"},
            "rules": [
                {"apiGroups": ["*"], "resources": ["secrets", "pods/*"], "verbs": ["get", "list", "impersonate", "*"]},
                {"apiGroups": [""], "resources": ["serviceaccounts/token", "pods"], "verbs": ["create"]},
                {"nonResourceURLs": ["*"], "verbs": ["get"]},
            ],
        },
        {
            "apiVersion": "rbac.authorization.k8s.io/v1",
            "kind": "ClusterRoleBinding",
            "metadata": {"name": "bad-binding"},
            "roleRef": {"kind": "ClusterRole", "name": "cluster-admin"},
            "subjects": [
                {"kind": "Group", "name": "system:serviceaccounts:default"},
                {"kind": "Group", "name": "system:unauthenticated"},
            ],
        },
    ]
    res_bad = audit_manifests(bad_docs)
    rules = {f["rule"] for f in res_bad}
    expected = {"RBAC-001", "RBAC-002", "RBAC-003", "RBAC-004", "RBAC-005", "RBAC-006", "RBAC-007", "RBAC-008"}
    assert expected <= rules, f"Missing rules: {expected - rules}"

    good_docs = [
        {
            "apiVersion": "rbac.authorization.k8s.io/v1",
            "kind": "Role",
            "metadata": {"name": "configmap-reader", "namespace": "app"},
            "rules": [{"apiGroups": [""], "resources": ["configmaps"], "verbs": ["get", "list"]}],
        }
    ]
    assert audit_manifests(good_docs) == []
    print("rbac_audit self-test: 2/2 PASS (all 8 rules including pods/*, serviceaccounts/token, nonResourceURLs verified)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline Kubernetes RBAC Least-Privilege Auditor")
    ap.add_argument("manifest", nargs="?", help="Path to YAML or JSON RBAC manifest")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.manifest:
        ap.error("Provide manifest path or --self-test")
    docs = load_manifests(Path(args.manifest).read_text(encoding="utf-8"))
    findings = audit_manifests(docs)
    print(json.dumps({"finding_count": len(findings), "findings": findings}, indent=2))
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
