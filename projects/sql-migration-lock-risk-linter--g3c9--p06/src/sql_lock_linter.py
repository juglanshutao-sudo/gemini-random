#!/usr/bin/env python3
"""PostgreSQL/MySQL DDL zero-downtime migration lock-risk linter."""
from __future__ import annotations
import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import List, Tuple


@dataclass
class LockFinding:
    rule_id: str
    severity: str
    lock_level: str
    line: int
    statement_preview: str
    message: str
    remediation: str


def _strip_line_comments(sql: str) -> str:
    return re.sub(r"--[^\n]*", "", sql)


def _split_statements(sql: str) -> List[Tuple[int, str]]:
    """Split SQL into (start_line, statement) preserving DO $$ ... $$ blocks."""
    stmts: List[Tuple[int, str]] = []
    buf: List[str] = []
    in_dollar = False
    in_single = False
    start_line = 1
    line = 1
    i = 0
    n = len(sql)
    while i < n:
        ch = sql[i]
        if ch == "\n":
            line += 1
        if not in_single and sql[i:i + 2] == "$$":
            in_dollar = not in_dollar
            buf.append("$$")
            i += 2
            continue
        if not in_dollar and ch == "'":
            in_single = not in_single
            buf.append(ch)
            i += 1
            continue
        if ch == ";" and not in_dollar and not in_single:
            stmt = "".join(buf).strip()
            if stmt:
                stmts.append((start_line, stmt))
            buf = []
            start_line = line
            i += 1
            continue
        if not buf and ch.isspace():
            start_line = line
            i += 1
            continue
        buf.append(ch)
        i += 1
    rem = "".join(buf).strip()
    if rem:
        stmts.append((start_line, rem))
    return stmts


def lint_sql(sql: str, assume_in_transaction: bool = False) -> List[LockFinding]:
    cleaned = _strip_line_comments(sql)
    stmts = _split_statements(cleaned)
    findings: List[LockFinding] = []

    in_tx = assume_in_transaction
    has_lock_timeout = False

    def inspect_ddl(line: int, s: str, inside_tx: bool, inside_do: bool = False):
        nonlocal has_lock_timeout
        upper = re.sub(r"\s+", " ", s).upper()
        preview = upper[:80]

        if re.search(r"\bSET\s+(LOCAL\s+)?LOCK_TIMEOUT\b", upper):
            has_lock_timeout = True
            return

        if re.search(r"\bCREATE\s+(UNIQUE\s+)?INDEX\b", upper):
            has_conc = bool(re.search(r"\bCONCURRENTLY\b", upper))
            if not has_conc:
                findings.append(LockFinding(
                    "SQL001", "HIGH", "SHARE (blocks writes)", line, preview,
                    "CREATE INDEX without CONCURRENTLY blocks all INSERT/UPDATE/DELETE on table.",
                    "Use 'CREATE INDEX CONCURRENTLY' outside a transaction block.",
                ))
            elif inside_tx or inside_do:
                findings.append(LockFinding(
                    "SQL001T", "CRITICAL", "TX_ERROR", line, preview,
                    "CREATE INDEX CONCURRENTLY cannot run inside a transaction or DO block.",
                    "Disable runner transaction wrapping for this migration file.",
                ))

        if re.search(r"\bDROP\s+INDEX\b", upper):
            has_conc = bool(re.search(r"\bCONCURRENTLY\b", upper))
            if not has_conc:
                findings.append(LockFinding(
                    "SQL002", "HIGH", "ACCESS EXCLUSIVE", line, preview,
                    "DROP INDEX without CONCURRENTLY acquires ACCESS EXCLUSIVE lock.",
                    "Use 'DROP INDEX CONCURRENTLY' outside a transaction block.",
                ))

        if re.search(r"\bALTER\s+TABLE\b", upper):
            if not has_lock_timeout:
                findings.append(LockFinding(
                    "SQL006", "MEDIUM", "ACCESS EXCLUSIVE (queue risk)", line, preview,
                    "ALTER TABLE executed without a prior 'SET lock_timeout'.",
                    "Add \"SET lock_timeout = '3s';\" before ALTER TABLE to avoid blocking traffic queues.",
                ))

            if re.search(r"\bADD\s+(COLUMN\s+)?\w+\s+[^,;]+\bNOT\s+NULL\b", upper) and not re.search(r"\bDEFAULT\b", upper):
                findings.append(LockFinding(
                    "SQL003", "HIGH", "ACCESS EXCLUSIVE", line, preview,
                    "ADD COLUMN ... NOT NULL without DEFAULT fails on non-empty tables or forces rewrite.",
                    "Add column nullable first, backfill in batches, then add NOT VALID check constraint.",
                ))

            if re.search(r"\bALTER\s+(COLUMN\s+)?\w+\s+(SET\s+DATA\s+)?TYPE\b", upper):
                findings.append(LockFinding(
                    "SQL004", "CRITICAL", "ACCESS EXCLUSIVE (table rewrite)", line, preview,
                    "ALTER COLUMN TYPE triggers a full table rewrite under ACCESS EXCLUSIVE lock.",
                    "Use expand-and-contract: add new column, dual-write, backfill, swap.",
                ))

            if re.search(r"\bADD\s+CONSTRAINT\b.*\b(CHECK|FOREIGN\s+KEY)\b", upper) and not re.search(r"\bNOT\s+VALID\b", upper):
                findings.append(LockFinding(
                    "SQL005", "HIGH", "SHARE ROW EXCLUSIVE / ACCESS EXCLUSIVE", line, preview,
                    "ADD CONSTRAINT CHECK/FOREIGN KEY scans entire table while holding heavy lock.",
                    "Add with 'NOT VALID' first, then run 'ALTER TABLE ... VALIDATE CONSTRAINT'.",
                ))

    for line, stmt in stmts:
        upper = re.sub(r"\s+", " ", stmt).upper()
        if re.match(r"^(BEGIN|START\s+TRANSACTION)\b", upper):
            in_tx = True
            continue
        if re.match(r"^(COMMIT|ROLLBACK|END)\b", upper):
            in_tx = assume_in_transaction
            continue
        if re.match(r"^DO\s+\$\$", upper):
            # Extract inner body between $$ ... $$
            m = re.search(r"\$\$(.*)\$\$", stmt, flags=re.DOTALL)
            if m:
                for sub_line, sub_stmt in _split_statements(m.group(1)):
                    inspect_ddl(line + sub_line - 1, sub_stmt, inside_tx=True, inside_do=True)
            continue
        inspect_ddl(line, stmt, inside_tx=in_tx, inside_do=False)

    return findings


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="PostgreSQL/MySQL DDL zero-downtime lock-risk linter")
    ap.add_argument("files", nargs="+")
    ap.add_argument("--assume-in-transaction", action="store_true")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    args = ap.parse_args(argv)

    all_findings = []
    for f in args.files:
        sql = Path(f).read_text(encoding="utf-8")
        for item in lint_sql(sql, assume_in_transaction=args.assume_in_transaction):
            d = asdict(item)
            d["file"] = f
            all_findings.append(d)

    if args.format == "json":
        print(json.dumps({"findings": all_findings}, indent=2))
    else:
        for d in all_findings:
            print(f"[{d['severity']}] {d['rule_id']} {d['file']}:{d['line']} ({d['lock_level']}) — {d['message']}")
    return 1 if any(d["severity"] in ("HIGH", "CRITICAL") for d in all_findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
