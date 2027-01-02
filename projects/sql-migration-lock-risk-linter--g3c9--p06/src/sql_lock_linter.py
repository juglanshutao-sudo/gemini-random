#!/usr/bin/env python3
"""PostgreSQL/MySQL DDL zero-downtime migration lock-risk linter (V2)."""
from __future__ import annotations
import argparse
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import List, Optional, Tuple


@dataclass
class LockFinding:
    rule_id: str
    severity: str
    lock_level: str
    line: int
    statement_preview: str
    message: str
    remediation: str


def _strip_comments(sql: str) -> str:
    """Strip -- and /* ... */ comments while preserving newline counts."""
    def _keep_newlines(m: re.Match) -> str:
        return "\n" * m.group(0).count("\n")
    s = re.sub(r"/\*.*?\*/", _keep_newlines, sql, flags=re.DOTALL)
    return re.sub(r"--[^\n]*", "", s)


def _split_statements(sql: str) -> List[Tuple[int, str]]:
    stmts: List[Tuple[int, str]] = []
    buf: List[str] = []
    dollar_tag: Optional[str] = None
    in_single = False
    start_line = 1
    line = 1
    i = 0
    n = len(sql)
    while i < n:
        ch = sql[i]
        if ch == "\n":
            line += 1
        if not in_single and ch == "$":
            m = re.match(r"\$(?:[A-Za-z_][A-Za-z0-9_]*)?\$", sql[i:])
            if m:
                tag = m.group(0)
                if dollar_tag is None:
                    dollar_tag = tag
                elif dollar_tag == tag:
                    dollar_tag = None
                buf.append(tag)
                i += len(tag)
                continue
        if dollar_tag is None and ch == "'":
            in_single = not in_single
            buf.append(ch); i += 1; continue
        if ch == ";" and dollar_tag is None and not in_single:
            stmt = "".join(buf).strip()
            if stmt:
                stmts.append((start_line, stmt))
            buf = []; start_line = line; i += 1; continue
        if not buf and ch.isspace():
            start_line = line; i += 1; continue
        buf.append(ch); i += 1
    rem = "".join(buf).strip()
    if rem:
        stmts.append((start_line, rem))
    return stmts


def _split_top_level_commas(text: str) -> List[str]:
    parts, buf, depth, in_sq = [], [], 0, False
    for ch in text:
        if ch == "'":
            in_sq = not in_sq
        elif not in_sq:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth = max(0, depth - 1)
            elif ch == "," and depth == 0:
                parts.append("".join(buf).strip()); buf = []; continue
        buf.append(ch)
    if buf:
        parts.append("".join(buf).strip())
    return parts


def lint_sql(sql: str, assume_in_transaction: bool = False) -> List[LockFinding]:
    cleaned = _strip_comments(sql)
    stmts = _split_statements(cleaned)
    findings: List[LockFinding] = []
    in_tx = assume_in_transaction
    has_lock_timeout = False
    local_lock_timeout = False

    def inspect_ddl(line: int, s: str, inside_tx: bool, inside_do: bool = False):
        nonlocal has_lock_timeout, local_lock_timeout
        upper = re.sub(r"\s+", " ", s).upper()
        preview = upper[:80]

        m_lt = re.search(r"\bSET\s+(LOCAL\s+)?LOCK_TIMEOUT\s*(?:=|TO)\s*'?([^';\s]+)'?", upper)
        if m_lt:
            val = m_lt.group(2)
            # Only non-zero timeout protects traffic queues
            digits = re.search(r"\d+", val)
            if digits and int(digits.group(0)) > 0:
                has_lock_timeout = True
                local_lock_timeout = bool(m_lt.group(1))
            else:
                has_lock_timeout = False
            return

        if re.search(r"\bCREATE\s+(UNIQUE\s+)?INDEX\b", upper):
            has_conc = bool(re.search(r"\bCONCURRENTLY\b", upper))
            if not has_conc:
                findings.append(LockFinding("SQL001", "HIGH", "SHARE (blocks writes)", line, preview,
                    "CREATE INDEX without CONCURRENTLY blocks all writes.", "Use CREATE INDEX CONCURRENTLY outside a transaction."))
            elif inside_tx or inside_do:
                findings.append(LockFinding("SQL001T", "CRITICAL", "TX_ERROR", line, preview,
                    "CREATE INDEX CONCURRENTLY cannot run inside a transaction or DO block.", "Disable transaction wrapping."))

        if re.search(r"\bDROP\s+INDEX\b", upper):
            if not re.search(r"\bCONCURRENTLY\b", upper):
                findings.append(LockFinding("SQL002", "HIGH", "ACCESS EXCLUSIVE", line, preview,
                    "DROP INDEX without CONCURRENTLY acquires ACCESS EXCLUSIVE lock.", "Use DROP INDEX CONCURRENTLY."))

        m_alt = re.match(r"^ALTER\s+TABLE\s+(?:IF\s+EXISTS\s+)?(?:ONLY\s+)?[\w.\"]+\s+(.*)$", upper)
        if m_alt:
            if not has_lock_timeout:
                findings.append(LockFinding("SQL006", "MEDIUM", "ACCESS EXCLUSIVE (queue risk)", line, preview,
                    "ALTER TABLE executed without a positive 'SET lock_timeout'.", "Add \"SET lock_timeout = '3s';\" before ALTER TABLE."))
            for clause in _split_top_level_commas(m_alt.group(1)):
                if re.search(r"\bADD\s+(COLUMN\s+)?\w+\s+.*\bNOT\s+NULL\b", clause) and not re.search(r"\bDEFAULT\b", clause):
                    findings.append(LockFinding("SQL003", "HIGH", "ACCESS EXCLUSIVE", line, clause[:80],
                        "ADD COLUMN ... NOT NULL without DEFAULT fails or forces rewrite.", "Add nullable first, backfill, then constrain."))
                if re.search(r"\bALTER\s+(COLUMN\s+)?\w+\s+(SET\s+DATA\s+)?TYPE\b", clause):
                    findings.append(LockFinding("SQL004", "CRITICAL", "ACCESS EXCLUSIVE (table rewrite)", line, clause[:80],
                        "ALTER COLUMN TYPE triggers full table rewrite.", "Use expand-and-contract migration."))
                if re.search(r"\bADD\s+CONSTRAINT\b.*\b(CHECK|FOREIGN\s+KEY)\b", clause) and not re.search(r"\bNOT\s+VALID\b", clause):
                    findings.append(LockFinding("SQL005", "HIGH", "SHARE ROW EXCLUSIVE / ACCESS EXCLUSIVE", line, clause[:80],
                        "ADD CONSTRAINT CHECK/FOREIGN KEY scans entire table under heavy lock.", "Use NOT VALID then VALIDATE CONSTRAINT."))

    for line, stmt in stmts:
        upper = re.sub(r"\s+", " ", stmt).upper()
        if re.match(r"^(BEGIN|START\s+TRANSACTION)\b", upper):
            in_tx = True; continue
        if re.match(r"^(COMMIT|ROLLBACK|END)\b", upper):
            in_tx = assume_in_transaction
            if local_lock_timeout:
                has_lock_timeout = False; local_lock_timeout = False
            continue
        m_do = re.match(r"^DO\s+(\$(?:[A-Za-z_][A-Za-z0-9_]*)?\$)(.*)\1", stmt, flags=re.IGNORECASE | re.DOTALL)
        if m_do:
            for sub_line, sub_stmt in _split_statements(m_do.group(2)):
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
        for item in lint_sql(Path(f).read_text(encoding="utf-8"), assume_in_transaction=args.assume_in_transaction):
            d = asdict(item); d["file"] = f; all_findings.append(d)
    if args.format == "json":
        print(json.dumps({"findings": all_findings}, indent=2))
    else:
        for d in all_findings:
            print(f"[{d['severity']}] {d['rule_id']} {d['file']}:{d['line']} ({d['lock_level']}) — {d['message']}")
    return 1 if any(d["severity"] in ("HIGH", "CRITICAL") for d in all_findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
