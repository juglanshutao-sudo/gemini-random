#!/usr/bin/env python3
"""Offline GraphQL SDL Schema Breaking-Change & Deprecation Diff Auditor CLI (V3)."""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List


def strip_gql_comments(text: str) -> str:
    text = re.sub(r'"""[\s\S]*?"""', '', text)
    lines = []
    for line in text.splitlines():
        in_str = False
        out = []
        i = 0
        while i < len(line):
            ch = line[i]
            if ch == '"':
                bs = 0
                j = i - 1
                while j >= 0 and line[j] == '\\':
                    bs += 1
                    j -= 1
                if bs % 2 == 0:
                    in_str = not in_str
            if ch == '#' and not in_str:
                break
            out.append(ch)
            i += 1
        lines.append("".join(out))
    return "\n".join(lines)


def parse_graphql_sdl(text: str) -> Dict[str, Dict]:
    clean = strip_gql_comments(text)
    schema: Dict[str, Dict] = {}

    for m in re.finditer(r"\b(?:extend\s+)?scalar\s+([A-Za-z_][A-Za-z0-9_]*)", clean):
        schema.setdefault(m.group(1), {"kind": "scalar"})

    for m in re.finditer(r"\b(?:extend\s+)?union\s+([A-Za-z_][A-Za-z0-9_]*)\s*=\s*([^\n{}]+)", clean):
        name = m.group(1)
        members = [x.strip() for x in m.group(2).split("|") if x.strip()]
        if name in schema and schema[name]["kind"] == "union":
            for mb in members:
                if mb not in schema[name]["members"]:
                    schema[name]["members"].append(mb)
        else:
            schema[name] = {"kind": "union", "members": members}

    pat = re.compile(r"\b(extend\s+)?(type|input|interface|enum)\s+([A-Za-z_][A-Za-z0-9_]*)[^{]*\{([^}]*)\}", re.S)
    for m in pat.finditer(clean):
        is_ext, kind, name, body = bool(m.group(1)), m.group(2), m.group(3), m.group(4)
        if kind == "enum":
            clean_body = re.sub(r"@[A-Za-z_][A-Za-z0-9_]*(?:\s*\([^)]*\))?", "", body)
            vals = re.findall(r"\b([A-Za-z_][A-Za-z0-9_]*)\b", clean_body)
            if is_ext and name in schema and schema[name]["kind"] == "enum":
                for v in vals:
                    if v not in schema[name]["values"]:
                        schema[name]["values"].append(v)
            else:
                schema[name] = {"kind": "enum", "values": vals}
        else:
            fields: Dict[str, Dict] = {}
            fpat = re.compile(
                r"([A-Za-z_][A-Za-z0-9_]*)\s*(?:\(([^)]*)\))?\s*:\s*([A-Za-z0-9_\[\]!]+)((?:\s*@[A-Za-z_][A-Za-z0-9_]*(?:\s*\([^)]*\))?)*)"
            )
            for fm in fpat.finditer(body):
                fname, args_str, ftype, rest = fm.group(1), fm.group(2) or "", fm.group(3), fm.group(4) or ""
                args: Dict[str, str] = {}
                if args_str.strip():
                    for a in args_str.split(","):
                        am = re.match(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*:\s*([A-Za-z0-9_\[\]!]+)", a)
                        if am:
                            args[am.group(1)] = am.group(2)
                deprecated = "@deprecated" in rest
                has_reason = bool(re.search(r"@deprecated\s*\(\s*reason\s*:", rest))
                fields[fname] = {"type": ftype, "args": args, "deprecated": deprecated, "has_reason": has_reason}
            if is_ext and name in schema and schema[name]["kind"] == kind:
                schema[name]["fields"].update(fields)
            else:
                schema[name] = {"kind": kind, "fields": fields}
    return schema


def diff_schemas(old_sdl: str, new_sdl: str) -> List[Dict]:
    old = parse_graphql_sdl(old_sdl)
    new = parse_graphql_sdl(new_sdl)
    findings: List[Dict] = []

    for tname, old_t in old.items():
        if tname not in new:
            findings.append({"rule": "GQL001", "severity": "CRITICAL", "target": tname, "message": f"Breaking: {old_t['kind']} '{tname}' was removed."})
            continue
        new_t = new[tname]
        if old_t["kind"] != new_t["kind"]:
            findings.append({"rule": "GQL002", "severity": "CRITICAL", "target": tname, "message": f"Breaking: '{tname}' changed kind from {old_t['kind']} to {new_t['kind']}."})
            continue
        if old_t["kind"] == "scalar":
            continue
        if old_t["kind"] == "union":
            for mb in old_t["members"]:
                if mb not in new_t["members"]:
                    findings.append({"rule": "GQL009", "severity": "CRITICAL", "target": f"{tname}.{mb}", "message": f"Breaking: union member '{mb}' removed from '{tname}'."})
            continue
        if old_t["kind"] == "enum":
            for v in old_t["values"]:
                if v not in new_t["values"]:
                    findings.append({"rule": "GQL003", "severity": "CRITICAL", "target": f"{tname}.{v}", "message": f"Breaking: enum value '{v}' removed from '{tname}'."})
            continue

        is_input = old_t["kind"] == "input"
        for fname, ofld in old_t["fields"].items():
            if fname not in new_t["fields"]:
                findings.append({"rule": "GQL004", "severity": "CRITICAL", "target": f"{tname}.{fname}", "message": f"Breaking: field '{tname}.{fname}' was removed."})
                continue
            nfld = new_t["fields"][fname]
            ot, nt = ofld["type"], nfld["type"]
            if ot != nt:
                if (not is_input and ot.endswith("!") and nt == ot[:-1]) or (is_input and not ot.endswith("!") and nt == ot + "!"):
                    findings.append({"rule": "GQL005", "severity": "CRITICAL", "target": f"{tname}.{fname}", "message": f"Breaking nullability change on {old_t['kind']} '{tname}.{fname}': {ot} -> {nt}."})
                elif ot.rstrip("!") != nt.rstrip("!"):
                    findings.append({"rule": "GQL005", "severity": "CRITICAL", "target": f"{tname}.{fname}", "message": f"Breaking type change on '{tname}.{fname}': {ot} -> {nt}."})

            for aname, atype in ofld["args"].items():
                if aname not in nfld["args"]:
                    findings.append({"rule": "GQL006", "severity": "CRITICAL", "target": f"{tname}.{fname}({aname})", "message": f"Breaking: argument '{aname}' removed from '{tname}.{fname}'."})
                elif nfld["args"][aname] != atype:
                    findings.append({"rule": "GQL006", "severity": "CRITICAL", "target": f"{tname}.{fname}({aname})", "message": f"Breaking: argument '{aname}' type changed {atype} -> {nfld['args'][aname]}."})
            for aname, atype in nfld["args"].items():
                if aname not in ofld["args"] and atype.endswith("!"):
                    findings.append({"rule": "GQL007", "severity": "CRITICAL", "target": f"{tname}.{fname}({aname})", "message": f"Breaking: new required (non-null) argument '{aname}: {atype}' added to '{tname}.{fname}'."})

        if is_input:
            for fname, nfld in new_t["fields"].items():
                if fname not in old_t["fields"] and nfld["type"].endswith("!"):
                    findings.append({"rule": "GQL007", "severity": "CRITICAL", "target": f"{tname}.{fname}", "message": f"Breaking: new required input field '{tname}.{fname}: {nfld['type']}' added."})

    for tname, new_t in new.items():
        if new_t["kind"] in ("type", "input", "interface"):
            for fname, nfld in new_t["fields"].items():
                if nfld["deprecated"] and not nfld["has_reason"]:
                    findings.append({"rule": "GQL008", "severity": "LOW", "target": f"{tname}.{fname}", "message": f"Field '{tname}.{fname}' uses @deprecated without an explicit reason."})

    return findings


def run_self_tests() -> int:
    old_sdl = """
scalar DateTime
union SearchResult = User | Post
enum Role { ADMIN USER GUEST }
input CreateUserInput { email: String! bio: String }
type User {
  id: ID!
  name: String!
  posts(limit: Int): [String!]!
}
extend type User {
  avatarUrl: String
}
"""
    new_bad = """
union SearchResult = User
enum Role { ADMIN USER }
input CreateUserInput { email: String! bio: String! orgId: ID! }
type User {
  id: ID
  posts(limit: Int, filter: String!): [String!]! @deprecated
}
"""
    f1 = diff_schemas(old_sdl, new_bad)
    rules = {x["rule"] for x in f1}
    assert {"GQL001", "GQL003", "GQL004", "GQL005", "GQL007", "GQL008", "GQL009"}.issubset(rules), f"Missing: {rules}"

    new_safe = """
scalar DateTime
union SearchResult = User | Post | Comment
enum Role { ADMIN USER GUEST MODERATOR }
input CreateUserInput { email: String! bio: String nickname: String }
type User {
  id: ID!
  name: String! @deprecated(reason: "Use displayName")
  displayName: String
  posts(limit: Int, cursor: String): [String!]!
}
extend type User {
  avatarUrl: String
  theme: String
}
"""
    f2 = diff_schemas(old_sdl, new_safe)
    assert f2 == [], f"Expected 0 breaking changes, got {f2}"
    print("gql_diff self-test: 2/2 PASS (incl. extend type & union/scalar)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline GraphQL SDL breaking-change diff CLI.")
    ap.add_argument("--old", help="Previous schema.graphql")
    ap.add_argument("--new", help="Candidate schema.graphql")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_tests()
    if not args.old or not args.new:
        ap.error("Provide --old and --new schema paths or --self-test")
    findings = diff_schemas(Path(args.old).read_text(encoding="utf-8"), Path(args.new).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']} {f['target']}: {f['message']}")
        if not findings:
            print("OK: No breaking GraphQL schema changes detected.")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
