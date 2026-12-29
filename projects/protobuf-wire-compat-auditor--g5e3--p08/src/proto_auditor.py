"""Protocol Buffers (.proto v2/v3) wire-format & source backward-compatibility auditor."""
from __future__ import annotations
import argparse
import json
import re
import sys
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Set, Tuple


@dataclass
class Finding:
    rule_id: str
    category: str  # WIRE | WIRE_JSON | FILE
    path: str
    message: str


WIRE_GROUP = {
    "int32": "varint", "int64": "varint", "uint32": "varint", "uint64": "varint", "bool": "varint",
    "sint32": "zigzag32", "sint64": "zigzag64",
    "fixed32": "i32", "sfixed32": "i32", "float": "i32",
    "fixed64": "i64", "sfixed64": "i64", "double": "i64",
    "string": "len_utf8", "bytes": "len_bytes",
}


def _strip_comments(text: str) -> str:
    text = re.sub(r"/\*[\s\S]*?\*/", "", text)
    text = re.sub(r"//.*", "", text)
    return text


def parse_proto(text: str) -> dict:
    clean = _strip_comments(text)
    pkg_m = re.search(r"\bpackage\s+([\w.]+)\s*;", clean)
    pkg = pkg_m.group(1) if pkg_m else ""
    messages: Dict[str, dict] = {}
    enums: Dict[str, Dict[int, str]] = {}

    for m in re.finditer(r"\bmessage\s+(\w+)\s*\{([^}]*)\}", clean):
        mname, body = m.group(1), m.group(2)
        fields: Dict[int, Tuple[str, str, str]] = {}  # tag -> (label, type, name)
        res_nums: Set[int] = set()
        res_names: Set[str] = set()
        for ln in body.splitlines():
            ln = ln.strip()
            if not ln:
                continue
            rm = re.match(r"^reserved\s+(.+);", ln)
            if rm:
                for tok in rm.group(1).split(","):
                    tok = tok.strip()
                    if tok.startswith('"') and tok.endswith('"'):
                        res_names.add(tok.strip('"'))
                    elif " to " in tok:
                        a, b = tok.split(" to ", 1)
                        if a.strip().isdigit() and b.strip().isdigit():
                            res_nums.update(range(int(a), int(b) + 1))
                    elif tok.isdigit():
                        res_nums.add(int(tok))
                continue
            fm = re.match(r"^(?:(optional|required|repeated)\s+)?(map<[^>]+>|[\w.]+)\s+(\w+)\s*=\s*(\d+)", ln)
            if fm:
                label = fm.group(1) or "singular"
                ftype = fm.group(2)
                fname = fm.group(3)
                tag = int(fm.group(4))
                fields[tag] = (label, ftype, fname)
        messages[mname] = {"fields": fields, "reserved_nums": res_nums, "reserved_names": res_names}

    for m in re.finditer(r"\benum\s+(\w+)\s*\{([^}]*)\}", clean):
        ename, body = m.group(1), m.group(2)
        vals: Dict[int, str] = {}
        for ln in body.splitlines():
            em = re.match(r"^\s*(\w+)\s*=\s*(-?\d+)", ln)
            if em:
                vals[int(em.group(2))] = em.group(1)
        enums[ename] = vals

    return {"package": pkg, "messages": messages, "enums": enums}


def diff_protos(old_text: str, new_text: str) -> List[Finding]:
    old = parse_proto(old_text)
    new = parse_proto(new_text)
    findings: List[Finding] = []

    if old["package"] != new["package"]:
        findings.append(Finding("PB001", "FILE", "package", f"Package changed '{old['package']}' -> '{new['package']}'."))

    for mname, om in old["messages"].items():
        if mname not in new["messages"]:
            findings.append(Finding("PB002", "WIRE", mname, f"Message '{mname}' was deleted."))
            continue
        nm = new["messages"][mname]
        for tag, (olabel, otype, oname) in om["fields"].items():
            if tag not in nm["fields"]:
                if tag not in nm["reserved_nums"]:
                    findings.append(Finding("PB003", "WIRE", f"{mname}.{oname}#{tag}", f"Deleted field tag {tag} ('{oname}') is not marked 'reserved'."))
                if oname not in nm["reserved_names"]:
                    findings.append(Finding("PB004", "WIRE_JSON", f"{mname}.{oname}#{tag}", f"Deleted field name '{oname}' is not marked 'reserved' (ProtoJSON collision risk)."))
                continue
            nlabel, ntype, nname = nm["fields"][tag]
            if otype != ntype:
                og = WIRE_GROUP.get(otype, otype)
                ng = WIRE_GROUP.get(ntype, ntype)
                if og != ng:
                    findings.append(Finding("PB005", "WIRE", f"{mname}#{tag}", f"Wire-incompatible type change on tag {tag}: {otype} ({og}) -> {ntype} ({ng})."))
            if olabel != nlabel and ("repeated" in (olabel, nlabel)):
                findings.append(Finding("PB006", "WIRE", f"{mname}#{tag}", f"Label changed between singular and repeated on tag {tag} ({olabel} -> {nlabel})."))
            if oname != nname:
                findings.append(Finding("PB007", "WIRE_JSON", f"{mname}#{tag}", f"Field renamed '{oname}' -> '{nname}' on tag {tag} (breaks ProtoJSON wire format)."))

    for ename, ovals in old["enums"].items():
        if ename not in new["enums"]:
            findings.append(Finding("PB008", "WIRE", ename, f"Enum '{ename}' was deleted."))
            continue
        nvals = new["enums"][ename]
        for num, name in ovals.items():
            if num not in nvals:
                findings.append(Finding("PB009", "WIRE", f"{ename}.{name}", f"Enum value {name}={num} was deleted."))
            elif num == 0 and nvals[0] != name:
                findings.append(Finding("PB010", "WIRE_JSON", f"{ename}", f"Enum zero value renamed '{name}' -> '{nvals[0]}'."))

    return findings


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Protobuf wire-compatibility auditor")
    ap.add_argument("old_proto")
    ap.add_argument("new_proto")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    with open(args.old_proto, encoding="utf-8") as f1, open(args.new_proto, encoding="utf-8") as f2:
        findings = diff_protos(f1.read(), f2.read())
    if args.json:
        print(json.dumps([asdict(x) for x in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.category}] {f.rule_id} {f.path}: {f.message}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
