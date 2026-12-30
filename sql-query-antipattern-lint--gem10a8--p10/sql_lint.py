#!/usr/bin/env python3
"""Offline SQL Query Performance & Injection Anti-Pattern Linter CLI (V3)."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


def _tokenize_and_split_sql(sql: str) -> list[tuple[str, str]]:
    """Lex SQL respecting single/double quotes; return [(raw_stmt, masked_stmt), ...].

    Comments (-- and /* ... */) outside quotes are stripped, and string literals are replaced
    with '' in masked_stmt so regex checks never trigger on or get fooled by string contents.
    """
    stmts: list[tuple[str, str]] = []
    raw_buf: list[str] = []
    mask_buf: list[str] = []
    n = len(sql)
    i = 0
    while i < n:
        ch = sql[i]
        nxt = sql[i + 1] if i + 1 < n else ""
        # Line comment
        if ch == "-" and nxt == "-":
            i += 2
            while i < n and sql[i] != "\n":
                i += 1
            raw_buf.append(" ")
            mask_buf.append(" ")
            continue
        # Block comment
        if ch == "/" and nxt == "*":
            i += 2
            while i + 1 < n and not (sql[i] == "*" and sql[i + 1] == "/"):
                i += 1
            i += 2
            raw_buf.append(" ")
            mask_buf.append(" ")
            continue
        # Single-quoted string literal
        if ch == "'":
            j = i + 1
            while j < n:
                if sql[j] == "'":
                    if j + 1 < n and sql[j + 1] == "'":
                        j += 2
                        continue
                    j += 1
                    break
                j += 1
            lit = sql[i:j]
            raw_buf.append(lit)
            mask_buf.append("''")
            i = j
            continue
        # Double-quoted identifier
        if ch == '"':
            j = i + 1
            while j < n:
                if sql[j] == '"':
                    if j + 1 < n and sql[j + 1] == '"':
                        j += 2
                        continue
                    j += 1
                    break
                j += 1
            ident = sql[i:j]
            raw_buf.append(ident)
            mask_buf.append(ident)
            i = j
            continue
        # Statement separator
        if ch == ";":
            r = "".join(raw_buf).strip()
            m = "".join(mask_buf).strip()
            if r:
                stmts.append((r, m))
            raw_buf.clear()
            mask_buf.clear()
            i += 1
            continue
        raw_buf.append(ch)
        mask_buf.append(ch)
        i += 1
    r = "".join(raw_buf).strip()
    m = "".join(mask_buf).strip()
    if r:
        stmts.append((r, m))
    return stmts


def lint_sql(sql: str) -> list[dict]:
    findings: list[dict] = []
    for idx, (raw, masked) in enumerate(_tokenize_and_split_sql(sql), 1):
        low = masked.lower()
        # SQL001: SELECT * or SELECT tbl.*
        if re.search(r"\bselect\s+(?:distinct\s+)?(?:\w+\.)?\*(?!\w)", low):
            findings.append({"rule": "SQL001", "severity": "MEDIUM", "stmt": idx, "msg": "SELECT * (or alias.*) fetches unnecessary columns and breaks covering indexes."})
        # SQL002: UPDATE / DELETE without WHERE (including CTE-prefixed WITH ... DELETE/UPDATE)
        if re.search(r"(?:^|\)\s*)(delete\s+from|update\s+\w+)", low) and not re.search(r"\bwhere\b", low):
            findings.append({"rule": "SQL002", "severity": "CRITICAL", "stmt": idx, "msg": "DELETE/UPDATE without WHERE clause modifies entire table."})
        # SQL003: Leading wildcard LIKE '%...' (checked on raw literal)
        if re.search(r"\blike\s+'%", raw, re.I):
            findings.append({"rule": "SQL003", "severity": "HIGH", "stmt": idx, "msg": "Leading wildcard LIKE '%...' disables B-Tree index lookup (full table scan)."})
        # SQL004: Non-SARGable function wrapped around indexed column in WHERE
        if re.search(r"\bwhere\b[^;]*\b(year|month|day|lower|upper|date|coalesce|substring)\s*\(\s*\w+\s*\)\s*=", low):
            findings.append({"rule": "SQL004", "severity": "HIGH", "stmt": idx, "msg": "Non-SARGable function wrapped around column in WHERE predicate prevents index use."})
        # SQL005: Unbounded ORDER BY without LIMIT/FETCH
        if re.search(r"\border\s+by\b", low) and not re.search(r"\b(limit|fetch\s+first|top)\b", low):
            findings.append({"rule": "SQL005", "severity": "LOW", "stmt": idx, "msg": "ORDER BY without LIMIT/FETCH may trigger full-result filesort."})
        # SQL006: Unsafe string interpolation / concatenation anywhere in SQL (without false-positiving safe %s placeholders)
        if re.search(r"(\+\s*['\"]|['\"]\s*\+|\bf['\"][^'\"]*\{|\{\s*\w+\s*\}|'\s*\|\|\s*\w|\w\s*\|\|\s*')", raw):
            findings.append({"rule": "SQL006", "severity": "CRITICAL", "stmt": idx, "msg": "Potential SQL injection via string concatenation/interpolation; use parameterized queries."})
    return findings


def self_test() -> int:
    bad = """
    SELECT u.* FROM users u WHERE LOWER(email) = 'a@b.com' AND name LIKE '%alice' ORDER BY created_at;
    WITH cte AS (SELECT 1) DELETE FROM sessions;
    SELECT id FROM users ORDER BY f'{col}';
    """
    good = """
    SELECT id, email FROM users WHERE email = %s AND role = 'admin' AND note = '-- safe; not split' ORDER BY created_at DESC LIMIT 20;
    DELETE FROM sessions WHERE expires_at < NOW();
    """
    r_bad = {f["rule"] for f in lint_sql(bad)}
    r_good = lint_sql(good)
    assert {"SQL001", "SQL002", "SQL003", "SQL004", "SQL005", "SQL006"}.issubset(r_bad), f"Missing rules: {r_bad}"
    assert len(r_good) == 0, f"Unexpected findings on clean parameterized/quoted SQL: {r_good}"
    print("sql_lint self-test: 2/2 PASS (quote-aware lexer, safe %s non-FP, CTE DELETE)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline SQL Query Anti-Pattern Linter")
    ap.add_argument("sql_file", nargs="?", help="Path to .sql file")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.sql_file:
        ap.print_help()
        return 2
    try:
        text = Path(args.sql_file).read_text(encoding="utf-8")
    except OSError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    findings = lint_sql(text)
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']} (Stmt {f['stmt']}): {f['msg']}")
        if not findings:
            print("OK: 0 findings.")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
