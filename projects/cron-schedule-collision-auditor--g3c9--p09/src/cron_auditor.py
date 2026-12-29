#!/usr/bin/env python3
"""5-field Crontab DST hazard & thundering-herd collision auditor (V2)."""
from __future__ import annotations
import argparse
import json
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Set, Tuple
from zoneinfo import ZoneInfo

MONTH_NAMES = {"JAN": 1, "FEB": 2, "MAR": 3, "APR": 4, "MAY": 5, "JUN": 6,
               "JUL": 7, "AUG": 8, "SEP": 9, "OCT": 10, "NOV": 11, "DEC": 12}
DOW_NAMES = {"SUN": 0, "MON": 1, "TUE": 2, "WED": 3, "THU": 4, "FRI": 5, "SAT": 6}
MACROS = {
    "@hourly": "0 * * * *",
    "@daily": "0 0 * * *",
    "@midnight": "0 0 * * *",
    "@weekly": "0 0 * * 0",
    "@monthly": "0 0 1 * *",
    "@yearly": "0 0 1 1 *",
    "@annually": "0 0 1 1 *",
}


@dataclass
class CronJob:
    name: str
    expr: str
    tz: str
    minutes: Set[int]
    hours: Set[int]
    doms: Set[int]
    months: Set[int]
    dows: Set[int]
    dom_wild: bool
    dow_wild: bool


def _to_int(tok: str, names: Dict[str, int] | None = None) -> int:
    up = tok.upper()
    if names and up in names:
        return names[up]
    return int(tok)


def _parse_field(field: str, lo: int, hi: int, names: Dict[str, int] | None = None) -> Tuple[Set[int], bool]:
    if field == "*":
        return set(range(lo, hi + 1)), True
    vals: Set[int] = set()
    for part in field.split(","):
        step = 1
        has_step = "/" in part
        if has_step:
            base, s_str = part.split("/", 1)
            step = int(s_str)
            if step <= 0:
                raise ValueError(f"Invalid step in {field}")
        else:
            base = part
        if base == "*":
            start, end = lo, hi
        elif "-" in base:
            a, b = base.split("-", 1)
            start, end = _to_int(a, names), _to_int(b, names)
        else:
            start = _to_int(base, names)
            end = hi if has_step else start
        for v in range(start, end + 1, step):
            if hi == 7 and v == 7:
                vals.add(0)
            elif lo <= v <= hi:
                vals.add(v)
            else:
                raise ValueError(f"Value {v} out of range [{lo},{hi}]")
    return vals, False


def parse_crontab(text: str, default_tz: str = "UTC") -> List[CronJob]:
    jobs: List[CronJob] = []
    curr_tz = default_tz
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("CRON_TZ=") or line.startswith("TZ="):
            curr_tz = line.split("=", 1)[1].strip().strip("\"'")
            continue
        if line.startswith("@"):
            toks = line.split(None, 1)
            macro = toks[0].lower()
            if macro in MACROS and len(toks) == 2:
                line = f"{MACROS[macro]} {toks[1]}"
            else:
                continue
        parts = line.split(None, 5)
        if len(parts) < 6:
            continue
        m_s, h_s, dom_s, mon_s, dow_s, cmd = parts
        mins, _ = _parse_field(m_s, 0, 59)
        hrs, _ = _parse_field(h_s, 0, 23)
        doms, dom_w = _parse_field(dom_s, 1, 31)
        mons, _ = _parse_field(mon_s, 1, 12, MONTH_NAMES)
        dows, dow_w = _parse_field(dow_s, 0, 7, DOW_NAMES)
        jobs.append(CronJob(
            name=cmd.strip(), expr=" ".join(parts[:5]), tz=curr_tz,
            minutes=mins, hours=hrs, doms=doms, months=mons, dows=dows,
            dom_wild=dom_w, dow_wild=dow_w,
        ))
    return jobs


def matches_local(job: CronJob, dt: datetime, dialect: str = "vixie") -> bool:
    if dt.minute not in job.minutes or dt.hour not in job.hours or dt.month not in job.months:
        return False
    cron_dow = (dt.weekday() + 1) % 7
    dom_ok = dt.day in job.doms
    dow_ok = cron_dow in job.dows
    if dialect == "vixie" and not job.dom_wild and not job.dow_wild:
        return dom_ok or dow_ok
    return dom_ok and dow_ok


def audit_schedule(jobs: List[CronJob], start_utc: datetime, hours: int = 24, dialect: str = "vixie") -> Dict:
    utc_fires: Dict[str, List[str]] = defaultdict(list)
    dst_hazards = []

    for job in jobs:
        tz = ZoneInfo(job.tz)
        prev_local = None
        for step in range(hours * 60):
            u = start_utc + timedelta(minutes=step)
            loc = u.astimezone(tz)
            if matches_local(job, loc, dialect=dialect):
                utc_fires[u.isoformat()].append(job.name)
                if loc.fold == 1:
                    dst_hazards.append({
                        "type": "DST_FALLBACK_AMBIGUOUS_FOLD", "job": job.name, "tz": job.tz,
                        "utc_time": u.isoformat(), "local_time": loc.isoformat(),
                    })
            if prev_local is not None:
                wall_diff_min = int((loc.replace(tzinfo=None) - prev_local.replace(tzinfo=None)).total_seconds() // 60)
                if wall_diff_min > 1:
                    for skipped in range(1, wall_diff_min):
                        ghost = prev_local.replace(tzinfo=None) + timedelta(minutes=skipped)
                        if matches_local(job, ghost, dialect=dialect):
                            dst_hazards.append({
                                "type": "DST_SPRING_FORWARD_SKIPPED", "job": job.name, "tz": job.tz,
                                "skipped_local_wall_time": ghost.isoformat(),
                            })
            prev_local = loc

    collisions = [
        {"utc_time": t, "count": len(names), "jobs": names}
        for t, names in sorted(utc_fires.items()) if len(names) >= 2
    ]

    # Assign strictly unique minute offsets in 1..59 without modulo-collision wrap
    jitter_recs = []
    if collisions:
        used_offsets = {0}
        assigned_jobs = set()
        next_off = 1
        for c in collisions:
            for jname in c["jobs"]:
                if jname in assigned_jobs:
                    continue
                assigned_jobs.add(jname)
                if len(assigned_jobs) == 1:
                    continue  # anchor first job at offset 0
                while next_off in used_offsets and next_off < 60:
                    next_off += 1
                if next_off < 60:
                    used_offsets.add(next_off)
                    jitter_recs.append({"job": jname, "recommended_minute_offset": next_off})
                else:
                    jitter_recs.append({"job": jname, "recommended_minute_offset": None, "status": "UNRESOLVABLE_CONCURRENCY"})

    return {
        "dialect": dialect, "window_hours": hours, "total_jobs": len(jobs),
        "collision_count": len(collisions),
        "max_concurrency": max((c["count"] for c in collisions), default=1),
        "collisions": collisions[:30], "dst_hazards": dst_hazards,
        "jitter_recommendations": jitter_recs,
    }


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Crontab DST hazard & thundering-herd collision auditor")
    ap.add_argument("crontab")
    ap.add_argument("--start-utc", default="2026-03-08T05:00:00+00:00")
    ap.add_argument("--hours", type=int, default=24)
    ap.add_argument("--default-tz", default="UTC")
    ap.add_argument("--dialect", choices=["vixie", "and"], default="vixie")
    args = ap.parse_args(argv)
    jobs = parse_crontab(Path(args.crontab).read_text(encoding="utf-8"), default_tz=args.default_tz)
    rep = audit_schedule(jobs, datetime.fromisoformat(args.start_utc).astimezone(timezone.utc), hours=args.hours, dialect=args.dialect)
    print(json.dumps(rep, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
