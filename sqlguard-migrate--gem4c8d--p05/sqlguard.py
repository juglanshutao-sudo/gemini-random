#!/usr/bin/env python3
"""SQLGuard Migrate — Zero-Dependency SQL Migration Safety Linter (Batch 3 P05 - Category C)
Detects lock-unsafe DDL/DML patterns in PostgreSQL/MySQL migration scripts before production deploys.
Features quote-aware SQL lexing (single/double/dollar-quoted strings + comments) and per-action ALTER checks.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List


def strip_comments_and_split(sql: str) -> List[str]:
    """Quote-aware SQL comment stripper & statement splitter (handles '...', "...", $tag$...$tag$, --, /* */)."""
    stmts: List[str] = []
    buf: List[str] = []
    i, n = 0, len(sql)
    while i < n:
        ch = sql[i]
        # Line comment --
        if ch == "-" and i + 1 < n and sql[i + 1] == "-":
            i += 2
            while i < n and sql[i] != "\n":
                i += 1
            buf.append(" ")
            continue
        # Block comment /* ... */
        if ch == "/" and i + 1 < n and sql[i + 1] == "*":
            i += 2
            while i + 1 < n and not (sql[i] == "*" and sql[i + 1] == "/"):
                i += 1
            i = min(n, i + 2)
            buf.append(" ")
            continue
        # Single-quoted string '...' (with '' escape)
        if ch == "'":
            buf.append(ch)
            i += 1
            while i < n:
                buf.append(sql[i])
                if sql[i] == "'":
                    if i + 1 < n and sql[i + 1] == "'":
                        buf.append(sql[i + 1])
                        i += 2
                        continue
                    i += 1
                    break
                i += 1
            continue
        # Double-quoted identifier "..."
        if ch == '"':
            buf.append(ch)
            i += 1
            while i < n:
                buf.append(sql[i])
                if sql[i] == '"':
                    if i + 1 < n and sql[i + 1] == '"':
                        buf.append(sql[i + 1])
                        i += 2
                        continue
                    i += 1
                    break
                i += 1
            continue
        # PostgreSQL dollar-quoted string $tag$...$tag$
        if ch == "$":
            m = re.match(r"\$[A-Za-z_0-9]*\$", sql[i:])
            if m:
                tag = m.group(0)
                end = sql.find(tag, i + len(tag))
                if end != -1:
                    buf.append(sql[i : end + len(tag)])
                    i = end + len(tag)
                    continue
        if ch == ";":
            s = "".join(buf).strip()
            if s:
                stmts.append(s)
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    tail = "".join(buf).strip()
    if tail:
        stmts.append(tail)
    return stmts


def _split_top_level_commas(text: str) -> List[str]:
    parts, buf, depth, in_sq = [], [], 0, False
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch == "'":
            in_sq = not in_sq
        elif not in_sq:
            if ch == "(":
                depth += 1
            elif ch == ")" and depth > 0:
                depth -= 1
            elif ch == "," and depth == 0:
                parts.append("".join(buf).strip())
                buf = []
                i += 1
                continue
        buf.append(ch)
        i += 1
    if buf:
        parts.append("".join(buf).strip())
    return parts


def lint_sql(sql: str, dialect: str = "postgres") -> Dict:
    stmts = strip_comments_and_split(sql)
    findings: List[Dict] = []

    for idx, stmt in enumerate(stmts, start=1):
        norm = re.sub(r"\s+", " ", stmt).strip()
        # 1. DROP TABLE / DROP COLUMN / TRUNCATE
        if re.search(r"\bDROP\s+(?:TABLE|COLUMN)\b", norm, re.I):
            findings.append({"statement_index": idx, "rule_id": "DROP_OBJECT", "severity": "CRITICAL",
                             "message": "Destructive DROP TABLE/COLUMN causes irreversible data loss.", "snippet": norm[:120]})
        if re.search(r"\bTRUNCATE\s+(?:TABLE\s+)?\S+", norm, re.I):
            findings.append({"statement_index": idx, "rule_id": "TRUNCATE_TABLE", "severity": "CRITICAL",
                             "message": "TRUNCATE acquires ACCESS EXCLUSIVE lock and wipes all table rows.", "snippet": norm[:120]})

        # 2. Unbounded DELETE (handles ONLY, schema.table, aliases, no WHERE)
        if re.search(r"^\s*DELETE\s+FROM\b", norm, re.I) and not re.search(r"\bWHERE\b", norm, re.I):
            findings.append({"statement_index": idx, "rule_id": "UNBOUNDED_DELETE", "severity": "CRITICAL",
                             "message": "DELETE without WHERE wipes the entire table.", "snippet": norm[:120]})

        # 3. Unbounded UPDATE (no WHERE)
        if re.search(r"^\s*UPDATE\b", norm, re.I) and not re.search(r"\bWHERE\b", norm, re.I):
            findings.append({"statement_index": idx, "rule_id": "UNBOUNDED_UPDATE", "severity": "CRITICAL",
                             "message": "UPDATE without WHERE rewrites every row in the table.", "snippet": norm[:120]})

        # 4. ALTER TABLE per-action checks (handles multi-action ALTER TABLE)
        m_alter = re.match(r"^\s*ALTER\s+TABLE\s+(?:ONLY\s+)?\S+\s+(.+)$", norm, re.I)
        if m_alter:
            for action in _split_top_level_commas(m_alter.group(1)):
                if re.search(r"\bADD\s+(?:COLUMN\s+)?\S+.*\bNOT\s+NULL\b", action, re.I) and not re.search(r"\bDEFAULT\b", action, re.I):
                    findings.append({"statement_index": idx, "rule_id": "ADD_NOT_NULL_NO_DEFAULT", "severity": "HIGH",
                                     "message": "ADD COLUMN ... NOT NULL without DEFAULT fails on non-empty tables and acquires ACCESS EXCLUSIVE lock.",
                                     "snippet": action[:120]})
                if re.search(r"\bALTER\s+(?:COLUMN\s+)?\S+\s+(?:SET\s+DATA\s+)?TYPE\b", action, re.I):
                    findings.append({"statement_index": idx, "rule_id": "ALTER_COLUMN_TYPE", "severity": "MEDIUM",
                                     "message": "ALTER COLUMN TYPE may rewrite the entire table under ACCESS EXCLUSIVE lock.",
                                     "snippet": action[:120]})

        # 5. CREATE / DROP INDEX without CONCURRENTLY (PostgreSQL dialect)
        if dialect == "postgres":
            if re.search(r"\bCREATE\s+(?:UNIQUE\s+)?INDEX\s+(?!CONCURRENTLY\b)", norm, re.I):
                findings.append({"statement_index": idx, "rule_id": "INDEX_NOT_CONCURRENT", "severity": "HIGH",
                                 "message": "CREATE INDEX without CONCURRENTLY blocks concurrent writes in PostgreSQL.",
                                 "snippet": norm[:120]})
            if re.search(r"\bDROP\s+INDEX\s+(?!CONCURRENTLY\b)", norm, re.I):
                findings.append({"statement_index": idx, "rule_id": "DROP_INDEX_NOT_CONCURRENT", "severity": "HIGH",
                                 "message": "DROP INDEX without CONCURRENTLY blocks concurrent queries in PostgreSQL.",
                                 "snippet": norm[:120]})

    has_blocking = any(f["severity"] in ("CRITICAL", "HIGH") for f in findings)
    return {
        "dialect": dialect,
        "statements_checked": len(stmts),
        "finding_count": len(findings),
        "status": "FAIL" if has_blocking else "PASS",
        "findings": findings,
    }


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SQLGuard Migrate safety linter")
    parser.add_argument("sql_file", help="Path to .sql migration file")
    parser.add_argument("--dialect", choices=["postgres", "mysql"], default="postgres")
    args = parser.parse_args(argv)
    sql = Path(args.sql_file).read_text(encoding="utf-8")
    report = lint_sql(sql, dialect=args.dialect)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 2 if report["status"] == "FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
