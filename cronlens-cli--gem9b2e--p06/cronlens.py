#!/usr/bin/env python3
"""CronLens CLI (Batch 2 P06 - Real-Demand C-Class Tool)
Zero-dependency POSIX/Vixie 5-field cron parser, @macro expander, next-N fire-time
simulator (with POSIX DOM/DOW OR semantics), and thundering-herd stampede detector.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Set, Tuple


MACROS = {
    "@yearly": "0 0 1 1 *",
    "@annually": "0 0 1 1 *",
    "@monthly": "0 0 1 * *",
    "@weekly": "0 0 * * 0",
    "@daily": "0 0 * * *",
    "@midnight": "0 0 * * *",
    "@hourly": "0 * * * *",
}


def parse_field(expr: str, lo: int, hi: int, is_dow: bool = False) -> List[int]:
    vals: Set[int] = set()
    max_hi = 7 if is_dow else hi
    for part in expr.split(","):
        part = part.strip()
        if not part:
            raise ValueError(f"Empty cron token in '{expr}'")
        step = 1
        if "/" in part:
            base, step_s = part.split("/", 1)
            step = int(step_s)
            if step <= 0:
                raise ValueError(f"Step must be > 0 in '{expr}'")
        else:
            base = part
        if base == "*":
            start, end = lo, hi
        elif "-" in base:
            s_str, e_str = base.split("-", 1)
            start, end = int(s_str), int(e_str)
            if start < lo or end > max_hi or start > end:
                raise ValueError(f"Out-of-range '{part}' for [{lo}, {max_hi}]")
        else:
            start = int(base)
            if start < lo or start > max_hi:
                raise ValueError(f"Out-of-range '{part}' for [{lo}, {max_hi}]")
            end = hi if "/" in part else start
        for v in range(start, end + 1, step):
            vals.add(0 if (is_dow and v == 7) else v)
    return sorted(vals)


def _day_matches(dt: datetime, doms: Set[int], dows: Set[int], dom_star: bool, dow_star: bool) -> bool:
    py_dow = (dt.weekday() + 1) % 7  # Sunday=0 .. Saturday=6
    dom_ok = dt.day in doms
    dow_ok = py_dow in dows
    if dom_star and dow_star:
        return True
    if dom_star:
        return dow_ok
    if dow_star:
        return dom_ok
    # POSIX / Vixie cron: when both DOM and DOW are restricted, fire if EITHER matches
    return dom_ok or dow_ok


def next_fires(cron_expr: str, start: datetime, count: int = 5) -> List[datetime]:
    expr = MACROS.get(cron_expr.strip().lower(), cron_expr.strip())
    fields = expr.split()
    if len(fields) != 5:
        raise ValueError(f"Expected 5 cron fields, got {len(fields)}: {cron_expr}")
    mins = set(parse_field(fields[0], 0, 59))
    hrs = set(parse_field(fields[1], 0, 23))
    doms = set(parse_field(fields[2], 1, 31))
    mons = set(parse_field(fields[3], 1, 12))
    dows = set(parse_field(fields[4], 0, 6, is_dow=True))
    dom_star = fields[2] == "*"
    dow_star = fields[4] == "*"

    out: List[datetime] = []
    cur = start.replace(second=0, microsecond=0) + timedelta(minutes=1)
    limit = cur + timedelta(days=366 * 4)
    while len(out) < count and cur < limit:
        if cur.month not in mons:
            # Jump to 1st of next month
            if cur.month == 12:
                cur = cur.replace(year=cur.year + 1, month=1, day=1, hour=0, minute=0)
            else:
                cur = cur.replace(month=cur.month + 1, day=1, hour=0, minute=0)
            continue
        if not _day_matches(cur, doms, dows, dom_star, dow_star):
            cur = (cur + timedelta(days=1)).replace(hour=0, minute=0)
            continue
        if cur.hour not in hrs:
            cur = (cur + timedelta(hours=1)).replace(minute=0)
            continue
        if cur.minute in mins:
            out.append(cur)
        cur += timedelta(minutes=1)
    return out


def analyze_crontab(crontab_text: str, start: datetime, hours: int = 24) -> Dict[str, object]:
    jobs: List[Tuple[str, str, str]] = []
    skipped_lines: List[str] = []
    for raw in crontab_text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("@"):
            parts = line.split(None, 1)
            if len(parts) == 2 and parts[0].lower() in MACROS:
                jobs.append((parts[0], MACROS[parts[0].lower()], parts[1]))
            else:
                skipped_lines.append(line)
            continue
        parts = line.split()
        if len(parts) < 6 or "=" in parts[0]:
            skipped_lines.append(line)
            continue
        expr = " ".join(parts[:5])
        jobs.append((expr, expr, " ".join(parts[5:])))

    end = start + timedelta(hours=hours)
    buckets: Counter[str] = Counter()
    job_reports = []
    for raw_expr, expr, cmd in jobs:
        fires = next_fires(expr, start, count=max(10, hours * 60))
        fires_in_window = [t for t in fires if t <= end]
        for t in fires_in_window:
            buckets[t.strftime("%Y-%m-%d %H:%M")] += 1
        job_reports.append({
            "expression": raw_expr,
            "command": cmd,
            "fires_in_window": len(fires_in_window),
            "next_3": [t.strftime("%Y-%m-%d %H:%M") for t in fires[:3]],
        })

    stampedes = [{"minute": m, "concurrent_jobs": c} for m, c in buckets.most_common(10) if c >= 2]
    return {
        "window_start": start.strftime("%Y-%m-%d %H:%M"),
        "window_hours": hours,
        "job_count": len(jobs),
        "skipped_lines": skipped_lines,
        "stampede_hotspots": stampedes,
        "jobs": job_reports,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="CronLens CLI - cron simulator & stampede detector")
    ap.add_argument("crontab", help="Path to crontab file")
    ap.add_argument("--hours", type=int, default=24)
    ap.add_argument("--start", default="2026-12-30T00:00", help="ISO start timestamp YYYY-MM-DDTHH:MM")
    args = ap.parse_args()
    start_dt = datetime.fromisoformat(args.start)
    rep = analyze_crontab(Path(args.crontab).read_text(encoding="utf-8"), start_dt, args.hours)
    print(json.dumps(rep, indent=2))


if __name__ == "__main__":
    main()
