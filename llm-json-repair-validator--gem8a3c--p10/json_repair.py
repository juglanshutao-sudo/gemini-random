#!/usr/bin/env python3
"""Offline LLM JSON Output Repair & Lightweight Schema Validator CLI (Batch 5 P10 - Category D)
String-aware scanner that extracts JSON from markdown fences or prose, repairs trailing commas,
Python literals (True/False/None), single-quoted strings/keys, unquoted keys, and truncated
delimiters WITHOUT corrupting content inside double-quoted strings, then validates against a
lightweight JSON Schema subset.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple


def _extract_candidate(raw: str) -> str:
    m = re.search(r"```(?:json)?\s*([\s\S]*?)```", raw, re.I)
    if m:
        return m.group(1).strip()
    # Prefer the first '{' or '[' that is followed by plausible JSON structure (not prose like '[note]')
    for i, ch in enumerate(raw):
        if ch == "{":
            return raw[i:].strip()
        if ch == "[":
            nxt = raw[i + 1:].lstrip()
            if nxt.startswith(("{", "[", '"', "'", "-", "0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "true", "false", "null", "True", "False", "None", "]")):
                return raw[i:].strip()
    return raw.strip()


def _tokenize_and_repair(text: str) -> Tuple[str, List[str]]:
    """String-aware lexical repair: preserves double-quoted strings verbatim while repairing
    comments, Python literals, single-quoted strings, and unquoted object keys outside strings.
    """
    repairs: List[str] = []
    out: List[str] = []
    n = len(text)
    i = 0

    def add_repair(tag: str) -> None:
        if tag not in repairs:
            repairs.append(tag)

    while i < n:
        ch = text[i]
        # 1. Preserve double-quoted strings verbatim
        if ch == '"':
            j = i + 1
            esc = False
            while j < n:
                c = text[j]
                if esc:
                    esc = False
                elif c == "\\":
                    esc = True
                elif c == '"':
                    j += 1
                    break
                j += 1
            out.append(text[i:j])
            i = j
            continue

        # 2. Convert single-quoted strings to double-quoted strings
        if ch == "'":
            j = i + 1
            buf = ['"']
            esc = False
            while j < n:
                c = text[j]
                if esc:
                    buf.append(c if c != "'" else "'")
                    esc = False
                elif c == "\\":
                    esc = True
                elif c == "'":
                    j += 1
                    break
                elif c == '"':
                    buf.append('\\"')
                else:
                    buf.append(c)
                j += 1
            buf.append('"')
            out.append("".join(buf))
            add_repair("converted_single_quotes")
            i = j
            continue

        # 3. Strip // line comments outside strings
        if ch == "/" and i + 1 < n and text[i + 1] == "/":
            j = text.find("\n", i)
            i = n if j == -1 else j
            add_repair("removed_line_comments")
            continue

        # 4. Bare identifiers outside strings: Python literals or unquoted keys
        if ch.isalpha() or ch == "_":
            j = i + 1
            while j < n and (text[j].isalnum() or text[j] in "_-"):
                j += 1
            word = text[i:j]
            # Look ahead skipping whitespace to see if it's an object key (followed by ':')
            k = j
            while k < n and text[k] in " \t\r\n":
                k += 1
            if k < n and text[k] == ":":
                out.append(f'"{word}"')
                add_repair("quoted_unquoted_keys")
            elif word == "True":
                out.append("true")
                add_repair("replaced_python_literals")
            elif word == "False":
                out.append("false")
                add_repair("replaced_python_literals")
            elif word == "None":
                out.append("null")
                add_repair("replaced_python_literals")
            else:
                out.append(word)
            i = j
            continue

        out.append(ch)
        i += 1

    # 5. String-aware trailing comma removal & truncation closing
    s = "".join(out)
    cleaned: List[str] = []
    stack: List[str] = []
    in_str = False
    esc = False
    m = len(s)
    idx = 0
    while idx < m:
        c = s[idx]
        if in_str:
            cleaned.append(c)
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
        else:
            if c == '"':
                in_str = True
                cleaned.append(c)
            elif c == ",":
                # Look ahead past whitespace for } or ] or EOF
                k = idx + 1
                while k < m and s[k] in " \t\r\n":
                    k += 1
                if k == m or s[k] in "}]":
                    add_repair("removed_trailing_commas")
                else:
                    cleaned.append(c)
            elif c in "{[":
                stack.append("}" if c == "{" else "]")
                cleaned.append(c)
            elif c in "}]":
                if stack and stack[-1] == c:
                    stack.pop()
                cleaned.append(c)
            else:
                cleaned.append(c)
        idx += 1

    if in_str:
        cleaned.append('"')
        add_repair("closed_truncated_delimiters")
    if stack:
        cleaned.extend(reversed(stack))
        add_repair("closed_truncated_delimiters")

    return "".join(cleaned), repairs


def repair_json(raw: str) -> Dict[str, Any]:
    repairs: List[str] = []
    text = _extract_candidate(raw)
    if text != raw.strip():
        repairs.append("extracted_from_fence_or_prose")

    try:
        parsed = json.loads(text)
        return {"ok": True, "repairs": repairs, "data": parsed}
    except json.JSONDecodeError:
        pass

    fixed, lex_repairs = _tokenize_and_repair(text)
    repairs.extend(lex_repairs)

    try:
        dec = json.JSONDecoder()
        stripped = fixed.lstrip()
        parsed, end = dec.raw_decode(stripped)
        if end < len(stripped):
            repairs.append("trimmed_trailing_text")
        return {"ok": True, "repairs": repairs, "data": parsed}
    except json.JSONDecodeError as exc:
        return {"ok": False, "repairs": repairs, "error": str(exc)}


def _enum_contains(enum_vals: List[Any], value: Any) -> bool:
    for ev in enum_vals:
        if type(ev) is bool or type(value) is bool:
            if type(ev) is type(value) and ev == value:
                return True
        elif ev == value:
            return True
    return False


def validate_schema(data: Any, schema: Dict[str, Any], path: str = "$") -> List[str]:
    errs: List[str] = []
    expected_type = schema.get("type")
    type_map = {
        "object": dict,
        "array": list,
        "string": str,
        "number": (int, float),
        "integer": int,
        "boolean": bool,
        "null": type(None),
    }
    if expected_type in type_map:
        py_t = type_map[expected_type]
        if expected_type in ("number", "integer") and isinstance(data, bool):
            errs.append(f"{path}: expected {expected_type}, got boolean")
            return errs
        if not isinstance(data, py_t):
            errs.append(f"{path}: expected {expected_type}, got {type(data).__name__}")
            return errs
    if isinstance(data, dict):
        for req in schema.get("required", []):
            if req not in data:
                errs.append(f"{path}: missing required key '{req}'")
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for k in data:
                if k not in props:
                    errs.append(f"{path}: unexpected additional property '{k}'")
        for k, sub in props.items():
            if k in data:
                errs.extend(validate_schema(data[k], sub, f"{path}.{k}"))
    elif isinstance(data, list) and "items" in schema:
        for i, item in enumerate(data):
            errs.extend(validate_schema(item, schema["items"], f"{path}[{i}]"))
    if "enum" in schema and not _enum_contains(schema["enum"], data):
        errs.append(f"{path}: value {data!r} not in enum {schema['enum']}")
    return errs


def main(argv: List[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Offline LLM JSON Repair & Schema Validator")
    p.add_argument("input_file")
    p.add_argument("--schema", default=None, help="Optional JSON schema file")
    args = p.parse_args(argv)
    rep = repair_json(Path(args.input_file).read_text(encoding="utf-8"))
    if rep["ok"] and args.schema:
        schema = json.loads(Path(args.schema).read_text(encoding="utf-8"))
        rep["schema_errors"] = validate_schema(rep["data"], schema)
        rep["valid"] = len(rep["schema_errors"]) == 0
    print(json.dumps(rep, indent=2, ensure_ascii=False))
    return 0 if (rep["ok"] and rep.get("valid", True)) else 2


if __name__ == "__main__":
    raise SystemExit(main())
