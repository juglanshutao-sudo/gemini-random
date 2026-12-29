#!/usr/bin/env python3
"""Offline Helm values.yaml & Chart.yaml Production Readiness & Security Linter CLI (V3)."""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List

SECRET_KEY_RE = re.compile(
    r"^\s*([A-Za-z0-9_-]*(?:password|passwd|secret|api[_-]?key|access[_-]?key|token|private[_-]?key))\s*:\s*['\"]?([^'\"\n]{3,})['\"]?\s*$",
    re.I,
)
TEMPLATE_REF_RE = re.compile(r"(\{\{|\$\{|vault:|arn:aws:secretsmanager|existingSecret|secretKeyRef|^\s*null\s*$)", re.I)


def _strip_yaml_comment(line: str) -> str:
    in_s = False
    in_d = False
    out = []
    for i, ch in enumerate(line):
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s and (i == 0 or line[i - 1] != '\\'):
            in_d = not in_d
        elif ch == '#' and not in_s and not in_d:
            break
        out.append(ch)
    return "".join(out).rstrip()


def audit_helm_values(text: str, filename: str = "values.yaml") -> List[Dict]:
    findings: List[Dict] = []
    raw_lines = text.splitlines()
    is_chart = Path(filename).name.lower() == "chart.yaml" or (
        any(re.match(r"^\s*apiVersion\s*:", l) for l in raw_lines[:15])
        and any(re.match(r"^\s*appVersion\s*:", l) for l in raw_lines[:25])
    )

    if is_chart:
        for lno, raw in enumerate(raw_lines, 1):
            s = _strip_yaml_comment(raw).strip()
            if re.match(r"^apiVersion\s*:\s*['\"]?v1['\"]?$", s):
                findings.append({"rule": "HLM001", "severity": "MEDIUM", "line": lno, "message": "Chart.yaml uses legacy apiVersion: v1 (upgrade to v2 for Helm 3)."})
            if re.match(r"^appVersion\s*:\s*['\"]?(latest|main|dev|edge)['\"]?$", s, re.I):
                findings.append({"rule": "HLM002", "severity": "HIGH", "line": lno, "message": f"Chart.yaml sets mutable appVersion ({s})."})
        return findings

    has_resources_limits = False
    has_security_ctx = False
    resources_indent = None

    for lno, raw in enumerate(raw_lines, 1):
        code = _strip_yaml_comment(raw)
        s = code.strip()
        if not s:
            continue
        indent = len(code) - len(code.lstrip(" "))

        if resources_indent is not None and indent <= resources_indent:
            resources_indent = None
        if re.match(r"^resources\s*:", s):
            resources_indent = indent
        if resources_indent is not None and indent > resources_indent and re.match(r"^limits\s*:", s):
            has_resources_limits = True
        if re.match(r"^(?:pod)?securityContext\s*:", s, re.I):
            has_security_ctx = True

        if re.search(r"^\s*tag\s*:\s*['\"]?(latest|edge|nightly|canary)['\"]?$", code, re.I) or re.search(r"^\s*image\s*:\s*['\"]?[^:\s]+:latest['\"]?$", code, re.I):
            findings.append({"rule": "HLM003", "severity": "HIGH", "line": lno, "message": "Mutable container image tag detected (pin immutable semver or @sha256 digest)."})
        if re.match(r"^\s*privileged\s*:\s*true$", code, re.I):
            findings.append({"rule": "HLM004", "severity": "CRITICAL", "line": lno, "message": "Container runs with privileged: true."})
        if re.match(r"^\s*runAsUser\s*:\s*0$", code):
            findings.append({"rule": "HLM005", "severity": "HIGH", "line": lno, "message": "Container explicitly runs as UID 0 (root)."})
        if re.match(r"^\s*allowPrivilegeEscalation\s*:\s*true$", code, re.I):
            findings.append({"rule": "HLM006", "severity": "HIGH", "line": lno, "message": "allowPrivilegeEscalation: true enables setuid/capability elevation."})
        if re.match(r"^\s*hostNetwork\s*:\s*true$", code, re.I) or re.match(r"^\s*hostPID\s*:\s*true$", code, re.I):
            findings.append({"rule": "HLM010", "severity": "CRITICAL", "line": lno, "message": f"Host namespace sharing enabled ({s})."})

        sm = SECRET_KEY_RE.match(code)
        if sm:
            key, val = sm.group(1), sm.group(2).strip()
            if not TEMPLATE_REF_RE.search(val) and not re.search(r"secretName$", key, re.I):
                findings.append({"rule": "HLM008", "severity": "CRITICAL", "line": lno, "message": f"Possible hardcoded secret in '{key}' (use existingSecret or external secret manager)."})

    if not has_resources_limits:
        findings.append({"rule": "HLM007", "severity": "MEDIUM", "line": 1, "message": "No resources.limits block found (risk of OOM/CPU starvation)."})
    if not has_security_ctx:
        findings.append({"rule": "HLM009", "severity": "MEDIUM", "line": 1, "message": "No securityContext/podSecurityContext configured."})
    return findings


def run_self_tests() -> int:
    bad_vals = (
        "image:\n  repository: myapp\n  tag: latest\n"
        "rateLimit:\n  limits:\n    rps: 100\n"
        "securityContext:\n  privileged: true\n  runAsUser: 0\n  allowPrivilegeEscalation: true\n"
        "hostNetwork: true\n"
        "dbPassword: \"changeme\"\n"
    )
    r1 = {f["rule"] for f in audit_helm_values(bad_vals)}
    assert {"HLM003", "HLM004", "HLM005", "HLM006", "HLM007", "HLM008", "HLM010"}.issubset(r1), f"Missing: {r1}"

    good_vals = (
        "image:\n  repository: myapp\n  tag: \"1.4.2\"\n"
        "resources:\n  limits:\n    cpu: 500m\n    memory: 512Mi\n"
        "securityContext:\n  privileged: false # avoid privileged: true\n  runAsNonRoot: true\n  allowPrivilegeEscalation: false\n"
        "auth:\n  existingSecretName: vault-db-creds\n  password: \"{{ .Values.secretRef }}\"\n"
    )
    assert audit_helm_values(good_vals) == [], f"Unexpected: {audit_helm_values(good_vals)}"

    bad_chart = 'apiVersion: "v1"\nname: demo\nappVersion: latest\n'
    r3 = {f["rule"] for f in audit_helm_values(bad_chart, "my_chart_fixture.yaml")}
    assert r3 == {"HLM001", "HLM002"}, f"Chart rules mismatch: {r3}"
    print("helm_lint self-test: 3/3 PASS")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline Helm values.yaml & Chart.yaml security linter.")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_tests()
    if not args.file:
        ap.error("Provide a YAML file path or --self-test")
    try:
        txt = Path(args.file).read_text(encoding="utf-8")
    except OSError as e:
        print(f"Error reading {args.file}: {e}", file=sys.stderr)
        return 2
    findings = audit_helm_values(txt, args.file)
    if args.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']} L{f['line']}: {f['message']}")
        if not findings:
            print("OK: No Helm security/readiness findings.")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
