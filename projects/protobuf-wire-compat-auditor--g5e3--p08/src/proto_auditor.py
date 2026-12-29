"""Protocol Buffers (.proto v2/v3) wire-format & source backward-compatibility auditor (V2)."""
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


MAX_FIELD_NUM = (1 << 29) - 1
WIRE_TYPE_COMPAT = {
    "int32": "i32_varint", "int64": "i64_varint",
    "uint32": "u32_varint", "uint64": "u64_varint",
    "bool": "bool_varint",
    "sint32": "zigzag32", "sint64": "zigzag64",
    "fixed32": "f32", "sfixed32": "sf32", "float": "flt",
    "fixed64": "f64", "sfixed64": "sf64", "double": "dbl",
    "string": "len_utf8", "bytes": "len_bytes",
}


def _strip_comments(text: str) -> str:
    """String-literal-aware C/C++ comment stripper."""
    out, i, n = [], 0, len(text)
    in_str = False
    while i < n:
        ch = text[i]
        if ch == '"' and (i == 0 or text[i - 1] != "\\"):
            in_str = not in_str
            out.append(ch)
            i += 1
        elif not in_str and text.startswith("//", i):
            while i < n and text[i] != "\n":
                i += 1
        elif not in_str and text.startswith("/*", i):
            end = text.find("*/", i + 2)
            i = n if end == -1 else end + 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _extract_block(text: str, open_idx: int) -> Tuple[str, int]:
    depth = 0
    for i in range(open_idx, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[open_idx + 1 : i], i + 1
    return text[open_idx + 1 :], len(text)


def _parse_block(body: str, prefix: str, messages: Dict[str, dict], enums: Dict[str, Dict[int, str]], cur_msg: Optional[str] = None):
    i, n = 0, len(body)
    stmt_buf: List[str] = []

    def flush_stmt(s: str):
        s = s.strip()
        if not s or not cur_msg:
            return
        msg = messages[cur_msg]
        rm = re.match(r"^reserved\s+(.+)$", s)
        if rm:
            for tok in rm.group(1).split(","):
                tok = tok.strip()
                if tok.startswith('"') and tok.endswith('"'):
                    msg["reserved_names"].add(tok.strip('"'))
                elif " to " in tok:
                    a, b = tok.split(" to ", 1)
                    a_s, b_s = a.strip(), b.strip()
                    if a_s.isdigit():
                        hi = MAX_FIELD_NUM if b_s == "max" else (int(b_s) if b_s.isdigit() else int(a_s))
                        msg["reserved_ranges"].append((int(a_s), hi))
                elif tok.isdigit():
                    v = int(tok)
                    msg["reserved_ranges"].append((v, v))
            return
        fm = re.match(r"^(?:(optional|required|repeated)\s+)?(map<[^>]+>|[\w.]+)\s+(\w+)\s*=\s*(\d+)", s)
        if fm:
            msg["fields"][int(fm.group(4))] = (fm.group(1) or "singular", fm.group(2), fm.group(3))

    while i < n:
        m = re.match(r"\s*(message|enum|oneof)\s+(\w+)\s*\{", body[i:])
        if m:
            flush_stmt("".join(stmt_buf))
            stmt_buf = []
            kind, name = m.group(1), m.group(2)
            inner, nxt = _extract_block(body, i + m.end() - 1)
            fqn = f"{prefix}.{name}" if prefix else name
            if kind == "message":
                messages[fqn] = {"fields": {}, "reserved_ranges": [], "reserved_names": set()}
                _parse_block(inner, fqn, messages, enums, cur_msg=fqn)
            elif kind == "oneof":
                _parse_block(inner, prefix, messages, enums, cur_msg=cur_msg)
            elif kind == "enum":
                vals: Dict[int, str] = {}
                for part in inner.split(";"):
                    em = re.match(r"^\s*(\w+)\s*=\s*(-?\d+)", part.strip())
                    if em:
                        vals[int(em.group(2))] = em.group(1)
                enums[fqn] = vals
            i = nxt
        elif body[i] == ";":
            flush_stmt("".join(stmt_buf))
            stmt_buf = []
            i += 1
        else:
            stmt_buf.append(body[i])
            i += 1
    flush_stmt("".join(stmt_buf))


def _is_tag_reserved(tag: int, ranges: List[Tuple[int, int]]) -> bool:
    return any(lo <= tag <= hi for lo, hi in ranges)


def parse_proto(text: str) -> dict:
    clean = _strip_comments(text)
    pkg_m = re.search(r"\bpackage\s+([\w.]+)\s*;", clean)
    pkg = pkg_m.group(1) if pkg_m else ""
    messages: Dict[str, dict] = {}
    enums: Dict[str, Dict[int, str]] = {}
    _parse_block(clean, "", messages, enums, cur_msg=None)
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
                if not _is_tag_reserved(tag, nm["reserved_ranges"]):
                    findings.append(Finding("PB003", "WIRE", f"{mname}.{oname}#{tag}", f"Deleted field tag {tag} ('{oname}') is not marked 'reserved'."))
                if oname not in nm["reserved_names"]:
                    findings.append(Finding("PB004", "WIRE_JSON", f"{mname}.{oname}#{tag}", f"Deleted field name '{oname}' is not marked 'reserved'."))
                continue
            nlabel, ntype, nname = nm["fields"][tag]
            if otype != ntype:
                if WIRE_TYPE_COMPAT.get(otype, otype) != WIRE_TYPE_COMPAT.get(ntype, ntype):
                    findings.append(Finding("PB005", "WIRE", f"{mname}#{tag}", f"Incompatible field type change on tag {tag}: {otype} -> {ntype}."))
            if olabel != nlabel and ("repeated" in (olabel, nlabel)):
                findings.append(Finding("PB006", "WIRE", f"{mname}#{tag}", f"Label changed between singular and repeated on tag {tag}."))
            if oname != nname:
                findings.append(Finding("PB007", "WIRE_JSON", f"{mname}#{tag}", f"Field renamed '{oname}' -> '{nname}' on tag {tag}."))

    for ename, ovals in old["enums"].items():
        if ename not in new["enums"]:
            findings.append(Finding("PB008", "WIRE", ename, f"Enum '{ename}' was deleted."))
            continue
        nvals = new["enums"][ename]
        for num, name in ovals.items():
            if num not in nvals:
                findings.append(Finding("PB009", "WIRE", f"{ename}.{name}", f"Enum value {name}={num} was deleted."))
            elif nvals[num] != name:
                findings.append(Finding("PB010", "WIRE_JSON", f"{ename}#{num}", f"Enum value {num} renamed '{name}' -> '{nvals[num]}' (breaks ProtoJSON)."))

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
