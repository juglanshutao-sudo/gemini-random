#!/usr/bin/env python3
"""ChronicleSQL (P06): Local-first SQLite schema migration synthesizer, snapshot diff, and EXPLAIN QUERY PLAN visual profiler."""
import argparse
import html
import json
import os
import re
import sqlite3
import sys
from typing import Any, Dict, List, Optional


def _q(ident: str) -> str:
    return '"' + ident.replace('"', '""') + '"'


def introspect(db_path: str) -> Dict[str, Any]:
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        tables = {}
        for name, sql in cur.execute(
            "SELECT name, sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ):
            qt = _q(name)
            cols = []
            for cid, cname, ctype, notnull, dflt, pk in cur.execute(f"PRAGMA table_info({qt})"):
                cols.append({
                    "name": cname, "type": (ctype or "").upper(),
                    "notnull": bool(notnull), "default": dflt, "pk": int(pk)
                })
            idxs = {}
            for _, iname, unique, origin, partial in cur.execute(f"PRAGMA index_list({qt})"):
                if origin == "pk":
                    continue
                icols = [r[2] for r in cur.execute(f"PRAGMA index_info({_q(iname)})")]
                idxs[iname] = {"unique": bool(unique), "columns": icols}
            tables[name] = {"sql": sql, "columns": cols, "indexes": idxs}
        return tables
    finally:
        conn.close()


def synthesize_migration(old_db: str, new_db: str) -> Dict[str, Any]:
    """Generate safe transactional SQLite migration SQL, using 12-step table rebuild when ALTER TABLE is insufficient."""
    old_s = introspect(old_db)
    new_s = introspect(new_db)
    stmts: List[str] = ["PRAGMA foreign_keys=OFF;", "BEGIN TRANSACTION;"]
    notes: List[str] = []

    for t in sorted(set(old_s) - set(new_s)):
        stmts.append(f"DROP TABLE {_q(t)};")
        notes.append(f"Drop removed table '{t}'")

    for t in sorted(set(new_s) - set(old_s)):
        stmts.append(new_s[t]["sql"].rstrip(";") + ";")
        for iname, idata in new_s[t]["indexes"].items():
            uniq = "UNIQUE " if idata["unique"] else ""
            cols = ", ".join(_q(c) for c in idata["columns"])
            stmts.append(f"CREATE {uniq}INDEX {_q(iname)} ON {_q(t)} ({cols});")
        notes.append(f"Create new table '{t}'")

    for t in sorted(set(old_s) & set(new_s)):
        oc = {c["name"]: c for c in old_s[t]["columns"]}
        nc = {c["name"]: c for c in new_s[t]["columns"]}
        dropped = set(oc) - set(nc)
        added = set(nc) - set(oc)
        modified = [c for c in set(oc) & set(nc) if oc[c] != nc[c]]

        needs_rebuild = bool(dropped or modified) or any(
            nc[c]["notnull"] and nc[c]["default"] is None for c in added
        )
        if needs_rebuild:
            tmp = f"__chronicle_new_{t}"
            create_tmp = re.sub(
                r"CREATE\s+TABLE\s+[\"`\[]?" + re.escape(t) + r"[\"`\]]?",
                f"CREATE TABLE {_q(tmp)}",
                new_s[t]["sql"],
                count=1,
                flags=re.IGNORECASE,
            )
            common_cols = [c["name"] for c in new_s[t]["columns"] if c["name"] in oc]
            col_list = ", ".join(_q(c) for c in common_cols)
            stmts.append(create_tmp.rstrip(";") + ";")
            if common_cols:
                stmts.append(f"INSERT INTO {_q(tmp)} ({col_list}) SELECT {col_list} FROM {_q(t)};")
            stmts.append(f"DROP TABLE {_q(t)};")
            stmts.append(f"ALTER TABLE {_q(tmp)} RENAME TO {_q(t)};")
            for iname, idata in new_s[t]["indexes"].items():
                uniq = "UNIQUE " if idata["unique"] else ""
                cols = ", ".join(_q(c) for c in idata["columns"])
                stmts.append(f"CREATE {uniq}INDEX {_q(iname)} ON {_q(t)} ({cols});")
            notes.append(f"Rebuild table '{t}' (12-step safe rebuild for dropped/modified columns)")
        else:
            for c in sorted(added):
                col = nc[c]
                parts = [f"ALTER TABLE {_q(t)} ADD COLUMN {_q(c)} {col['type'] or 'TEXT'}"]
                if col["notnull"]:
                    parts.append("NOT NULL")
                if col["default"] is not None:
                    parts.append(f"DEFAULT {col['default']}")
                stmts.append(" ".join(parts) + ";")
                notes.append(f"Add column '{t}.{c}' in-place")
            oi, ni = old_s[t]["indexes"], new_s[t]["indexes"]
            for iname in sorted(set(oi) - set(ni)):
                stmts.append(f"DROP INDEX {_q(iname)};")
            for iname in sorted(set(ni) - set(oi)):
                uniq = "UNIQUE " if ni[iname]["unique"] else ""
                cols = ", ".join(_q(c) for c in ni[iname]["columns"])
                stmts.append(f"CREATE {uniq}INDEX {_q(iname)} ON {_q(t)} ({cols});")

    stmts += ["COMMIT;", "PRAGMA foreign_keys=ON;"]
    return {"sql": "\n".join(stmts), "notes": notes}


def profile_query(db_path: str, query: str) -> Dict[str, Any]:
    """Run EXPLAIN QUERY PLAN, detect full table scans, and synthesize index recommendations."""
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        plan_rows = cur.execute(f"EXPLAIN QUERY PLAN {query}").fetchall()
        plan = [{"id": r[0], "parent": r[1], "notused": r[2], "detail": r[3]} for r in plan_rows]
        full_scans = []
        suggestions = []

        # Extract equality/range predicates in WHERE clause for index advising
        where_match = re.search(r"\bWHERE\b(.*?)(\bORDER\s+BY\b|\bGROUP\s+BY\b|\bLIMIT\b|$)", query, re.I | re.S)
        where_cols = re.findall(r"(?:[A-Za-z_]\w*\.)?([A-Za-z_]\w*)\s*(?:=|>|<|>=|<=|IN\b)", where_match.group(1), re.I) if where_match else []

        for step in plan:
            m = re.match(r"SCAN\s+(?:TABLE\s+)?([A-Za-z_]\w*)(?:\s+AS\s+([A-Za-z_]\w*))?", step["detail"])
            if m and "USING INDEX" not in step["detail"] and "USING COVERING INDEX" not in step["detail"]:
                tbl = m.group(1)
                full_scans.append(tbl)
                if where_cols:
                    # Filter to columns actually belonging to tbl
                    tcols = {r[1].lower(): r[1] for r in cur.execute(f"PRAGMA table_info({_q(tbl)})")}
                    matched = []
                    for wc in where_cols:
                        if wc.lower() in tcols and tcols[wc.lower()] not in matched:
                            matched.append(tcols[wc.lower()])
                    if matched:
                        idx_name = f"idx_{tbl}_{'_'.join(matched)}"
                        cols_sql = ", ".join(_q(c) for c in matched)
                        suggestions.append({
                            "table": tbl,
                            "reason": f"Full table SCAN on '{tbl}' with WHERE predicate on {', '.join(matched)}",
                            "recommended_sql": f"CREATE INDEX IF NOT EXISTS {_q(idx_name)} ON {_q(tbl)} ({cols_sql});"
                        })
        return {"query": query, "plan": plan, "full_table_scans": full_scans, "index_suggestions": suggestions}
    finally:
        conn.close()


def render_profile_html(prof: Dict[str, Any]) -> str:
    rows = "".join(
        f"<tr><td>{p['id']}</td><td>{p['parent']}</td><td><code>{html.escape(p['detail'])}</code></td></tr>"
        for p in prof["plan"]
    )
    sugs = "".join(
        f"<li><strong>{html.escape(s['table'])}</strong>: {html.escape(s['reason'])}<br><code>{html.escape(s['recommended_sql'])}</code></li>"
        for s in prof["index_suggestions"]
    ) or "<li>No missing index issues detected.</li>"
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>ChronicleSQL Profiler</title>
<style>body{{background:#0b1120;color:#e2e8f0;font-family:system-ui,sans-serif;padding:28px;max-width:960px;margin:auto;}}
pre,code{{background:#1e293b;padding:2px 6px;border-radius:4px;font-family:ui-monospace,monospace;}}
table{{width:100%;border-collapse:collapse;margin:16px 0;}} th,td{{border:1px solid #334155;padding:8px 10px;text-align:left;}}</style>
</head><body><h1>ChronicleSQL Query Plan Profiler</h1><pre>{html.escape(prof['query'])}</pre>
<table><thead><tr><th>Node ID</th><th>Parent</th><th>Plan Detail</th></tr></thead><tbody>{rows}</tbody></table>
<h2>Index Advisor</h2><ul>{sugs}</ul></body></html>"""


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="ChronicleSQL: SQLite migration & query profiler")
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("migrate")
    m.add_argument("old_db")
    m.add_argument("new_db")
    m.add_argument("--sql-out", default=None)

    p = sub.add_parser("profile")
    p.add_argument("db")
    p.add_argument("query")
    p.add_argument("--html-out", default=None)

    args = ap.parse_args(argv)
    if args.cmd == "migrate":
        res = synthesize_migration(args.old_db, args.new_db)
        if args.sql_out:
            with open(args.sql_out, "w", encoding="utf-8") as f:
                f.write(res["sql"] + "\n")
        print(res["sql"])
    elif args.cmd == "profile":
        res = profile_query(args.db, args.query)
        if args.html_out:
            with open(args.html_out, "w", encoding="utf-8") as f:
                f.write(render_profile_html(res))
        print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
