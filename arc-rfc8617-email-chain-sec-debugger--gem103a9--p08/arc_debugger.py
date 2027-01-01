#!/usr/bin/env python3
"""RFC 8617 Authenticated Received Chain (ARC) Header Chain Security Debugger."""
import argparse, json, re, sys
from dataclasses import dataclass, asdict
from typing import Dict, List, Tuple

@dataclass
class Finding:
    rule_id: str
    severity: str
    instance: int
    message: str
    rfc_ref: str

def _unfold_headers(raw_email: str) -> List[Tuple[str, str]]:
    headers = []
    cur_name, cur_val = None, []
    for line in raw_email.splitlines():
        if line == "":
            break
        if line[0] in (" ", "\t") and cur_name is not None:
            cur_val.append(line.strip())
        elif ":" in line:
            if cur_name is not None:
                headers.append((cur_name, " ".join(cur_val)))
            name, val = line.split(":", 1)
            cur_name, cur_val = name.strip(), [val.strip()]
    if cur_name is not None:
        headers.append((cur_name, " ".join(cur_val)))
    return headers

def _parse_tag_list(val: str) -> Dict[str, str]:
    tags = {}
    for part in val.split(";"):
        part = part.strip()
        if "=" in part:
            k, v = part.split("=", 1)
            tags[k.strip()] = re.sub(r"\s+", "", v.strip()) if k.strip() not in ("h",) else v.strip()
    return tags

def _parse_aar_instance(val: str) -> Tuple[int, str]:
    m = re.match(r"^\s*i\s*=\s*(\d+)\s*;(.*)$", val)
    if not m:
        return -1, val
    return int(m.group(1)), m.group(2).strip()

def debug_arc_chain(raw_email: str) -> Dict:
    headers = _unfold_headers(raw_email)
    findings: List[Finding] = []
    seals: Dict[int, List[Dict[str, str]]] = {}
    ams_map: Dict[int, List[Dict[str, str]]] = {}
    aar_map: Dict[int, List[str]] = {}

    for name, val in headers:
        lname = name.lower()
        if lname == "arc-seal":
            tags = _parse_tag_list(val)
            inst = int(tags["i"]) if tags.get("i", "").isdigit() else -1
            seals.setdefault(inst, []).append(tags)
        elif lname == "arc-message-signature":
            tags = _parse_tag_list(val)
            inst = int(tags["i"]) if tags.get("i", "").isdigit() else -1
            ams_map.setdefault(inst, []).append(tags)
        elif lname == "arc-authentication-results":
            inst, body = _parse_aar_instance(val)
            aar_map.setdefault(inst, []).append(body)

    all_instances = sorted(set(seals) | set(ams_map) | set(aar_map))
    if not all_instances:
        return {"chain_status": "none", "set_count": 0, "score": 100, "findings": [], "sets": []}

    valid_insts = [i for i in all_instances if i >= 1]
    max_i = max(valid_insts) if valid_insts else 0
    if max_i > 50:
        findings.append(Finding("ARC-001", "CRITICAL", max_i,
            f"ARC instance number i={max_i} exceeds RFC 8617 maximum limit of 50.", "RFC 8617 §4.1"))

    invalid_insts = [i for i in all_instances if i < 1]
    if invalid_insts:
        findings.append(Finding("ARC-002", "CRITICAL", invalid_insts[0],
            f"One or more ARC headers have invalid or missing 'i=' instance tags ({invalid_insts}; RFC 8617 requires i >= 1).", "RFC 8617 §4.1"))

    # Check contiguous 1..max_i and completeness of (AS, AMS, AAR)
    sets_summary = []
    chain_failed = False
    for i in range(1, max_i + 1):
        s_list = seals.get(i, [])
        m_list = ams_map.get(i, [])
        a_list = aar_map.get(i, [])

        if len(s_list) != 1 or len(m_list) != 1 or len(a_list) != 1:
            findings.append(Finding("ARC-003", "CRITICAL", i,
                f"Incomplete or duplicated ARC set i={i} (AS={len(s_list)}, AMS={len(m_list)}, AAR={len(a_list)}).",
                "RFC 8617 §5.2"))
            chain_failed = True

        seal = s_list[0] if s_list else {}
        ams = m_list[0] if m_list else {}
        cv = seal.get("cv", "").lower()

        # RFC 8617 §5.1.1 cv state machine
        if i == 1 and cv != "none":
            findings.append(Finding("ARC-004", "CRITICAL", i,
                f"First ARC-Seal (i=1) MUST have cv=none, got cv='{cv or 'MISSING'}'.", "RFC 8617 §5.1.1"))
            chain_failed = True
        elif i > 1:
            if cv == "none":
                findings.append(Finding("ARC-005", "CRITICAL", i,
                    f"Subsequent ARC-Seal (i={i}) MUST NOT have cv=none.", "RFC 8617 §5.1.1"))
                chain_failed = True
            elif cv == "fail":
                findings.append(Finding("ARC-006", "HIGH", i,
                    f"ARC-Seal at i={i} recorded chain validation failure (cv=fail); chain is broken.", "RFC 8617 §5.2"))
                chain_failed = True
            elif cv != "pass":
                findings.append(Finding("ARC-007", "CRITICAL", i,
                    f"Invalid cv value '{cv}' in ARC-Seal i={i}.", "RFC 8617 §4.1.3"))
                chain_failed = True

        # Required tags in AS & AMS
        if seal:
            missing_as = [t for t in ("a", "b", "cv", "d", "i", "s", "t") if not seal.get(t)]
            if missing_as:
                findings.append(Finding("ARC-008", "HIGH", i,
                    f"ARC-Seal i={i} missing required tags: {', '.join(missing_as)}.", "RFC 8617 §4.1.3"))
            if "sha1" in seal.get("a", "").lower():
                findings.append(Finding("ARC-009", "HIGH", i,
                    f"ARC-Seal i={i} uses deprecated SHA-1 algorithm ({seal.get('a')}).", "RFC 8617 §4.1.3 / RFC 8301"))

        if ams:
            missing_ams = [t for t in ("a", "b", "bh", "d", "h", "i", "s") if not ams.get(t)]
            if missing_ams:
                findings.append(Finding("ARC-010", "HIGH", i,
                    f"ARC-Message-Signature i={i} missing required tags: {', '.join(missing_ams)}.", "RFC 8617 §4.1.2"))
            if "sha1" in ams.get("a", "").lower():
                findings.append(Finding("ARC-011", "HIGH", i,
                    f"ARC-Message-Signature i={i} uses deprecated SHA-1 algorithm ({ams.get('a')}).", "RFC 8301"))
            signed_h = [h.strip().lower() for h in ams.get("h", "").split(":") if h.strip()]
            if "from" not in signed_h:
                findings.append(Finding("ARC-012", "HIGH", i,
                    f"ARC-Message-Signature i={i} does not sign the 'From' header.", "RFC 8617 §4.1.2"))

        sets_summary.append({
            "i": i, "d": seal.get("d", ""), "s": seal.get("s", ""),
            "cv": cv, "as_alg": seal.get("a", ""), "ams_alg": ams.get("a", "")
        })

    status = "fail" if (chain_failed or any(f.severity == "CRITICAL" for f in findings)) else "pass"
    weights = {"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 5}
    risk = min(100, sum(weights[f.severity] for f in findings))
    return {
        "chain_status": status,
        "set_count": max_i,
        "score": max(0, 100 - risk),
        "finding_count": len(findings),
        "sets": sets_summary,
        "findings": [asdict(f) for f in findings],
    }

def main():
    ap = argparse.ArgumentParser(description="Debug RFC 8617 ARC email header chains.")
    ap.add_argument("file", help="Path to raw RFC 5322 email (.eml) file")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    res = debug_arc_chain(open(args.file, encoding="utf-8").read())
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"ARC Chain Status: {res['chain_status'].upper()} | Sets: {res['set_count']} | Score: {res['score']}/100")
        for f in res["findings"]:
            print(f"  [{f['severity']}] {f['rule_id']} (i={f['instance']}, {f['rfc_ref']}): {f['message']}")
    sys.exit(1 if res["chain_status"] == "fail" else 0)

if __name__ == "__main__":
    main()
