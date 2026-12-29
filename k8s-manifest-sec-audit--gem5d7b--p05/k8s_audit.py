#!/usr/bin/env python3
"""Kubernetes YAML Deployment Security & Resource Hygiene Auditor CLI (zero third-party deps, V3 hardened)."""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List


def _strip_comment(line: str) -> str:
    in_s, in_d = False, False
    for i, ch in enumerate(line):
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif ch == "#" and not in_s and not in_d and (i == 0 or line[i - 1].isspace()):
            return line[:i]
    return line


def _split_flow(inner: str) -> List[str]:
    parts, buf = [], []
    depth, in_s, in_d = 0, False, False
    for ch in inner:
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif not in_s and not in_d:
            if ch in "{[":
                depth += 1
            elif ch in "}]":
                depth -= 1
            elif ch == "," and depth == 0:
                parts.append("".join(buf).strip())
                buf = []
                continue
        buf.append(ch)
    if buf:
        parts.append("".join(buf).strip())
    return [p for p in parts if p]


def _parse_scalar(val: str) -> Any:
    v = val.strip()
    if v.startswith("{") and v.endswith("}"):
        obj: Dict[str, Any] = {}
        for item in _split_flow(v[1:-1]):
            if ":" in item:
                k, _, sv = item.partition(":")
                obj[k.strip().strip('"').strip("'")] = _parse_scalar(sv)
        return obj
    if v.startswith("[") and v.endswith("]"):
        return [_parse_scalar(x) for x in _split_flow(v[1:-1])]
    if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
        return v[1:-1]
    low = v.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if low in ("null", "~", ""):
        return None
    if re.fullmatch(r"-?\d+", v):
        return int(v)
    return v


def _as_dict(val: Any) -> Dict[str, Any]:
    return val if isinstance(val, dict) else {}


def parse_k8s_yaml_docs(text: str) -> List[Dict[str, Any]]:
    """Minimal indentation-aware YAML subset parser supporting multi-doc K8s manifests & flow syntax."""
    docs = []
    for raw_doc in re.split(r"^---\s*$", text, flags=re.MULTILINE):
        lines = []
        for raw in raw_doc.splitlines():
            cleaned = _strip_comment(raw).rstrip()
            if cleaned.strip():
                indent = len(cleaned) - len(cleaned.lstrip(" "))
                lines.append((indent, cleaned.strip()))
        if not lines:
            continue
        parsed, _ = _parse_block(lines, 0, lines[0][0])
        if isinstance(parsed, dict):
            docs.append(parsed)
    return docs


def _parse_block(lines, idx: int, base_indent: int):
    if idx >= len(lines):
        return {}, idx
    if lines[idx][1].startswith("- "):
        arr = []
        while idx < len(lines) and lines[idx][0] == base_indent and lines[idx][1].startswith("- "):
            rest = lines[idx][1][2:].strip()
            idx += 1
            # Only treat as dict item when unquoted key followed by ':'
            is_mapping = (
                not rest.startswith(('"', "'", "{", "[", "http://", "https://"))
                and re.match(r"^[A-Za-z0-9_.-]+\s*:", rest) is not None
            )
            if is_mapping:
                k, _, v = rest.partition(":")
                item: Dict[str, Any] = {}
                if v.strip():
                    item[k.strip()] = _parse_scalar(v)
                elif idx < len(lines) and lines[idx][0] > base_indent:
                    sub, idx = _parse_block(lines, idx, lines[idx][0])
                    item[k.strip()] = sub
                else:
                    item[k.strip()] = None
                if idx < len(lines) and lines[idx][0] > base_indent:
                    extra, idx = _parse_block(lines, idx, lines[idx][0])
                    if isinstance(extra, dict):
                        item.update(extra)
                arr.append(item)
            else:
                arr.append(_parse_scalar(rest))
        return arr, idx

    obj: Dict[str, Any] = {}
    while idx < len(lines) and lines[idx][0] == base_indent:
        content = lines[idx][1]
        if content.startswith("- "):
            break
        k, sep, v = content.partition(":")
        idx += 1
        if not sep:
            continue
        key = k.strip()
        val_s = v.strip()
        if val_s:
            obj[key] = _parse_scalar(val_s)
        elif idx < len(lines) and lines[idx][0] > base_indent:
            sub, idx = _parse_block(lines, idx, lines[idx][0])
            obj[key] = sub
        else:
            obj[key] = {}
    return obj, idx


WORKLOAD_KINDS = {"Deployment", "StatefulSet", "DaemonSet", "ReplicaSet", "Pod", "Job", "CronJob"}


def audit_manifest(text: str, filename: str = "<stdin>") -> List[Dict[str, str]]:
    findings: List[Dict[str, str]] = []
    docs = parse_k8s_yaml_docs(text)
    for doc_i, doc in enumerate(docs):
        kind = str(doc.get("kind", ""))
        if kind not in WORKLOAD_KINDS:
            continue
        meta = _as_dict(doc.get("metadata"))
        name = meta.get("name", f"doc-{doc_i}")
        spec = _as_dict(doc.get("spec"))
        if kind == "Pod":
            pod_spec = spec
        elif kind == "CronJob":
            pod_spec = _as_dict(_as_dict(_as_dict(_as_dict(spec.get("jobTemplate")).get("spec")).get("template")).get("spec"))
        else:
            pod_spec = _as_dict(_as_dict(spec.get("template")).get("spec"))

        if pod_spec.get("hostNetwork") is True:
            findings.append({"rule": "K8S001", "severity": "HIGH", "resource": f"{kind}/{name}", "message": "hostNetwork: true exposes host network namespace."})
        if pod_spec.get("hostPID") is True:
            findings.append({"rule": "K8S002", "severity": "HIGH", "resource": f"{kind}/{name}", "message": "hostPID: true shares host process namespace."})

        pod_sc = _as_dict(pod_spec.get("securityContext"))
        pod_non_root = pod_sc.get("runAsNonRoot") is True
        pod_uid = pod_sc.get("runAsUser")

        groups = [
            ("containers", pod_spec.get("containers") or []),
            ("initContainers", pod_spec.get("initContainers") or []),
            ("ephemeralContainers", pod_spec.get("ephemeralContainers") or []),
        ]
        for grp_name, containers in groups:
            if not isinstance(containers, list):
                continue
            for c in containers:
                if not isinstance(c, dict):
                    continue
                cname = c.get("name", "unnamed")
                res_id = f"{kind}/{name}:{cname}"
                image = str(c.get("image", ""))
                is_pinned_digest = "@sha256:" in image
                if image and not is_pinned_digest and (":" not in image.split("/")[-1] or image.endswith(":latest")):
                    findings.append({"rule": "K8S003", "severity": "MEDIUM", "resource": res_id, "message": f"Unpinned container image tag '{image}' (avoid :latest or omitted tag)."})

                sc = _as_dict(c.get("securityContext"))
                if sc.get("privileged") is True:
                    findings.append({"rule": "K8S004", "severity": "CRITICAL", "resource": res_id, "message": "privileged: true grants full host root capabilities."})
                if sc.get("allowPrivilegeEscalation") is not False:
                    findings.append({"rule": "K8S005", "severity": "MEDIUM", "resource": res_id, "message": "allowPrivilegeEscalation should be explicitly set to false."})

                c_uid = sc.get("runAsUser", pod_uid)
                c_non_root = sc.get("runAsNonRoot")
                effective_non_root = (c_non_root is True) or (c_non_root is None and pod_non_root)
                if not effective_non_root or c_uid == 0:
                    findings.append({"rule": "K8S006", "severity": "HIGH", "resource": res_id, "message": "Container may run as root (set runAsNonRoot: true and non-zero runAsUser)."})
                if sc.get("readOnlyRootFilesystem") is not True:
                    findings.append({"rule": "K8S007", "severity": "LOW", "resource": res_id, "message": "readOnlyRootFilesystem: true is recommended."})

                resources = _as_dict(c.get("resources"))
                if not resources.get("limits") or not resources.get("requests"):
                    findings.append({"rule": "K8S008", "severity": "MEDIUM", "resource": res_id, "message": "Missing resources.requests or resources.limits (risk of OOM/noisy-neighbor)."})
                if grp_name == "containers" and kind in {"Deployment", "StatefulSet", "DaemonSet"} and not c.get("livenessProbe"):
                    findings.append({"rule": "K8S009", "severity": "LOW", "resource": res_id, "message": "Missing livenessProbe on long-running workload container."})
    return findings


def run_self_tests() -> int:
    insecure_yaml = """
apiVersion: apps/v1
kind: Deployment
metadata:
  name: insecure-api
spec:
  template:
    spec:
      hostNetwork: true
      containers:
        - name: app
          image: nginx:latest
          args:
            - "--flag=foo:bar"
          securityContext: { privileged: true }
      initContainers:
        - name: init-db
          image: busybox:latest
          securityContext: { privileged: true }
"""
    f1 = audit_manifest(insecure_yaml, "insecure.yaml")
    rules1 = {f["rule"] for f in f1}
    assert {"K8S001", "K8S003", "K8S004", "K8S005", "K8S006", "K8S008", "K8S009"}.issubset(rules1), f"Missing rules: {rules1}"
    init_rules = {f["rule"] for f in f1 if ":init-db" in f["resource"]}
    assert "K8S004" in init_rules and "K8S003" in init_rules and "K8S009" not in init_rules, f"initContainers check failed: {init_rules}"

    # V3 regression: runAsUser: 0 overrides pod runAsNonRoot: true
    uid0_yaml = """
apiVersion: v1
kind: Pod
metadata:
  name: uid0-pod
spec:
  securityContext:
    runAsNonRoot: true
  containers:
    - name: c1
      image: ghcr.io/acme/app@sha256:abcdef0123456789
      securityContext:
        runAsUser: 0
        allowPrivilegeEscalation: false
        readOnlyRootFilesystem: true
      resources:
        requests: { cpu: 50m }
        limits: { cpu: 100m }
"""
    f_uid0 = audit_manifest(uid0_yaml)
    assert [f["rule"] for f in f_uid0] == ["K8S006"], f"Expected only K8S006 for runAsUser: 0, got {f_uid0}"

    hardened_yaml = """
apiVersion: apps/v1
kind: Deployment
metadata:
  name: hardened-api
spec:
  template:
    spec:
      securityContext:
        runAsNonRoot: true
      containers:
        - name: app
          image: ghcr.io/acme/api:1.4.2
          securityContext:
            privileged: false
            allowPrivilegeEscalation: false
            readOnlyRootFilesystem: true
          resources:
            requests:
              cpu: 100m
              memory: 128Mi
            limits:
              cpu: 500m
              memory: 512Mi
          livenessProbe:
            httpGet:
              path: /healthz
              port: 8080
"""
    assert audit_manifest(hardened_yaml, "hardened.yaml") == []
    assert audit_manifest("apiVersion: v1\nkind: Service\nmetadata:\n  name: web\n") == []
    print("k8s_audit self-test: 4/4 PASS")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit Kubernetes YAML manifests for security & resource hygiene.")
    ap.add_argument("files", nargs="*", help="YAML manifest files to audit")
    ap.add_argument("--json", action="store_true", help="Output findings as JSON")
    ap.add_argument("--self-test", action="store_true", help="Run built-in unit tests")
    args = ap.parse_args()
    if args.self_test:
        return run_self_tests()
    all_findings = []
    for f in args.files:
        text = Path(f).read_text(encoding="utf-8")
        for item in audit_manifest(text, f):
            item["file"] = f
            all_findings.append(item)
    if args.json:
        print(json.dumps(all_findings, indent=2))
    else:
        for item in all_findings:
            print(f"[{item['severity']}] {item['rule']} {item['resource']}: {item['message']}")
    return 1 if any(f["severity"] in {"CRITICAL", "HIGH"} for f in all_findings) else 0


if __name__ == "__main__":
    sys.exit(main())
