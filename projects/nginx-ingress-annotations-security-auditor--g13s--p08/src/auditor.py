#!/usr/bin/env python3
"""Kubernetes ingress-nginx Annotations & ConfigMap Security Auditor CLI (V2)."""
import argparse
import json
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import urlparse

import yaml


@dataclass
class Finding:
    rule_id: str
    severity: str
    title: str
    file: str
    resource: str
    key: str
    value: str
    remediation: str


SNIPPET_KEYS = (
    "nginx.ingress.kubernetes.io/configuration-snippet",
    "nginx.ingress.kubernetes.io/server-snippet",
    "nginx.ingress.kubernetes.io/stream-snippet",
    "nginx.ingress.kubernetes.io/auth-snippet",
    "nginx.ingress.kubernetes.io/modsecurity-snippet",
)

DANGEROUS_SNIPPET_RE = re.compile(
    r"(lua_code_cache|content_by_lua|access_by_lua|init_by_lua|set_by_lua|header_filter_by_lua|body_filter_by_lua|log_by_lua|balancer_by_lua|lua_package_path|ssl_engine|load_module|include\s+|proxy_pass\s+|alias\s+/|root\s+/etc|/var/run/secrets)",
    re.IGNORECASE,
)

METADATA_HOSTS = {"169.254.169.254", "metadata.google.internal", "100.100.100.200", "fd00:ec2::254"}


def _is_truthy(val: Any) -> bool:
    if val is True:
        return True
    if val is False or val is None:
        return False
    return str(val).strip().lower() in ("true", "yes", "on", "1")


def _is_falsy(val: Any) -> bool:
    if val is False:
        return True
    if val is True or val is None:
        return False
    return str(val).strip().lower() in ("false", "no", "off", "0")


def audit_manifests(text: str, filename: str = "ingress.yaml") -> List[Finding]:
    findings: List[Finding] = []
    docs = [d for d in yaml.safe_load_all(text) if isinstance(d, dict)]

    for doc in docs:
        kind = doc.get("kind", "Unknown")
        meta = doc.get("metadata") or {}
        name = meta.get("name", "<unnamed>")
        res = f"{kind}/{name}"

        if kind == "ConfigMap":
            data = doc.get("data") or {}
            if _is_truthy(data.get("allow-snippet-annotations")):
                findings.append(Finding("ING-001", "CRITICAL", "ConfigMap enables allow-snippet-annotations (RCE/config-injection risk)",
                                        filename, res, "allow-snippet-annotations", str(data.get("allow-snippet-annotations")), "Set allow-snippet-annotations: 'false'."))
            if str(data.get("annotations-risk-level", "")).strip().lower() == "critical":
                findings.append(Finding("ING-002", "HIGH", "ConfigMap sets annotations-risk-level to Critical",
                                        filename, res, "annotations-risk-level", "Critical", "Set annotations-risk-level: 'High' or lower."))
            continue

        if kind != "Ingress":
            continue

        ann: Dict[str, Any] = meta.get("annotations") or {}

        # 1. Snippet annotations (CVE-2021-25742 / CVE-2025-1974 class)
        for sk in SNIPPET_KEYS:
            if sk in ann and ann[sk] is not None:
                val = str(ann[sk])
                sev = "CRITICAL" if DANGEROUS_SNIPPET_RE.search(val) else "HIGH"
                findings.append(Finding("ING-003", sev, f"Raw NGINX snippet annotation used ({sk.split('/')[-1]})",
                                        filename, res, sk, val[:120], "Replace raw NGINX snippets with first-class typed annotations or Gateway API filters."))

        # 2. SSL redirect disabled (handles YAML bool False or string 'false'/'off')
        for rk in ("nginx.ingress.kubernetes.io/ssl-redirect", "nginx.ingress.kubernetes.io/force-ssl-redirect"):
            if rk in ann and _is_falsy(ann[rk]):
                findings.append(Finding("ING-004", "HIGH", f"HTTPS redirect disabled ({rk.split('/')[-1]}=false)",
                                        filename, res, rk, str(ann[rk]), "Enable ssl-redirect: 'true'."))

        # 3. CORS wildcard / multi-origin / null / wildcard subdomain + credentials
        cors_on = _is_truthy(ann.get("nginx.ingress.kubernetes.io/enable-cors"))
        cors_origin = str(ann.get("nginx.ingress.kubernetes.io/cors-allow-origin", ""))
        cors_creds = _is_truthy(ann.get("nginx.ingress.kubernetes.io/cors-allow-credentials"))
        if cors_on and cors_creds:
            origins = [o.strip() for o in cors_origin.split(",") if o.strip()]
            if any(o == "*" or o.lower() == "null" or "*" in o for o in origins):
                findings.append(Finding("ING-005", "HIGH", "Insecure CORS: wildcard/null origin with allow-credentials=true",
                                        filename, res, "cors-allow-origin", cors_origin, "Specify explicit trusted origins when cors-allow-credentials is true."))

        # 4. Backend TLS verification disabled (handles YAML 1.1 unquoted 'off' -> False!)
        pv_key = "nginx.ingress.kubernetes.io/proxy-ssl-verify"
        if pv_key in ann and _is_falsy(ann[pv_key]):
            findings.append(Finding("ING-006", "HIGH", "Upstream backend TLS verification disabled (proxy-ssl-verify=off)",
                                    filename, res, pv_key, str(ann[pv_key]), "Set proxy-ssl-verify: 'on' and mount proxy-ssl-secret CA."))

        # 5. Wildcard whitelist-source-range
        wsr = str(ann.get("nginx.ingress.kubernetes.io/whitelist-source-range", ""))
        if any(tok.strip() in ("0.0.0.0/0", "::/0") for tok in wsr.split(",") if tok.strip()):
            findings.append(Finding("ING-007", "MEDIUM", "whitelist-source-range contains wildcard 0.0.0.0/0 or ::/0",
                                    filename, res, "nginx.ingress.kubernetes.io/whitelist-source-range", wsr, "Restrict whitelist-source-range to explicit CIDRs."))

        # 6. auth-url SSRF (multi-cloud metadata hosts + link-local) or HTTP
        auth_url = str(ann.get("nginx.ingress.kubernetes.io/auth-url", "")).strip()
        if auth_url:
            parsed = urlparse(auth_url)
            host = (parsed.hostname or "").lower()
            if host in METADATA_HOSTS or host.startswith("169.254."):
                findings.append(Finding("ING-008", "CRITICAL", f"auth-url targets cloud metadata endpoint ({host})",
                                        filename, res, "nginx.ingress.kubernetes.io/auth-url", auth_url, "Point auth-url only to trusted internal HTTPS auth services."))
            elif parsed.scheme.lower() == "http":
                findings.append(Finding("ING-009", "MEDIUM", "auth-url uses unencrypted HTTP",
                                        filename, res, "nginx.ingress.kubernetes.io/auth-url", auth_url, "Use https:// for external auth-url endpoints."))

        # 7. Missing TLS spec on Ingress
        spec = doc.get("spec") or {}
        if not spec.get("tls"):
            findings.append(Finding("ING-010", "MEDIUM", "Ingress spec defines no TLS certificates",
                                    filename, res, "spec.tls", "<missing>", "Configure spec.tls with a valid TLS secretName."))

    return findings


def to_sarif(findings: List[Finding]) -> dict:
    sev_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {"driver": {"name": "nginx-ingress-security-auditor", "version": "2.0.0"}},
            "results": [{
                "ruleId": f.rule_id,
                "level": sev_map.get(f.severity, "warning"),
                "message": {"text": f"{f.title} ({f.resource} {f.key}). {f.remediation}"},
                "locations": [{"physicalLocation": {"artifactLocation": {"uri": f.file}}}]
            } for f in findings]
        }]
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Audit Kubernetes ingress-nginx YAML manifests for security risks.")
    parser.add_argument("manifest", help="Path to YAML manifest")
    parser.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    parser.add_argument("--fail-on", choices=["CRITICAL", "HIGH", "MEDIUM", "LOW", "NONE"], default="HIGH")
    args = parser.parse_args(argv)

    try:
        text = Path(args.manifest).read_text(encoding="utf-8")
        findings = audit_manifests(text, str(args.manifest))
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as exc:
        print(f"Error auditing manifest: {exc}", file=sys.stderr)
        return 2

    if args.format == "json":
        print(json.dumps([asdict(f) for f in findings], indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif(findings), indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.resource}) {f.title}")
        if not findings:
            print("OK: No security findings detected.")
    order = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1, "NONE": 99}
    return 1 if any(order.get(f.severity, 0) >= order[args.fail_on] for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
