#!/usr/bin/env python3
"""Offline SBOM (CycloneDX & SPDX JSON) NTIA Minimum-Elements Compliance Auditor CLI (P07, V3).

Validates CycloneDX (1.4/1.5) and SPDX (2.2/2.3) JSON SBOMs for:
- SBOM-001: Missing document metadata (timestamp, non-empty tools/authors; handles CDX 1.5 object tools)
- SBOM-002: Component missing name or version
- SBOM-003: Component missing unique identifier (PURL or CPE)
- SBOM-004: Component missing cryptographic hash (SHA-256+)
- SBOM-005: Missing dependency / relationship graph
- SBOM-006: Missing license or strong-copyleft (GPL/AGPL) in simple OR compound SPDX expressions
- SBOM-007: Missing NTIA supplier/originator attribution
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

COPYLEFT_TOKEN_RE = re.compile(r"^(?:A?GPL)(?:-|$)", re.IGNORECASE)
EXPR_SPLIT_RE = re.compile(r"[\s()]+")


def find_copyleft_tokens(expr: str) -> list[str]:
    hits = []
    for tok in EXPR_SPLIT_RE.split(expr.strip()):
        if not tok or tok.upper() in {"AND", "OR", "WITH"}:
            continue
        if COPYLEFT_TOKEN_RE.match(tok):
            hits.append(tok)
    return hits


def _has_cdx_tools(tools) -> bool:
    if isinstance(tools, list):
        return any(bool(t) for t in tools)
    if isinstance(tools, dict):
        return bool(tools.get("components") or tools.get("services"))
    return False


def audit_cyclonedx(doc: dict) -> list[dict]:
    findings: list[dict] = []
    meta = doc.get("metadata") or {}
    if not meta.get("timestamp") or not (_has_cdx_tools(meta.get("tools")) or meta.get("authors")):
        findings.append({"rule": "SBOM-001", "severity": "HIGH", "message": "CycloneDX metadata missing timestamp or non-empty tools/authors"})
    comps = doc.get("components") or []
    for i, c in enumerate(comps):
        if not isinstance(c, dict):
            continue
        cid = c.get("name") or f"component[{i}]"
        if not c.get("name") or not c.get("version"):
            findings.append({"rule": "SBOM-002", "severity": "HIGH", "component": cid, "message": "Missing component name or version"})
        if not c.get("purl") and not c.get("cpe"):
            findings.append({"rule": "SBOM-003", "severity": "HIGH", "component": cid, "message": "Missing unique identifier (purl or cpe)"})
        hashes = c.get("hashes") or []
        if not any(isinstance(h, dict) and h.get("alg") in {"SHA-256", "SHA-384", "SHA-512"} and h.get("content") for h in hashes):
            findings.append({"rule": "SBOM-004", "severity": "MEDIUM", "component": cid, "message": "Missing SHA-256+ cryptographic hash"})
        if not (c.get("supplier") or c.get("publisher") or c.get("author")):
            findings.append({"rule": "SBOM-007", "severity": "MEDIUM", "component": cid, "message": "Missing NTIA supplier/publisher/author attribution"})
        lics = c.get("licenses") or []
        if not lics:
            findings.append({"rule": "SBOM-006", "severity": "MEDIUM", "component": cid, "message": "Missing license declaration"})
        else:
            for lobj in lics:
                if not isinstance(lobj, dict):
                    continue
                lsub = lobj.get("license")
                lid = str((lsub.get("id") if isinstance(lsub, dict) else None) or lobj.get("expression") or "")
                hits = find_copyleft_tokens(lid)
                if hits:
                    findings.append({"rule": "SBOM-006", "severity": "LOW", "component": cid, "message": f"Strong-copyleft license token(s) {hits} in '{lid}'"})
    if comps and not (doc.get("dependencies") or []):
        findings.append({"rule": "SBOM-005", "severity": "HIGH", "message": "Missing dependency relationship graph (dependencies[])"})
    return findings


def audit_spdx(doc: dict) -> list[dict]:
    findings: list[dict] = []
    ci = doc.get("creationInfo") or {}
    if not ci.get("created") or not ci.get("creators"):
        findings.append({"rule": "SBOM-001", "severity": "HIGH", "message": "SPDX creationInfo missing created timestamp or creators"})
    pkgs = doc.get("packages") or []
    for i, p in enumerate(pkgs):
        if not isinstance(p, dict):
            continue
        pid = p.get("name") or f"package[{i}]"
        if not p.get("name") or not p.get("versionInfo"):
            findings.append({"rule": "SBOM-002", "severity": "HIGH", "component": pid, "message": "Missing package name or versionInfo"})
        ext_refs = p.get("externalRefs") or []
        if not any(isinstance(r, dict) and r.get("referenceType") in {"purl", "cpe23Type", "cpe22Type"} for r in ext_refs):
            findings.append({"rule": "SBOM-003", "severity": "HIGH", "component": pid, "message": "Missing externalRef purl/cpe"})
        ck = p.get("checksums") or []
        if not any(isinstance(c, dict) and c.get("algorithm") in {"SHA256", "SHA384", "SHA512"} and c.get("checksumValue") for c in ck):
            findings.append({"rule": "SBOM-004", "severity": "MEDIUM", "component": pid, "message": "Missing SHA256+ checksum"})
        sup = str(p.get("supplier") or p.get("originator") or "").strip()
        if not sup or sup.upper() in {"NOASSERTION", "NONE"}:
            findings.append({"rule": "SBOM-007", "severity": "MEDIUM", "component": pid, "message": "Missing NTIA supplier/originator attribution"})
        concl = str(p.get("licenseConcluded") or "").strip()
        decl = str(p.get("licenseDeclared") or "").strip()
        effective = concl if concl.upper() not in {"", "NOASSERTION", "NONE"} else decl
        if not effective or effective.upper() in {"NOASSERTION", "NONE"}:
            findings.append({"rule": "SBOM-006", "severity": "MEDIUM", "component": pid, "message": "Missing or NOASSERTION/NONE license"})
        else:
            hits = find_copyleft_tokens(effective)
            if hits:
                findings.append({"rule": "SBOM-006", "severity": "LOW", "component": pid, "message": f"Strong-copyleft license token(s) {hits} in '{effective}'"})
    if pkgs and not (doc.get("relationships") or []):
        findings.append({"rule": "SBOM-005", "severity": "HIGH", "message": "Missing SPDX relationships[] graph"})
    return findings


def audit_sbom(doc: dict) -> dict:
    if doc.get("bomFormat") == "CycloneDX":
        return {"format": "CycloneDX", "findings": audit_cyclonedx(doc)}
    if "spdxVersion" in doc:
        return {"format": "SPDX", "findings": audit_spdx(doc)}
    raise ValueError("Unsupported SBOM JSON format (expected CycloneDX bomFormat or SPDX spdxVersion)")


def self_test() -> int:
    bad_cdx = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "metadata": {"timestamp": "2026-12-30T00:00:00Z", "tools": {"components": []}},
        "components": [{"name": "mystery-lib", "licenses": [{"expression": "MIT OR GPL-3.0-only"}]}],
    }
    res_bad = audit_sbom(bad_cdx)
    rules = {f["rule"] for f in res_bad["findings"]}
    expected = {"SBOM-001", "SBOM-002", "SBOM-003", "SBOM-004", "SBOM-005", "SBOM-006", "SBOM-007"}
    assert expected <= rules, f"Missing rules: {expected - rules}"
    assert find_copyleft_tokens("LGPL-2.1-only") == []

    good_spdx = {
        "spdxVersion": "SPDX-2.3",
        "creationInfo": {"created": "2026-12-30T00:00:00Z", "creators": ["Tool: syft-1.0"]},
        "packages": [
            {
                "name": "requests",
                "SPDXID": "SPDXRef-requests",
                "versionInfo": "2.32.3",
                "supplier": "Organization: PSF",
                "externalRefs": [{"referenceType": "purl", "referenceLocator": "pkg:pypi/requests@2.32.3"}],
                "checksums": [{"algorithm": "SHA256", "checksumValue": "a" * 64}],
                "licenseConcluded": "NOASSERTION",
                "licenseDeclared": "Apache-2.0",
            }
        ],
        "relationships": [{"spdxElementId": "SPDXRef-DOCUMENT", "relationshipType": "DESCRIBES", "relatedSpdxElement": "SPDXRef-requests"}],
    }
    assert audit_sbom(good_spdx)["findings"] == []
    print("sbom_lint self-test: 2/2 PASS (compound MIT OR GPL-3.0 caught, CDX 1.5 empty tools & NTIA supplier verified)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline SBOM (CycloneDX & SPDX) NTIA Compliance Auditor")
    ap.add_argument("sbom_json", nargs="?", help="Path to CycloneDX or SPDX JSON file")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.sbom_json:
        ap.error("Provide sbom_json or --self-test")
    doc = json.loads(Path(args.sbom_json).read_text(encoding="utf-8"))
    res = audit_sbom(doc)
    print(json.dumps(res, indent=2))
    return 1 if res["findings"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
