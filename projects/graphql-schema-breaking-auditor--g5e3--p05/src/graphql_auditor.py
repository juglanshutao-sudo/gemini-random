"""GraphQL SDL breaking-change & dangerous-change auditor (V2)."""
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


def _strip_descriptions_and_comments(sdl: str) -> str:
    """Single-pass lexer: removes block strings, string descriptions, and # comments safely."""
    out: List[str] = []
    i, n = 0, len(sdl)
    while i < n:
        if sdl.startswith('"""', i):
            i += 3
            while i < n and not sdl.startswith('"""', i):
                if sdl[i] == "\\" and i + 1 < n:
                    i += 2
                else:
                    i += 1
            i = min(n, i + 3)
            out.append(" ")
        elif sdl[i] == '"':
            # Keep inline string literals (e.g., default values) intact
            start = i
            i += 1
            while i < n and sdl[i] != '"':
                if sdl[i] == "\\" and i + 1 < n:
                    i += 2
                else:
                    i += 1
            i = min(n, i + 1)
            out.append(sdl[start:i])
        elif sdl[i] == "#":
            while i < n and sdl[i] != "\n":
                i += 1
        else:
            out.append(sdl[i])
            i += 1
    return "".join(out)


def _split_top_level(s: str, delims: str = ",\n") -> List[str]:
    parts, buf = [], []
    p_depth = b_depth = 0
    in_str = False
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == '"' and (i == 0 or s[i - 1] != "\\"):
            in_str = not in_str
        elif not in_str:
            if ch == "(":
                p_depth += 1
            elif ch == ")":
                p_depth = max(0, p_depth - 1)
            elif ch == "[":
                b_depth += 1
            elif ch == "]":
                b_depth = max(0, b_depth - 1)
            elif ch in delims and p_depth == 0 and b_depth == 0:
                seg = "".join(buf).strip()
                if seg:
                    parts.append(seg)
                buf = []
                i += 1
                continue
        buf.append(ch)
        i += 1
    if "".join(buf).strip():
        parts.append("".join(buf).strip())
    return parts


def _parse_args(arg_str: str) -> Dict[str, Tuple[str, Optional[str]]]:
    args: Dict[str, Tuple[str, Optional[str]]] = {}
    if not arg_str or not arg_str.strip():
        return args
    for part in _split_top_level(arg_str, ",\n"):
        if ":" not in part:
            continue
        name, rest = part.split(":", 1)
        name = name.strip()
        rest = re.sub(r"@\w+(?:\([^)]*\))?", "", rest).strip()
        if "=" in rest:
            t_part, d_part = rest.split("=", 1)
            args[name] = (t_part.strip(), d_part.strip())
        else:
            args[name] = (rest.strip(), None)
    return args


def _parse_type_ast(t: str):
    t = t.strip()
    if t.endswith("!"):
        return ("NonNull", _parse_type_ast(t[:-1]))
    if t.startswith("[") and t.endswith("]"):
        return ("List", _parse_type_ast(t[1:-1]))
    return ("Named", t)


def _is_output_compatible(old_t: str, new_t: str) -> bool:
    """Covariant output compatibility: NonNull(T) is a subtype of T."""
    o, n = _parse_type_ast(old_t), _parse_type_ast(new_t)
    if o == n:
        return True
    if n[0] == "NonNull" and o[0] != "NonNull":
        return _is_output_compatible_ast(o, n[1])
    return _is_output_compatible_ast(o, n)


def _is_output_compatible_ast(o, n) -> bool:
    if o == n:
        return True
    if n[0] == "NonNull" and o[0] != "NonNull":
        return _is_output_compatible_ast(o, n[1])
    if o[0] == "NonNull" and n[0] == "NonNull":
        return _is_output_compatible_ast(o[1], n[1])
    if o[0] == "List" and n[0] == "List":
        return _is_output_compatible_ast(o[1], n[1])
    return False


def _is_input_compatible_ast(o, n) -> bool:
    """Contravariant input compatibility: relaxing NonNull -> Nullable is safe."""
    if o == n:
        return True
    if o[0] == "NonNull" and n[0] != "NonNull":
        return _is_input_compatible_ast(o[1], n)
    if o[0] == "NonNull" and n[0] == "NonNull":
        return _is_input_compatible_ast(o[1], n[1])
    if o[0] == "List" and n[0] == "List":
        return _is_input_compatible_ast(o[1], n[1])
    return False


def parse_sdl(sdl: str) -> Dict[str, dict]:
    clean = _strip_descriptions_and_comments(sdl)
    schema: Dict[str, dict] = {}

    # Scalars & Unions
    for m in re.finditer(r"\bscalar\s+(\w+)", clean):
        schema.setdefault(m.group(1), {"kind": "scalar"})
    for m in re.finditer(r"\b(extend\s+)?union\s+(\w+)\s*=\s*([^\n{}]+)", clean):
        is_ext, name = bool(m.group(1)), m.group(2)
        members = [x.strip() for x in m.group(3).split("|") if x.strip()]
        if is_ext and name in schema:
            schema[name]["members"] = list(dict.fromkeys(schema[name]["members"] + members))
        else:
            schema[name] = {"kind": "union", "members": members}

    # Block definitions (type, input, interface, enum) with optional extend
    pat = re.compile(r"\b(extend\s+)?(type|input|interface|enum)\s+(\w+)([^{]*)\{([^}]*)\}", re.M)
    for m in pat.finditer(clean):
        is_ext, kind, name, header, body = bool(m.group(1)), m.group(2), m.group(3), m.group(4), m.group(5)
        if kind == "enum":
            clean_body = re.sub(r"@\w+(?:\([^)]*\))?", "", body)
            vals = [tok for tok in re.split(r"[\s,]+", clean_body.strip()) if tok and re.match(r"^[A-Za-z_]\w*$", tok)]
            if is_ext and name in schema:
                schema[name]["values"] = list(dict.fromkeys(schema[name]["values"] + vals))
            else:
                schema[name] = {"kind": "enum", "values": vals}
        else:
            fields: Dict[str, dict] = {}
            for ln in _split_top_level(body, ",\n"):
                fm = re.match(r"^(\w+)(?:\((.*)\))?\s*:\s*([^\s@=,]+)(?:\s*=\s*([^@\n,]+))?", ln)
                if fm:
                    fname = fm.group(1)
                    fargs = _parse_args(fm.group(2) or "")
                    ftype = fm.group(3).strip()
                    fdef = fm.group(4).strip() if fm.group(4) else None
                    fields[fname] = {"type": ftype, "args": fargs, "default": fdef}
            if is_ext and name in schema and "fields" in schema[name]:
                schema[name]["fields"].update(fields)
            else:
                schema[name] = {"kind": kind, "fields": fields}
    return schema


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

        if old_def["kind"] == "scalar":
            continue
        if old_def["kind"] == "union":
            for mem in sorted(set(old_def["members"]) - set(new_def["members"])):
                findings.append(Finding("GQL012", "BREAKING", f"{tname}.{mem}", f"Union member '{mem}' removed from '{tname}'."))
            continue
        if old_def["kind"] == "enum":
            old_vals, new_vals = set(old_def["values"]), set(new_def["values"])
            for v in sorted(old_vals - new_vals):
                findings.append(Finding("GQL003", "BREAKING", f"{tname}.{v}", f"Enum value '{v}' removed from '{tname}'."))
            for v in sorted(new_vals - old_vals):
                findings.append(Finding("GQL101", "DANGEROUS", f"{tname}.{v}", f"Enum value '{v}' added to '{tname}'."))
            continue

        old_fields, new_fields = old_def["fields"], new_def["fields"]
        is_input = old_def["kind"] == "input"

        for fname, of in old_fields.items():
            if fname not in new_fields:
                findings.append(Finding("GQL004", "BREAKING", f"{tname}.{fname}", f"Field '{fname}' removed from {old_def['kind']} '{tname}'."))
                continue
            nf = new_fields[fname]
            if of["type"] != nf["type"]:
                if is_input:
                    if not _is_input_compatible_ast(_parse_type_ast(of["type"]), _parse_type_ast(nf["type"])):
                        if not (nf["type"].endswith("!") and of["type"] == nf["type"][:-1] and nf["default"] is not None):
                            findings.append(Finding("GQL006", "BREAKING", f"{tname}.{fname}", f"Input field type incompatibly changed {of['type']} -> {nf['type']}."))
                else:
                    if not _is_output_compatible(of["type"], nf["type"]):
                        findings.append(Finding("GQL007", "BREAKING", f"{tname}.{fname}", f"Output field type incompatibly changed {of['type']} -> {nf['type']}."))
            if is_input and of["default"] != nf["default"]:
                findings.append(Finding("GQL102", "DANGEROUS", f"{tname}.{fname}", f"Input field default changed {of['default']} -> {nf['default']}."))

            if not is_input:
                for aname, (oat, oad) in of["args"].items():
                    if aname not in nf["args"]:
                        findings.append(Finding("GQL008", "BREAKING", f"{tname}.{fname}({aname})", f"Argument '{aname}' removed."))
                        continue
                    nat, nad = nf["args"][aname]
                    if oat != nat and not _is_input_compatible_ast(_parse_type_ast(oat), _parse_type_ast(nat)):
                        if not (nat.endswith("!") and oat == nat[:-1] and nad is not None):
                            findings.append(Finding("GQL009", "BREAKING", f"{tname}.{fname}({aname})", f"Argument '{aname}' type incompatibly changed {oat} -> {nat}."))
                    if oad != nad:
                        findings.append(Finding("GQL103", "DANGEROUS", f"{tname}.{fname}({aname})", f"Argument '{aname}' default changed {oad} -> {nad}."))
                for aname, (nat, nad) in nf["args"].items():
                    if aname not in of["args"] and nat.endswith("!") and nad is None:
                        findings.append(Finding("GQL010", "BREAKING", f"{tname}.{fname}({aname})", f"New required argument '{aname}: {nat}' added without default."))

        if is_input:
            for fname, nf in new_fields.items():
                if fname not in old_fields and nf["type"].endswith("!") and nf["default"] is None:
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
