"""GraphQL SDL breaking-change and dangerous-change auditor CLI."""
from __future__ import annotations
import argparse
import json
import re
import sys
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Tuple


@dataclass
class Finding:
    rule_id: str
    severity: str  # BREAKING | DANGEROUS | INFO
    path: str
    message: str


def _strip_comments(sdl: str) -> str:
    # Remove single-line # comments outside strings
    out = []
    for line in sdl.splitlines():
        in_str = False
        buf = []
        i = 0
        while i < len(line):
            ch = line[i]
            if ch == '"' and (i == 0 or line[i - 1] != '\\'):
                in_str = not in_str
            if ch == '#' and not in_str:
                break
            buf.append(ch)
            i += 1
        out.append("".join(buf))
    return "\n".join(out)


def _parse_args(arg_str: str) -> Dict[str, Tuple[str, Optional[str]]]:
    args: Dict[str, Tuple[str, Optional[str]]] = {}
    if not arg_str or not arg_str.strip():
        return args
    for part in re.split(r",|\n", arg_str):
        part = part.strip()
        if not part or ":" not in part:
            continue
        name, rest = part.split(":", 1)
        name = name.strip()
        rest = re.sub(r"@\w+(?:\([^)]*\))?", "", rest).strip()
        default = None
        if "=" in rest:
            t_part, d_part = rest.split("=", 1)
            t_str = t_part.strip()
            default = d_part.strip()
        else:
            t_str = rest.strip()
        args[name] = (t_str, default)
    return args


def parse_sdl(sdl: str) -> Dict[str, dict]:
    """Parse GraphQL SDL types, inputs, interfaces, and enums."""
    clean = _strip_comments(sdl)
    # Strip block string descriptions """..."""
    clean = re.sub(r'"""[\s\S]*?"""', "", clean)
    schema: Dict[str, dict] = {}
    pat = re.compile(r"\b(type|input|interface|enum)\s+(\w+)(?:[^{]*)\{([^}]*)\}", re.M)
    for m in pat.finditer(clean):
        kind, name, body = m.group(1), m.group(2), m.group(3)
        if kind == "enum":
            clean_body = re.sub(r"@\w+(?:\([^)]*\))?", "", body)
            vals = [tok for tok in re.split(r"[\s,]+", clean_body.strip()) if tok and re.match(r"^[A-Za-z_]\w*$", tok)]
            schema[name] = {"kind": "enum", "values": vals}
        else:
            fields: Dict[str, dict] = {}
            # Split on newlines or commas outside parentheses
            entries, buf, depth = [], [], 0
            for ch in body:
                if ch == "(":
                    depth += 1
                elif ch == ")":
                    depth = max(0, depth - 1)
                if (ch == "\n" or (ch == "," and depth == 0)):
                    seg = "".join(buf).strip()
                    if seg:
                        entries.append(seg)
                    buf = []
                else:
                    buf.append(ch)
            if "".join(buf).strip():
                entries.append("".join(buf).strip())
            for ln in entries:
                fm = re.match(r"^(\w+)(?:\(([^)]*)\))?\s*:\s*([^\s@=,]+)(?:\s*=\s*([^@\n,]+))?", ln)
                if fm:
                    fname = fm.group(1)
                    fargs = _parse_args(fm.group(2) or "")
                    ftype = fm.group(3).strip()
                    fdef = fm.group(4).strip() if fm.group(4) else None
                    fields[fname] = {"type": ftype, "args": fargs, "default": fdef}
            schema[name] = {"kind": kind, "fields": fields}
    return schema


def _is_non_null(t: str) -> bool:
    return t.endswith("!")


def _base_type(t: str) -> str:
    return t.rstrip("!")


def diff_schemas(old_sdl: str, new_sdl: str) -> List[Finding]:
    old = parse_sdl(old_sdl)
    new = parse_sdl(new_sdl)
    findings: List[Finding] = []

    for tname, old_def in old.items():
        if tname not in new:
            findings.append(Finding("GQL001", "BREAKING", tname, f"Type '{tname}' was removed."))
            continue
        new_def = new[tname]
        if old_def["kind"] != new_def["kind"]:
            findings.append(Finding("GQL002", "BREAKING", tname, f"Type '{tname}' changed kind {old_def['kind']} -> {new_def['kind']}."))
            continue

        if old_def["kind"] == "enum":
            old_vals, new_vals = set(old_def["values"]), set(new_def["values"])
            for v in sorted(old_vals - new_vals):
                findings.append(Finding("GQL003", "BREAKING", f"{tname}.{v}", f"Enum value '{v}' removed from '{tname}'."))
            for v in sorted(new_vals - old_vals):
                findings.append(Finding("GQL101", "DANGEROUS", f"{tname}.{v}", f"Enum value '{v}' added to '{tname}' (may break exhaustive client switches)."))
            continue

        old_fields = old_def["fields"]
        new_fields = new_def["fields"]
        is_input = old_def["kind"] == "input"

        for fname, of in old_fields.items():
            if fname not in new_fields:
                findings.append(Finding("GQL004", "BREAKING", f"{tname}.{fname}", f"Field '{fname}' removed from {old_def['kind']} '{tname}'."))
                continue
            nf = new_fields[fname]
            # Evaluate type compatibility and default-value changes INDEPENDENTLY (addresses graphql-js#5156)
            if of["type"] != nf["type"]:
                if _base_type(of["type"]) != _base_type(nf["type"]):
                    findings.append(Finding("GQL005", "BREAKING", f"{tname}.{fname}", f"Field type changed {of['type']} -> {nf['type']}."))
                elif is_input and (not _is_non_null(of["type"])) and _is_non_null(nf["type"]) and nf["default"] is None:
                    findings.append(Finding("GQL006", "BREAKING", f"{tname}.{fname}", f"Input field '{fname}' tightened to non-null {nf['type']} without default."))
                elif (not is_input) and _is_non_null(of["type"]) and (not _is_non_null(nf["type"])):
                    findings.append(Finding("GQL007", "BREAKING", f"{tname}.{fname}", f"Output field '{fname}' became nullable ({of['type']} -> {nf['type']})."))
            if is_input and of["default"] != nf["default"]:
                findings.append(Finding("GQL102", "DANGEROUS", f"{tname}.{fname}", f"Input field default changed {of['default']} -> {nf['default']}."))

            # Arguments on output/interface fields
            if not is_input:
                for aname, (oat, oad) in of["args"].items():
                    if aname not in nf["args"]:
                        findings.append(Finding("GQL008", "BREAKING", f"{tname}.{fname}({aname})", f"Argument '{aname}' removed."))
                        continue
                    nat, nad = nf["args"][aname]
                    if oat != nat:
                        if _base_type(oat) != _base_type(nat) or ((not _is_non_null(oat)) and _is_non_null(nat) and nad is None):
                            findings.append(Finding("GQL009", "BREAKING", f"{tname}.{fname}({aname})", f"Argument '{aname}' type incompatibly changed {oat} -> {nat}."))
                    if oad != nad:
                        findings.append(Finding("GQL103", "DANGEROUS", f"{tname}.{fname}({aname})", f"Argument '{aname}' default changed {oad} -> {nad}."))
                for aname, (nat, nad) in nf["args"].items():
                    if aname not in of["args"] and _is_non_null(nat) and nad is None:
                        findings.append(Finding("GQL010", "BREAKING", f"{tname}.{fname}({aname})", f"New required argument '{aname}: {nat}' added without default."))

        # New required input fields
        if is_input:
            for fname, nf in new_fields.items():
                if fname not in old_fields and _is_non_null(nf["type"]) and nf["default"] is None:
                    findings.append(Finding("GQL011", "BREAKING", f"{tname}.{fname}", f"New required input field '{fname}: {nf['type']}' added without default."))

    return findings


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="GraphQL SDL breaking-change auditor")
    ap.add_argument("old_schema")
    ap.add_argument("new_schema")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    with open(args.old_schema, encoding="utf-8") as f1, open(args.new_schema, encoding="utf-8") as f2:
        findings = diff_schemas(f1.read(), f2.read())
    if args.json:
        print(json.dumps([asdict(x) for x in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} {f.path}: {f.message}")
    return 1 if any(f.severity == "BREAKING" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
