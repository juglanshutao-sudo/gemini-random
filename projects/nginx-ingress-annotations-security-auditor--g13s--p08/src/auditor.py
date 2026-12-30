#!/usr/bin/env python3
"""Kubernetes ingress-nginx Annotations & ConfigMap Security Auditor CLI."""
import argparse
import json
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict, List

import yaml


@dataclass
class Finding:
    rule_id: str
    severity: str
    title: str
    resource: str
    key: str
    value: str
    remediation: str


SNIPPET_KEYS = (
    "nginx.ingress.kubernetes.io/configuration-snippet",
    "nginx.ingress.kubernetes.io/server-snippet",
    "nginx.ingress.kubernetes.io/stream-snippet",
    "nginx.ingress.kubernetes.io/auth-snippet",
)

DANGEROUS_SNIPPET_RE = re.compile(
    r"(lua_code_cache|content_by_lua|access_by_lua|init_by_lua|ssl_engine|load_module|alias\s+/|root\s+/etc|/var/run/secrets)",
    re.IGNORECASE,
)


def audit_manifests(text: str) -> List[Finding]:
    findings: List[Finding] = []
    docs = [d for d in yaml.safe_load_all(text) if isinstance(d, dict)]

    for doc in docs:
        kind = doc.get("kind", "Unknown")
        meta = doc.get("metadata") or {}
        name = meta.get("name", "<unnamed>")
        res = f"{kind}/{name}"

        if kind == "ConfigMap":
            data = doc.get("data") or {}
            if str(data.get("allow-snippet-annotations", "")).lower() == "true":
                findings.append(Finding("ING-001", "CRITICAL", "ConfigMap enables allow-snippet-annotations (RCE/config-injection risk)",
                                        res, "allow-snippet-annotations", "true", "Set allow-snippet-annotations: 'false' (default in hardened ingress-nginx)."))
            if str(data.get("annotations-risk-level", "")).lower() == "critical":
                findings.append(Finding("ING-002", "HIGH", "ConfigMap sets annotations-risk-level to Critical",
                                        res, "annotations-risk-level", "Critical", "Set annotations-risk-level: 'High' or lower."))
            continue

        if kind != "Ingress":
            continue

        ann: Dict[str, Any] = meta.get("annotations") or {}

        # 1. Snippet annotations (CVE-2021-25742 / CVE-2025-1974 class)
        for sk in SNIPPET_KEYS:
            if sk in ann:
                val = str(ann[sk])
                sev = "CRITICAL" if DANGEROUS_SNIPPET_RE.search(val) else "HIGH"
                findings.append(Finding("ING-003", sev, f"Raw NGINX snippet annotation used ({sk.split('/')[-1]})",
                                        res, sk, val[:120], "Replace raw NGINX snippets with first-class typed annotations or Gateway API filters."))

        # 2. SSL redirect disabled
        for rk in ("nginx.ingress.kubernetes.io/ssl-redirect", "nginx.ingress.kubernetes.io/force-ssl-redirect"):
            if str(ann.get(rk, "")).lower() == "false":
                findings.append(Finding("ING-004", "HIGH", f"HTTPS redirect disabled ({rk.split('/')[-1]}=false)",
                                        res, rk, "false", "Enable ssl-redirect: 'true' to prevent cleartext HTTP downgrade."))

        # 3. CORS wildcard + credentials
        cors_on = str(ann.get("nginx.ingress.kubernetes.io/enable-cors", "")).lower() == "true"
        cors_origin = str(ann.get("nginx.ingress.kubernetes.io/cors-allow-origin", ""))
        cors_creds = str(ann.get("nginx.ingress.kubernetes.io/cors-allow-credentials", "")).lower() == "true"
        if cors_on and cors_origin.strip() == "*" and cors_creds:
            findings.append(Finding("ING-005", "HIGH", "Insecure CORS: wildcard origin '*' with allow-credentials=true",
                                    res, "cors-allow-origin", "*", "Specify explicit trusted origins when cors-allow-credentials is true."))

        # 4. Backend TLS verification disabled
        if str(ann.get("nginx.ingress.kubernetes.io/proxy-ssl-verify", "")).lower() == "off":
            findings.append(Finding("ING-006", "HIGH", "Upstream backend TLS verification disabled (proxy-ssl-verify=off)",
                                    res, "nginx.ingress.kubernetes.io/proxy-ssl-verify", "off", "Set proxy-ssl-verify: 'on' and mount proxy-ssl-secret CA."))

        # 5. Wildcard whitelist-source-range
        wsr = str(ann.get("nginx.ingress.kubernetes.io/whitelist-source-range", ""))
        if any(tok.strip() in ("0.0.0.0/0", "::/0") for tok in wsr.split(",") if tok.strip()):
            findings.append(Finding("ING-007", "MEDIUM", "whitelist-source-range contains wildcard 0.0.0.0/0 or ::/0",
                                    res, "nginx.ingress.kubernetes.io/whitelist-source-range", wsr, "Restrict whitelist-source-range to explicit trusted CIDRs."))

        # 6. auth-url over plain HTTP or pointing to metadata IP
        auth_url = str(ann.get("nginx.ingress.kubernetes.io/auth-url", ""))
        if auth_url:
            if "169.254.169.254" in auth_url:
                findings.append(Finding("ING-008", "CRITICAL", "auth-url targets cloud metadata endpoint (SSRF)",
                                        res, "nginx.ingress.kubernetes.io/auth-url", auth_url, "Point auth-url only to trusted internal HTTPS auth services."))
            elif auth_url.lower().startswith("http://"):
                findings.append(Finding("ING-009", "MEDIUM", "auth-url uses unencrypted HTTP",
                                        res, "nginx.ingress.kubernetes.io/auth-url", auth_url, "Use https:// for external auth-url endpoints."))

        # 7. Missing TLS spec on Ingress
        spec = doc.get("spec") or {}
        if not spec.get("tls"):
            findings.append(Finding("ING-010", "MEDIUM", "Ingress spec defines no TLS certificates",
                                    res, "spec.tls", "<missing>", "Configure spec.tls with a valid TLS secretName."))

    return findings


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Audit Kubernetes ingress-nginx YAML manifests for security risks.")
    parser.add_argument("manifest", help="Path to YAML manifest")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args(argv)

    p = Path(args.manifest)
    findings = audit_manifests(p.read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.resource}) {f.title}")
        if not findings:
            print("OK: No security findings detected.")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
