#!/usr/bin/env python3
"""Cron & GitHub Actions Schedule Collision Analyzer, DST Transition Auditor, & Minimal-Shift Optimizer.
Directly addresses:
- GitHub Community #156282 (top-of-hour :00 UTC thundering-herd delays up to 45+ min)
- multica#13286 & node-cron#624/#625 (DST spring-forward skipped runs and fall-back duplicate runs)
- cronscope / cronviz gap: models job execution *durations* (not just start timestamps) + suggests minimal-shift schedules.
"""
from __future__ import annotations
import argparse, datetime, json, pathlib, re, sys
from zoneinfo import ZoneInfo


def expand_field(expr: str, lo: int, hi: int, is_dow: bool = False) -> set[int]:
    vals = set()
    for part in expr.split(","):
        step = 1
        has_step = "/" in part
        if has_step:
            part, s = part.split("/", 1)
            step = int(s)
            if step <= 0:
                raise ValueError(f"Step must be positive in cron field: {expr}")
        if part == "*":
            a, b = lo, hi
        elif "-" in part:
            a, b = map(int, part.split("-", 1))
        else:
            a = int(part)
            b = hi if has_step else a  # V2 fix: n/step expands from n to hi!
        for v in range(a, b + 1, step):
            if is_dow and v == 7:
                v = 0
            if lo <= v <= hi:
                vals.add(v)
    return vals


def parse_cron_line(expr: str) -> dict:
    parts = expr.strip().split()
    if len(parts) != 5:
        raise ValueError(f"Expected 5-field cron expression, got: {expr}")
    return {
        "expr": expr,
        "min": expand_field(parts[0], 0, 59),
        "hour": expand_field(parts[1], 0, 23),
        "dom": expand_field(parts[2], 1, 31),
        "mon": expand_field(parts[3], 1, 12),
        "dow": expand_field(parts[4], 0, 6, is_dow=True),  # 0 or 7=Sun..6=Sat
        "dom_star": parts[2] == "*",
        "dow_star": parts[4] == "*",
    }


def matches_cron(c: dict, dt: datetime.datetime) -> bool:
    if dt.minute not in c["min"] or dt.hour not in c["hour"] or dt.month not in c["mon"]:
        return False
    # POSIX cron: Sunday=0, Python weekday: Monday=0..Sunday=6
    cron_dow = (dt.weekday() + 1) % 7
    dom_ok = dt.day in c["dom"]
    dow_ok = cron_dow in c["dow"]
    if not c["dom_star"] and not c["dow_star"]:
        return dom_ok or dow_ok  # Standard Vixie OR semantics
    return dom_ok and dow_ok


def analyze_24h_collisions(jobs: list[dict], date_str: str = "2026-03-08", tz_name: str = "America/New_York") -> dict:
    tz = ZoneInfo(tz_name)
    base_date = datetime.date.fromisoformat(date_str)
    # Walk minute-by-minute in UTC across the 24h local day to accurately catch DST spring-skip & fall-repeat!
    start_local = datetime.datetime(base_date.year, base_date.month, base_date.day, 0, 0, tzinfo=tz)
    end_local = start_local + datetime.timedelta(hours=26)
    cur_utc = start_local.astimezone(datetime.timezone.utc)
    end_utc = end_local.astimezone(datetime.timezone.utc)

    parsed = [{**j, "parsed": parse_cron_line(j["cron"])} for j in jobs]
    timeline_len = int((end_utc - cur_utc).total_seconds() // 60)
    concurrency = [0] * timeline_len
    active_jobs_per_min = [[] for _ in range(timeline_len)]
    top_of_hour_warnings = []
    dst_anomalies = []

    seen_local_wall = {}
    for idx in range(timeline_len):
        utc_t = cur_utc + datetime.timedelta(minutes=idx)
        loc_t = utc_t.astimezone(tz)
        if loc_t.date() != base_date:
            continue
        wall_key = (loc_t.hour, loc_t.minute)
        is_dup_wall = wall_key in seen_local_wall
        seen_local_wall[wall_key] = True

        for j in parsed:
            if matches_cron(j["parsed"], loc_t):
                if is_dup_wall:
                    dst_anomalies.append({"type": "FALL_BACK_DUPLICATE", "job": j["name"], "local_time": f"{loc_t.hour:02d}:{loc_t.minute:02d}", "tz": tz_name})
                dur = max(1, int(j.get("duration_min", 5)))
                for d in range(dur):
                    if idx + d < timeline_len:
                        concurrency[idx + d] += 1
                        active_jobs_per_min[idx + d].append(j["name"])

    # Detect spring-forward skipped wall-clock minutes that jobs expected to fire on
    for h in range(24):
        for m in range(60):
            if (h, m) not in seen_local_wall:
                fake_dt = datetime.datetime(base_date.year, base_date.month, base_date.day, h, m)
                for j in parsed:
                    if matches_cron(j["parsed"], fake_dt):
                        dst_anomalies.append({"type": "SPRING_FORWARD_SKIPPED", "job": j["name"], "missed_local_time": f"{h:02d}:{m:02d}", "tz": tz_name})

    for j in parsed:
        if 0 in j["parsed"]["min"] and len(j["parsed"]["min"]) <= 2:
            top_of_hour_warnings.append({"job": j["name"], "cron": j["cron"], "reason": "Fires at :00 (GitHub Actions congestion hotspot)"})

    max_conc = max(concurrency) if concurrency else 0
    peak_idx = concurrency.index(max_conc) if max_conc > 0 else 0
    peak_time = (cur_utc + datetime.timedelta(minutes=peak_idx)).astimezone(tz).strftime("%H:%M %Z")

    # Minimal-shift suggestions for jobs colliding at peak
    suggestions = []
    used_offsets = set()
    for j in parsed:
        p_c = j["parsed"]
        if len(p_c["min"]) == 1:
            orig_m = next(iter(p_c["min"]))
            if orig_m == 0 or j["name"] in active_jobs_per_min[peak_idx]:
                # Pick least-congested minute in [3..55] avoiding :00/:15/:30/:45
                # V2 fix: score candidate minute m across ALL actual firing hours of this job (not 00:m!)
                dur = max(1, int(j.get("duration_min", 5)))
                job_hours = sorted(p_c["hour"])
                def _score_min(m):
                    load = 0
                    for h in job_hours:
                        base_idx = h * 60 + m
                        for k in range(base_idx, min(timeline_len, base_idx + dur)):
                            load += concurrency[k]
                    return (load, abs(m - orig_m))
                best_m = min(
                    (m for m in range(3, 56) if m not in (15, 30, 45) and m not in used_offsets),
                    key=_score_min,
                )
                used_offsets.add(best_m)
                fields = j["cron"].split()
                fields[0] = str(best_m)
                suggestions.append({"job": j["name"], "old_cron": j["cron"], "suggested_cron": " ".join(fields), "shift_min": best_m - orig_m})

    return {
        "date": date_str, "timezone": tz_name, "job_count": len(jobs),
        "max_concurrency": max_conc, "peak_local_time": peak_time,
        "peak_jobs": sorted(set(active_jobs_per_min[peak_idx])) if max_conc > 0 else [],
        "top_of_hour_warnings": top_of_hour_warnings,
        "dst_anomalies": dst_anomalies,
        "suggestions": suggestions,
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("jobs_json", type=pathlib.Path)
    p.add_argument("--date", default="2026-03-08")
    p.add_argument("--tz", default="America/New_York")
    p.add_argument("--out", type=pathlib.Path, default=None)
    args = p.parse_args()
    jobs = json.loads(args.jobs_json.read_text(encoding="utf-8"))
    rep = analyze_24h_collisions(jobs, date_str=args.date, tz_name=args.tz)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(rep, indent=2), encoding="utf-8")
    print(json.dumps(rep, indent=2))

if __name__ == "__main__":
    main()
