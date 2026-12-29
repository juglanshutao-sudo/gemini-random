#!/usr/bin/env python3
"""DiffScope v3: Semantic structural diff and breaking-change auditor for JSON, OpenAPI, CSV, and SQLite."""
import argparse
import csv
import difflib
import html
import json
import os
import sqlite3
import sys
from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class Change:
    path: str
    kind: str  # added, removed, modified, type_changed, renamed
    severity: str  # breaking, warning, info
    before: Any
    after: Any
    reason: str


def _type_name(val: Any) -> str:
    if val is None:
        return "null"
    if isinstance(val, bool):
        return "boolean"
    if isinstance(val, int):
        return "integer"
    if isinstance(val, float):
        return "number"
    if isinstance(val, str):
        return "string"
    if isinstance(val, list):
        return "array"
    if isinstance(val, dict):
        return "object"
    return type(val).__name__


def _value_similarity(a: Any, b: Any) -> float:
    sa = json.dumps(a, sort_keys=True, ensure_ascii=False)
    sb = json.dumps(b, sort_keys=True, ensure_ascii=False)
    if sa == sb:
        return 1.0
    return difflib.SequenceMatcher(None, sa[:500], sb[:500]).ratio()


def diff_json(
    old: Any,
    new: Any,
    path: str = "$",
    rename_threshold: float = 0.72,
    is_openapi: bool = False,
) -> List[Change]:
    changes: List[Change] = []
    t_old, t_new = _type_name(old), _type_name(new)

    if t_old != t_new:
        if t_old == "integer" and t_new == "number":
            sev = "warning"
            reason = "Numeric type widened from integer to float/number"
        elif t_old == "null" and t_new != "null":
            sev = "info"
            reason = f"Null value populated with {t_new}"
        else:
            sev = "breaking"
            reason = f"Incompatible type change: {t_old} -> {t_new}"
        changes.append(Change(path, "type_changed", sev, old, new, reason))
        return changes

    if isinstance(old, dict):
        old_keys = set(old.keys())
        new_keys = set(new.keys())
        removed = sorted(old_keys - new_keys)
        added = sorted(new_keys - old_keys)
        common = sorted(old_keys & new_keys)

        # Heuristic rename detection with k_sim >= 0.50 floor to prevent unrelated boolean false positives
        matched_removed = set()
        matched_added = set()
        for rk in removed:
            best_ak = None
            best_score = 0.0
            for ak in added:
                if ak in matched_added:
                    continue
                k_sim = difflib.SequenceMatcher(None, rk.lower(), ak.lower()).ratio()
                if k_sim < 0.50:
                    continue
                v_sim = _value_similarity(old[rk], new[ak])
                # Down-weight identical booleans/tiny scalars so name similarity dominates
                if isinstance(old[rk], bool) and isinstance(new[ak], bool):
                    score = 0.75 * k_sim + 0.25 * v_sim
                else:
                    score = 0.50 * k_sim + 0.50 * v_sim
                if score >= rename_threshold and score > best_score:
                    best_score = score
                    best_ak = ak
            if best_ak is not None:
                matched_removed.add(rk)
                matched_added.add(best_ak)
                changes.append(
                    Change(
                        f"{path}.{rk} -> {path}.{best_ak}",
                        "renamed",
                        "breaking",
                        old[rk],
                        new[best_ak],
                        f"Likely key rename (similarity={best_score:.2f}); breaks strict consumers",
                    )
                )

        for rk in removed:
            if rk in matched_removed:
                continue
            changes.append(Change(f"{path}.{rk}", "removed", "breaking", old[rk], None, "Field or endpoint removed"))

        for ak in added:
            if ak in matched_added:
                continue
            sev = "info"
            reason = "New optional field or entry added"
            if is_openapi and ak == "required" and new[ak] is True:
                sev = "breaking"
                reason = "Parameter/property marked required: true"
            elif is_openapi and isinstance(new[ak], dict) and new[ak].get("required") is True:
                sev = "breaking"
                reason = "New required OpenAPI parameter/property added"
            changes.append(Change(f"{path}.{ak}", "added", sev, None, new[ak], reason))

        for k in common:
            child_path = f"{path}.{k}"
            if is_openapi and k == "required" and isinstance(old[k], list) and isinstance(new[k], list):
                for r in sorted(set(new[k]) - set(old[k])):
                    changes.append(
                        Change(f"{child_path}[{r}]", "added", "breaking", None, r, "Field became required in OpenAPI schema")
                    )
                for r in sorted(set(old[k]) - set(new[k])):
                    changes.append(
                        Change(f"{child_path}[{r}]", "removed", "info", r, None, "Field relaxed from required to optional")
                    )
            elif is_openapi and k == "required" and isinstance(old[k], bool) and isinstance(new[k], bool):
                if not old[k] and new[k]:
                    changes.append(Change(child_path, "modified", "breaking", False, True, "Parameter/property tightened from optional to required"))
                elif old[k] and not new[k]:
                    changes.append(Change(child_path, "modified", "info", True, False, "Parameter/property relaxed from required to optional"))
            elif is_openapi and k == "enum" and isinstance(old[k], list) and isinstance(new[k], list):
                for val in [x for x in old[k] if x not in new[k]]:
                    changes.append(Change(child_path, "removed", "breaking", val, None, f"Enum value {val!r} removed"))
                for val in [x for x in new[k] if x not in old[k]]:
                    changes.append(Change(child_path, "added", "warning", None, val, f"Enum value {val!r} added (may affect exhaustive switches)"))
            elif is_openapi and k == "parameters" and isinstance(old[k], list) and isinstance(new[k], list):
                # Align OpenAPI parameters by (in, name) rather than positional index
                old_p = {(p.get("in"), p.get("name")): p for p in old[k] if isinstance(p, dict)}
                new_p = {(p.get("in"), p.get("name")): p for p in new[k] if isinstance(p, dict)}
                for pk in sorted(set(old_p) - set(new_p)):
                    changes.append(Change(f"{child_path}[{pk[0]}:{pk[1]}]", "removed", "breaking", old_p[pk], None, "OpenAPI parameter removed"))
                for pk in sorted(set(new_p) - set(old_p)):
                    sev = "breaking" if new_p[pk].get("required") is True else "info"
                    reason = "New required OpenAPI parameter added" if sev == "breaking" else "New optional OpenAPI parameter added"
                    changes.append(Change(f"{child_path}[{pk[0]}:{pk[1]}]", "added", sev, None, new_p[pk], reason))
                for pk in sorted(set(old_p) & set(new_p)):
                    changes.extend(diff_json(old_p[pk], new_p[pk], f"{child_path}[{pk[0]}:{pk[1]}]", rename_threshold, is_openapi))
            else:
                changes.extend(diff_json(old[k], new[k], child_path, rename_threshold, is_openapi))
        return changes

    if isinstance(old, list):
        if old == new:
            return changes
        min_len = min(len(old), len(new))
        for i in range(min_len):
            changes.extend(diff_json(old[i], new[i], f"{path}[{i}]", rename_threshold, is_openapi))
        for i in range(min_len, len(new)):
            changes.append(Change(f"{path}[{i}]", "added", "info", None, new[i], "List item appended"))
        for i in range(min_len, len(old)):
            changes.append(Change(f"{path}[{i}]", "removed", "warning", old[i], None, "List item removed"))
        return changes

    if old != new:
        if is_openapi and path.endswith(".type"):
            if old == "integer" and new == "number":
                sev, reason = "warning", "OpenAPI numeric type widened from 'integer' to 'number'"
            else:
                sev, reason = "breaking", f"OpenAPI schema type changed from {old!r} to {new!r}"
        else:
            sev, reason = "info", "Scalar value changed"
        changes.append(Change(path, "modified", sev, old, new, reason))
    return changes


def diff_csv(old_path: str, new_path: str, key_col: Optional[str] = None) -> List[Change]:
    with open(old_path, "r", encoding="utf-8", newline="") as f:
        r_old = csv.DictReader(f)
        old_cols = list(r_old.fieldnames or [])
        old_rows = list(r_old)
    with open(new_path, "r", encoding="utf-8", newline="") as f:
        r_new = csv.DictReader(f)
        new_cols = list(r_new.fieldnames or [])
        new_rows = list(r_new)

    changes: List[Change] = []
    for c in old_cols:
        if c not in new_cols:
            changes.append(Change(f"column:{c}", "removed", "breaking", c, None, "CSV column removed"))
    for c in new_cols:
        if c not in old_cols:
            changes.append(Change(f"column:{c}", "added", "info", None, c, "CSV column added"))

    common_cols = [c for c in old_cols if c in new_cols]
    pk = key_col if (key_col and key_col in common_cols) else (common_cols[0] if common_cols else None)
    if not pk:
        return changes

    def build_map(rows: List[Dict[str, Any]], label: str) -> Dict[str, Dict[str, Any]]:
        m: Dict[str, Dict[str, Any]] = {}
        dups = set()
        for idx, r in enumerate(rows):
            raw_k = r.get(pk)
            k = "" if raw_k is None else str(raw_k)
            if k in m:
                dups.add(k)
            m[k] = r
        for dk in sorted(dups):
            changes.append(Change(f"row[{pk}={dk}]", "modified", "warning", None, None, f"Duplicate key {dk!r} in {label} CSV (last row retained)"))
        return m

    old_map = build_map(old_rows, "baseline")
    new_map = build_map(new_rows, "candidate")

    for k in sorted(set(old_map) - set(new_map)):
        changes.append(Change(f"row[{pk}={k}]", "removed", "warning", old_map[k], None, "Row deleted"))
    for k in sorted(set(new_map) - set(old_map)):
        changes.append(Change(f"row[{pk}={k}]", "added", "info", None, new_map[k], "Row inserted"))
    for k in sorted(set(old_map) & set(new_map)):
        for c in common_cols:
            if old_map[k].get(c) != new_map[k].get(c):
                changes.append(Change(f"row[{pk}={k}].{c}", "modified", "info", old_map[k].get(c), new_map[k].get(c), "Cell value changed"))
    return changes


def _quote_ident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _introspect_sqlite(db_path: str) -> Dict[str, Any]:
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        tables: Dict[str, Any] = {}
        for (tname,) in cur.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ):
            qt = _quote_ident(tname)
            cols = {}
            for cid, name, ctype, notnull, dflt, pk in cur.execute(f"PRAGMA table_info({qt})"):
                cols[name] = {
                    "type": (ctype or "").upper(),
                    "notnull": bool(notnull),
                    "default": dflt,
                    "pk": int(pk),
                }
            indexes = {}
            for _, iname, unique, origin, partial in cur.execute(f"PRAGMA index_list({qt})"):
                qi = _quote_ident(iname)
                icols = [r[2] for r in cur.execute(f"PRAGMA index_info({qi})")]
                indexes[iname] = {"unique": bool(unique), "columns": icols, "partial": bool(partial)}
            fks = []
            for fid, seq, table, from_c, to_c, on_upd, on_del, match in cur.execute(f"PRAGMA foreign_key_list({qt})"):
                fks.append({"from": from_c, "table": table, "to": to_c, "on_update": on_upd, "on_delete": on_del})
            fks.sort(key=lambda x: (x["from"], x["table"], x["to"] or ""))
            tables[tname] = {"columns": cols, "indexes": indexes, "foreign_keys": fks}
        return tables
    finally:
        conn.close()


def diff_sqlite(old_db: str, new_db: str) -> List[Change]:
    old_s = _introspect_sqlite(old_db)
    new_s = _introspect_sqlite(new_db)
    changes: List[Change] = []

    for t in sorted(set(old_s) - set(new_s)):
        changes.append(Change(f"table:{t}", "removed", "breaking", old_s[t], None, "Table dropped"))
    for t in sorted(set(new_s) - set(old_s)):
        changes.append(Change(f"table:{t}", "added", "info", None, new_s[t], "Table created"))

    for t in sorted(set(old_s) & set(new_s)):
        oc, nc = old_s[t]["columns"], new_s[t]["columns"]
        for c in sorted(set(oc) - set(nc)):
            changes.append(Change(f"table:{t}.{c}", "removed", "breaking", oc[c], None, "Column dropped"))
        for c in sorted(set(nc) - set(oc)):
            sev = "breaking" if (nc[c]["notnull"] and nc[c]["default"] is None) else "info"
            reason = "NOT NULL column added without DEFAULT" if sev == "breaking" else "Nullable or defaulted column added"
            changes.append(Change(f"table:{t}.{c}", "added", sev, None, nc[c], reason))
        for c in sorted(set(oc) & set(nc)):
            if oc[c]["type"] != nc[c]["type"]:
                changes.append(Change(f"table:{t}.{c}.type", "type_changed", "breaking", oc[c]["type"], nc[c]["type"], "Column affinity/type changed"))
            if oc[c]["pk"] != nc[c]["pk"]:
                changes.append(Change(f"table:{t}.{c}.pk", "modified", "breaking", oc[c]["pk"], nc[c]["pk"], "Primary key membership/order changed"))
            if not oc[c]["notnull"] and nc[c]["notnull"]:
                changes.append(Change(f"table:{t}.{c}.notnull", "modified", "breaking", False, True, "Column tightened from NULLABLE to NOT NULL"))
            elif oc[c]["notnull"] and not nc[c]["notnull"]:
                changes.append(Change(f"table:{t}.{c}.notnull", "modified", "info", True, False, "Column relaxed from NOT NULL to NULLABLE"))
            if oc[c]["default"] != nc[c]["default"]:
                changes.append(Change(f"table:{t}.{c}.default", "modified", "warning", oc[c]["default"], nc[c]["default"], "Column DEFAULT value changed"))

        oi, ni = old_s[t]["indexes"], new_s[t]["indexes"]
        for idx in sorted(set(oi) - set(ni)):
            changes.append(Change(f"table:{t}.index:{idx}", "removed", "warning", oi[idx], None, "Index dropped"))
        for idx in sorted(set(ni) - set(oi)):
            changes.append(Change(f"table:{t}.index:{idx}", "added", "info", None, ni[idx], "Index added"))
        for idx in sorted(set(oi) & set(ni)):
            if oi[idx] != ni[idx]:
                sev = "breaking" if (not oi[idx]["unique"] and ni[idx]["unique"]) else "warning"
                changes.append(Change(f"table:{t}.index:{idx}", "modified", sev, oi[idx], ni[idx], "Index definition (columns/uniqueness) changed"))

        if old_s[t]["foreign_keys"] != new_s[t]["foreign_keys"]:
            changes.append(Change(f"table:{t}.foreign_keys", "modified", "breaking", old_s[t]["foreign_keys"], new_s[t]["foreign_keys"], "Foreign key constraints changed"))
    return changes


def _fmt_cell(val: Any, limit: int = 120) -> str:
    if val is None:
        return "—"
    raw = json.dumps(val, ensure_ascii=False)
    # Truncate BEFORE html.escape to prevent splitting HTML entities
    if len(raw) > limit:
        short = html.escape(raw[:limit] + "…")
        full = html.escape(raw)
        return f'<span title="{full}"><code>{short}</code></span>'
    return f"<code>{html.escape(raw)}</code>"


def render_html_report(old_file: str, new_file: str, fmt: str, changes: List[Change]) -> str:
    counts = {
        "breaking": sum(1 for c in changes if c.severity == "breaking"),
        "warning": sum(1 for c in changes if c.severity == "warning"),
        "info": sum(1 for c in changes if c.severity == "info"),
    }
    rows = []
    for c in changes:
        rows.append(
            f'<tr data-sev="{c.severity}">'
            f'<td><span class="sev {c.severity}">{c.severity.upper()}</span></td>'
            f'<td><code>{html.escape(c.kind)}</code></td>'
            f'<td><code>{html.escape(c.path)}</code></td>'
            f'<td>{_fmt_cell(c.before)}</td>'
            f'<td>{_fmt_cell(c.after)}</td>'
            f'<td>{html.escape(c.reason)}</td>'
            f'</tr>'
        )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8" /><meta name="viewport" content="width=device-width,initial-scale=1" />
<title>DiffScope Audit Report</title>
<style>
  :root{{--bg:#0c111b;--panel:#131b2b;--line:#23314c;--text:#e6edf7;--muted:#8ea0bc;}}
  body{{margin:0;font-family:system-ui,-apple-system,sans-serif;background:var(--bg);color:var(--text);padding:28px;}}
  .wrap{{max-width:1280px;margin:0 auto;}}
  header{{display:flex;justify-content:space-between;align-items:flex-end;flex-wrap:wrap;gap:16px;border-bottom:1px solid var(--line);padding-bottom:16px;margin-bottom:20px;}}
  h1{{margin:0;font-size:1.6rem;}} .sub{{color:var(--muted);font-size:0.9rem;margin-top:4px;}}
  .kpis{{display:grid;grid-template-columns:repeat(4,minmax(130px,1fr));gap:12px;margin-bottom:18px;}}
  .kpi{{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:14px;}}
  .kpi .v{{font-size:1.7rem;font-weight:700;}} .kpi .l{{color:var(--muted);font-size:0.8rem;}}
  .kpi.brk .v{{color:#f87171;}} .kpi.wrn .v{{color:#fbbf24;}} .kpi.inf .v{{color:#38bdf8;}}
  .filters{{display:flex;gap:8px;margin-bottom:14px;}}
  button{{background:var(--panel);color:var(--text);border:1px solid var(--line);border-radius:8px;padding:6px 12px;cursor:pointer;}}
  button.active{{border-color:#38bdf8;background:#1a2740;}}
  table{{width:100%;border-collapse:collapse;background:var(--panel);border:1px solid var(--line);border-radius:10px;overflow:hidden;font-size:0.86rem;}}
  th,td{{padding:10px 12px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top;}}
  th{{background:#0f1624;color:var(--muted);font-weight:600;}}
  .sev{{padding:2px 8px;border-radius:999px;font-size:0.72rem;font-weight:700;}}
  .sev.breaking{{background:#450a0a;color:#fca5a5;}} .sev.warning{{background:#451a03;color:#fde68a;}} .sev.info{{background:#082f49;color:#7dd3fc;}}
  code{{font-family:ui-monospace,SFMono-Regular,monospace;font-size:0.82rem;}}
</style></head><body><div class="wrap">
<header><div><h1>DiffScope Semantic Audit Report</h1>
<div class="sub">Format: <strong>{html.escape(fmt)}</strong> · <code>{html.escape(old_file)}</code> → <code>{html.escape(new_file)}</code></div></div></header>
<div class="kpis">
  <div class="kpi"><div class="v">{len(changes)}</div><div class="l">Total Changes</div></div>
  <div class="kpi brk"><div class="v">{counts['breaking']}</div><div class="l">Breaking</div></div>
  <div class="kpi wrn"><div class="v">{counts['warning']}</div><div class="l">Warnings</div></div>
  <div class="kpi inf"><div class="v">{counts['info']}</div><div class="l">Info</div></div>
</div>
<div class="filters">
  <button class="active" onclick="flt('all',this)">All</button>
  <button onclick="flt('breaking',this)">Breaking ({counts['breaking']})</button>
  <button onclick="flt('warning',this)">Warning ({counts['warning']})</button>
  <button onclick="flt('info',this)">Info ({counts['info']})</button>
</div>
<table><thead><tr><th>Severity</th><th>Kind</th><th>Path</th><th>Before</th><th>After</th><th>Reason</th></tr></thead>
<tbody>{"".join(rows) if rows else '<tr><td colspan="6">No structural differences detected.</td></tr>'}</tbody></table>
</div>
<script>
function flt(sev,btn){{
  document.querySelectorAll('.filters button').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active');
  document.querySelectorAll('tbody tr').forEach(tr=>{{
    tr.style.display=(sev==='all'||tr.dataset.sev===sev)?'':'none';
  }});
}}
</script></body></html>"""


def detect_format(path: str) -> str:
    ext = os.path.splitext(path)[1].lower()
    if ext in (".db", ".sqlite", ".sqlite3"):
        return "sqlite"
    if ext == ".csv":
        return "csv"
    return "json"


def run_diff(old_path: str, new_path: str, fmt: Optional[str] = None, key_col: Optional[str] = None) -> Tuple[str, List[Change]]:
    chosen = fmt or detect_format(old_path)
    if chosen == "sqlite":
        return "sqlite", diff_sqlite(old_path, new_path)
    if chosen == "csv":
        return "csv", diff_csv(old_path, new_path, key_col=key_col)
    with open(old_path, "r", encoding="utf-8") as f:
        old_data = json.load(f)
    with open(new_path, "r", encoding="utf-8") as f:
        new_data = json.load(f)
    is_openapi = (chosen == "openapi") or (isinstance(old_data, dict) and ("openapi" in old_data or "swagger" in old_data))
    return ("openapi" if is_openapi else "json"), diff_json(old_data, new_data, is_openapi=is_openapi)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="DiffScope: Semantic structural diff & breaking-change auditor")
    parser.add_argument("old_file", help="Baseline file (JSON, OpenAPI JSON, CSV, or SQLite DB)")
    parser.add_argument("new_file", help="Candidate file to compare against baseline")
    parser.add_argument("--format", choices=["json", "openapi", "csv", "sqlite"], default=None)
    parser.add_argument("--key-col", default=None, help="Primary key column for CSV diffing")
    parser.add_argument("--json-out", default=None, help="Write structured JSON audit output")
    parser.add_argument("--html-out", default=None, help="Write interactive HTML audit report")
    parser.add_argument("--fail-on-breaking", action="store_true", help="Exit 2 if breaking changes exist")
    args = parser.parse_args(argv)

    fmt, changes = run_diff(args.old_file, args.new_file, fmt=args.format, key_col=args.key_col)
    breaking = sum(1 for c in changes if c.severity == "breaking")
    warnings = sum(1 for c in changes if c.severity == "warning")
    info = sum(1 for c in changes if c.severity == "info")

    summary = {
        "format": fmt,
        "old_file": args.old_file,
        "new_file": args.new_file,
        "counts": {"total": len(changes), "breaking": breaking, "warning": warnings, "info": info},
        "changes": [asdict(c) for c in changes],
    }

    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)
    if args.html_out:
        with open(args.html_out, "w", encoding="utf-8") as f:
            f.write(render_html_report(args.old_file, args.new_file, fmt, changes))

    print(f"[DiffScope:{fmt}] total={len(changes)} breaking={breaking} warning={warnings} info={info}")
    for c in changes:
        print(f"  [{c.severity.upper():8s}] {c.kind:12s} {c.path} — {c.reason}")

    if args.fail_on_breaking and breaking > 0:
        return 2
    return 1 if len(changes) > 0 and not args.fail_on_breaking else 0


if __name__ == "__main__":
    sys.exit(main())
