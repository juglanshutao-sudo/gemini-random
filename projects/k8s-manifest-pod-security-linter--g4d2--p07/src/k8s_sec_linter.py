#!/usr/bin/env python3
"""Kubernetes Pod Security Standards (Restricted) & RBAC Wildcard Linter CLI."""
from __future__ import annotations
import argparse
import json
import pathlib
from typing import Any
import yaml


def _extract_pod_spec(doc: dict[str, Any]) -> dict[str, Any] | None:
    kind = doc.get("kind", "")
    spec = doc.get("spec") or {}
    if kind == "Pod":
        return spec
    if kind in {"Deployment", "StatefulSet", "DaemonSet", "ReplicaSet", "Job"}:
        return (spec.get("template") or {}).get("spec")
    if kind == "CronJob":
        return ((spec.get("jobTemplate") or {}).get("spec") or {}).get("template", {}).get("spec")
    return None


def _effective_sc(pod_sc: dict[str, Any], ctr_sc: dict[str, Any]) -> dict[str, Any]:
    """Merge pod-level and container-level securityContext (fixes trivy#8210 & trivy#9329)."""
    eff = dict(pod_sc or {})
    eff.update(ctr_sc or {})
    return eff


def lint_manifests(docs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for doc in docs:
        if not isinstance(doc, dict):
            continue
        kind = doc.get("kind", "Unknown")
        meta = doc.get("metadata") or {}
        ns = meta.get("namespace", "default")
        name = meta.get("name", "<unnamed>")
        res_id = f"{kind}/{name}" if kind.startswith("Cluster") else f"{kind}/{ns}/{name}"

        # RBAC wildcard checks
        if kind in {"Role", "ClusterRole"}:
            for idx, rule in enumerate(doc.get("rules") or []):
                verbs = rule.get("verbs") or []
                resources = rule.get("resources") or []
                if "*" in verbs or "*" in resources:
                    findings.append({
                        "rule": "K8S-RBAC-WILDCARD",
                        "severity": "high",
                        "resource": res_id,
                        "message": f"RBAC rule[{idx}] uses wildcard verbs={verbs} resources={resources}",
                    })

        pod_spec = _extract_pod_spec(doc)
        if not isinstance(pod_spec, dict):
            continue
        pod_sc = pod_spec.get("securityContext") or {}
        if pod_spec.get("hostNetwork") or pod_spec.get("hostPID"):
            findings.append({
                "rule": "K8S-HOST-NS",
                "severity": "high",
                "resource": res_id,
                "message": "Pod enables hostNetwork or hostPID",
            })
        for section in ("initContainers", "containers"):
            for ctr in pod_spec.get(section) or []:
                cname = ctr.get("name", "<unnamed>")
                eff = _effective_sc(pod_sc, ctr.get("securityContext") or {})
                if eff.get("privileged") is True:
                    findings.append({
                        "rule": "K8S-PRIVILEGED",
                        "severity": "high",
                        "resource": f"{res_id}:{section}/{cname}",
                        "message": "Container runs with privileged: true",
                    })
                if eff.get("allowPrivilegeEscalation") is not False:
                    findings.append({
                        "rule": "K8S-ALLOW-PRIV-ESC",
                        "severity": "medium",
                        "resource": f"{res_id}:{section}/{cname}",
                        "message": "allowPrivilegeEscalation is not explicitly set to false",
                    })
                if eff.get("runAsNonRoot") is not True:
                    findings.append({
                        "rule": "K8S-RUN-AS-ROOT",
                        "severity": "high",
                        "resource": f"{res_id}:{section}/{cname}",
                        "message": "Effective securityContext does not enforce runAsNonRoot: true",
                    })
                drop = ((eff.get("capabilities") or {}).get("drop")) or []
                if "ALL" not in [str(c).upper() for c in drop]:
                    findings.append({
                        "rule": "K8S-CAP-DROP-ALL",
                        "severity": "medium",
                        "resource": f"{res_id}:{section}/{cname}",
                        "message": "capabilities.drop does not include ALL",
                    })
                img = str(ctr.get("image", ""))
                if ":" not in img or img.endswith(":latest"):
                    findings.append({
                        "rule": "K8S-IMAGE-LATEST",
                        "severity": "medium",
                        "resource": f"{res_id}:{section}/{cname}",
                        "message": f"Container image '{img}' is unpinned or uses :latest",
                    })
                limits = (ctr.get("resources") or {}).get("limits") or {}
                if not limits.get("memory") or not limits.get("cpu"):
                    findings.append({
                        "rule": "K8S-NO-LIMITS",
                        "severity": "low",
                        "resource": f"{res_id}:{section}/{cname}",
                        "message": "Container missing cpu or memory resource limits",
                    })
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Kubernetes Pod Security & RBAC Linter")
    parser.add_argument("manifest", help="Path to YAML manifest file")
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)
    docs = list(yaml.safe_load_all(pathlib.Path(args.manifest).read_text(encoding="utf-8")))
    findings = lint_manifests(docs)
    if args.as_json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity'].upper()}] {f['rule']} ({f['resource']}): {f['message']}")
    return 1 if any(f["severity"] == "high" for f in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
