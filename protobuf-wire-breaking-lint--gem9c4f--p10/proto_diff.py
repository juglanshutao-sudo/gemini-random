#!/usr/bin/env python3
"""Offline Protocol Buffers (.proto) Wire-Compatibility & Breaking-Change Diff CLI."""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

PROTO_MAX_FIELD = 536870911
WIRE_GROUPS = {
    "int32": "varint", "int64": "varint", "uint32": "varint", "uint64": "varint", "bool": "varint",
    "sint32": "zigzag32", "sint64": "zigzag64",
    "fixed32": "i32", "sfixed32": "i32", "float": "i32",
    "fixed64": "i64", "sfixed64": "i64", "double": "i64",
    "string": "len", "bytes": "len",
}


def strip_proto_comments(text: str) -> str:
    """Strip // and /* */ comments while preserving string literals like 'http://...'."""
    out = []
    i, n = 0, len(text)
    in_q = None
    while i < n:
        ch = text[i]
        if in_q:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == in_q:
                in_q = None
            i += 1
        else:
            if ch in ('"', "'"):
                in_q = ch
                out.append(ch)
                i += 1
            elif ch == "/" and i + 1 < n and text[i + 1] == "/":
                while i < n and text[i] != "\n":
                    i += 1
            elif ch == "/" and i + 1 < n and text[i + 1] == "*":
                i += 2
                while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                    i += 1
                i += 2
            else:
                out.append(ch)
                i += 1
    return "".join(out)


def _extract_blocks(text: str, keyword: str) -> List[Tuple[str, str]]:
    """Balanced-brace extractor returning (name, body) for top-level or nested blocks."""
    res: List[Tuple[str, str]] = []
    pat = re.compile(rf"\b{keyword}\s+([A-Za-z_][A-Za-z0-9_]*)\s*\{{")
    pos = 0
    while True:
        m = pat.search(text, pos)
        if not m:
            break
        name = m.group(1)
        start = m.end()
        depth = 1
        i = start
        while i < len(text) and depth > 0:
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
            i += 1
        body = text[start:i - 1]
        res.append((name, body))
        pos = i
    return res


def _strip_nested_blocks(body: str) -> str:
    """Remove nested message/enum/oneof {...} bodies while keeping oneof fields if desired."""
    out = []
    i, n = 0, len(body)
    pat = re.compile(r"\b(?:message|enum)\s+[A-Za-z_][A-Za-z0-9_]*\s*\{")
    while i < n:
        m = pat.search(body, i)
        if not m:
            out.append(body[i:])
            break
        out.append(body[i:m.start()])
        j = m.end()
        depth = 1
        while j < n and depth > 0:
            if body[j] == "{":
                depth += 1
            elif body[j] == "}":
                depth -= 1
            j += 1
        i = j
    return "".join(out)


def _is_reserved(fnum: int, ranges: List[Tuple[int, int]]) -> bool:
    return any(a <= fnum <= b for a, b in ranges)


def parse_proto(text: str) -> Dict:
    clean = strip_proto_comments(text)
    pkg_m = re.search(r"\bpackage\s+([A-Za-z0-9_.]+)\s*;", clean)
    pkg = pkg_m.group(1) if pkg_m else ""
    messages: Dict[str, Dict] = {}
    enums: Dict[str, Dict[int, str]] = {}
    services: Dict[str, Dict[str, tuple]] = {}

    def walk_messages(src: str, prefix: str = "") -> None:
        for name, body in _extract_blocks(src, "message"):
            fq = f"{prefix}.{name}" if prefix else name
            walk_messages(body, fq)
            for ename, ebody in _extract_blocks(body, "enum"):
                vals = {int(vm.group(2)): vm.group(1) for vm in re.finditer(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(-?\d+)", ebody)}
                enums[f"{fq}.{ename}"] = vals
            flat = _strip_nested_blocks(body)
            fields: Dict[int, Dict] = {}
            reserved: List[Tuple[int, int]] = []
            for rm in re.finditer(r"\breserved\s+([^;]+);", flat):
                for tok in rm.group(1).split(","):
                    tok = tok.strip()
                    rm_range = re.match(r"^(\d+)\s+to\s+(\d+|max)$", tok)
                    if rm_range:
                        a = int(rm_range.group(1))
                        b = PROTO_MAX_FIELD if rm_range.group(2) == "max" else int(rm_range.group(2))
                        reserved.append((a, b))
                    elif tok.isdigit():
                        v = int(tok)
                        reserved.append((v, v))
            # Parse map<K, V> fields first
            for mm in re.finditer(r"\bmap\s*<\s*([A-Za-z0-9_.]+)\s*,\s*([A-Za-z0-9_.]+)\s*>\s+([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(\d+)", flat):
                fnum = int(mm.group(4))
                fields[fnum] = {"label": "repeated", "type": f"map<{mm.group(1)},{mm.group(2)}>", "name": mm.group(3)}
            # Parse regular fields (excluding map lines already captured)
            flat_nomap = re.sub(r"\bmap\s*<[^>]+>\s+[A-Za-z_][A-Za-z0-9_]*\s*=\s*\d+[^;]*;", "", flat)
            for fm in re.finditer(r"(?:(repeated|optional|required)\s+)?([A-Za-z_][A-Za-z0-9_.]*)\s+([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(\d+)", flat_nomap):
                label, ftype, fname, fnum = fm.group(1) or "", fm.group(2), fm.group(3), int(fm.group(4))
                if ftype in ("option", "syntax", "package", "reserved"):
                    continue
                fields[fnum] = {"label": label, "type": ftype, "name": fname}
            messages[fq] = {"fields": fields, "reserved": reserved}

    walk_messages(clean)

    clean_nomsg = re.sub(r"\bmessage\s+[A-Za-z_][A-Za-z0-9_]*\s*\{", lambda m: m.group(0), clean)
    # Strip only message blocks when extracting top-level enums
    out_tl, i, n = [], 0, len(clean)
    mp = re.compile(r"\bmessage\s+[A-Za-z_][A-Za-z0-9_]*\s*\{")
    while i < n:
        m = mp.search(clean, i)
        if not m:
            out_tl.append(clean[i:])
            break
        out_tl.append(clean[i:m.start()])
        j, depth = m.end(), 1
        while j < n and depth > 0:
            if clean[j] == "{": depth += 1
            elif clean[j] == "}": depth -= 1
            j += 1
        i = j
    for name, body in _extract_blocks("".join(out_tl), "enum"):
        vals = {int(vm.group(2)): vm.group(1) for vm in re.finditer(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(-?\d+)", body)}
        enums[name] = vals

    for sname, body in _extract_blocks(clean, "service"):
        rpcs = {}
        for rm in re.finditer(r"\brpc\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(\s*(stream\s+)?([A-Za-z0-9_.]+)\s*\)\s*returns\s*\(\s*(stream\s+)?([A-Za-z0-9_.]+)\s*\)", body):
            rpcs[rm.group(1)] = (bool(rm.group(2)), rm.group(3), bool(rm.group(4)), rm.group(5))
        services[sname] = rpcs

    return {"package": pkg, "messages": messages, "enums": enums, "services": services}


def _wire_group(ftype: str, enum_names: set) -> str:
    if ftype in WIRE_GROUPS:
        return WIRE_GROUPS[ftype]
    if ftype in enum_names or any(en.endswith(f".{ftype}") for en in enum_names):
        return "varint"
    return ftype


def diff_protos(old_txt: str, new_txt: str) -> List[Dict]:
    old = parse_proto(old_txt)
    new = parse_proto(new_txt)
    old_enums = set(old["enums"].keys())
    new_enums = set(new["enums"].keys())
    findings: List[Dict] = []

    if old["package"] and old["package"] != new["package"]:
        findings.append({"rule": "PB001", "severity": "CRITICAL", "target": "package", "message": f"Package changed: '{old['package']}' -> '{new['package']}'."})

    for mname, omsg in old["messages"].items():
        if mname not in new["messages"]:
            findings.append({"rule": "PB002", "severity": "CRITICAL", "target": mname, "message": f"Message '{mname}' was removed."})
            continue
        nmsg = new["messages"][mname]
        for fnum, ofld in omsg["fields"].items():
            if fnum not in nmsg["fields"]:
                if not _is_reserved(fnum, nmsg["reserved"]):
                    findings.append({"rule": "PB003", "severity": "HIGH", "target": f"{mname}#{fnum}", "message": f"Field '{mname}.{ofld['name']}' (#{fnum}) removed without adding 'reserved {fnum};'."})
                continue
            nfld = nmsg["fields"][fnum]
            og = _wire_group(ofld["type"], old_enums)
            ng = _wire_group(nfld["type"], new_enums)
            if og != ng:
                findings.append({"rule": "PB004", "severity": "CRITICAL", "target": f"{mname}#{fnum}", "message": f"Wire-incompatible type change on '{mname}#{fnum}': {ofld['type']} -> {nfld['type']}."})
            if (ofld["label"] == "repeated") != (nfld["label"] == "repeated"):
                findings.append({"rule": "PB005", "severity": "CRITICAL", "target": f"{mname}#{fnum}", "message": f"Label changed between singular and repeated on '{mname}#{fnum}'."})

    for ename, ovals in old["enums"].items():
        if ename not in new["enums"]:
            findings.append({"rule": "PB006", "severity": "CRITICAL", "target": ename, "message": f"Enum '{ename}' was removed."})
            continue
        nvals = new["enums"][ename]
        for num, vname in ovals.items():
            if num not in nvals:
                findings.append({"rule": "PB007", "severity": "CRITICAL", "target": f"{ename}.{vname}", "message": f"Enum value '{ename}.{vname}={num}' was removed."})

    for sname, orpcs in old["services"].items():
        if sname not in new["services"]:
            findings.append({"rule": "PB008", "severity": "CRITICAL", "target": sname, "message": f"Service '{sname}' was removed."})
            continue
        nrpcs = new["services"][sname]
        for rname, osig in orpcs.items():
            if rname not in nrpcs:
                findings.append({"rule": "PB009", "severity": "CRITICAL", "target": f"{sname}.{rname}", "message": f"RPC '{sname}.{rname}' was removed."})
            elif nrpcs[rname] != osig:
                findings.append({"rule": "PB010", "severity": "CRITICAL", "target": f"{sname}.{rname}", "message": f"RPC '{sname}.{rname}' request/response or streaming signature changed."})
    return findings


def run_self_tests() -> int:
    old_p = """
syntax = "proto3";
package acme.v1;
option go_package = "https://example.com/acme/v1;acmev1";
enum Status { STATUS_UNSPECIFIED = 0; STATUS_OK = 1; STATUS_ERR = 2; }
message User {
  message Meta { string note = 1; }
  string id = 1;
  int32 age = 2;
  string legacy = 3;
  Status status = 4;
  map<string, int32> labels = 5;
  string future_removed = 20;
}
service UserSvc {
  rpc GetUser(User) returns (User);
}
"""
    new_bad = """
syntax = "proto3";
package acme.v2;
enum Status { STATUS_UNSPECIFIED = 0; STATUS_OK = 1; }
message User {
  message Meta { string note = 1; }
  string id = 1;
  string age = 2;
  Status status = 4;
  map<string, int32> labels = 5;
}
service UserSvc {
  rpc GetUser(stream User) returns (User);
}
"""
    r1 = {f["rule"] for f in diff_protos(old_p, new_bad)}
    assert {"PB001", "PB003", "PB004", "PB007", "PB010"}.issubset(r1), f"Missing: {r1}"

    new_safe = """
syntax = "proto3";
package acme.v1;
option go_package = "https://example.com/acme/v1;acmev1";
enum Status { STATUS_UNSPECIFIED = 0; STATUS_OK = 1; STATUS_ERR = 2; STATUS_PENDING = 3; }
message User {
  message Meta { string note = 1; }
  reserved 3, 20 to max;
  reserved "token";
  string id = 1;
  int64 age = 2;
  int32 status = 4;
  map<string, int32> labels = 5;
  string email = 6;
}
service UserSvc {
  rpc GetUser(User) returns (User);
}
"""
    assert diff_protos(old_p, new_safe) == [], f"Unexpected: {diff_protos(old_p, new_safe)}"
    print("proto_diff self-test: 2/2 PASS")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline Protobuf wire-compatibility diff CLI.")
    ap.add_argument("--old")
    ap.add_argument("--new")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_tests()
    if not args.old or not args.new:
        ap.error("Provide --old and --new .proto files or --self-test")
    findings = diff_protos(Path(args.old).read_text(encoding="utf-8"), Path(args.new).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']} {f['target']}: {f['message']}")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
