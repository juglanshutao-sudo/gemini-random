#!/usr/bin/env python3
"""
P09: ical-ics-tz-clash-auditor — RFC 5545 .ics RRULE, VTIMEZONE/IANA DST & clash auditor.
Addresses real issues: local wall-clock RRULE expansion across DST transitions (icalendar#619/#780),
VTIMEZONE presence/ordering checks (icalendar#844), EXDATE + RECURRENCE-ID + SEQUENCE override precedence
(recurring-ical-events#148/#163), floating-time warnings, and pairwise overlap detection.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


@dataclass
class Instance:
    uid: str
    summary: str
    start_utc: datetime
    end_utc: datetime
    tzid: str


@dataclass
class AuditWarning:
    code: str
    uid: str
    message: str


def unfold_ics(text: str) -> List[str]:
    """RFC 5545 line unfolding: CRLF + single space/tab continues previous line."""
    text = text.replace("\r\n", "\n")
    raw = text.split("\n")
    lines: List[str] = []
    for line in raw:
        if line.startswith((" ", "\t")) and lines:
            lines[-1] += line[1:]
        elif line.strip():
            lines.append(line)
    return lines


def parse_prop(line: str) -> Tuple[str, Dict[str, str], str]:
    if ":" not in line:
        return line.upper(), {}, ""
    head, val = line.split(":", 1)
    parts = head.split(";")
    name = parts[0].upper()
    params: Dict[str, str] = {}
    for p in parts[1:]:
        if "=" in p:
            k, v = p.split("=", 1)
            params[k.upper()] = v.strip('"')
    return name, params, val.strip()


def parse_ics_dt(val: str, tzid: Optional[str]) -> Tuple[datetime, str, bool]:
    """Parse YYYYMMDDTHHMMSS[Z] or YYYYMMDD into aware datetime + tzid label + is_floating."""
    if len(val) == 8 and val.isdigit():
        dt = datetime.strptime(val, "%Y%m%d").replace(tzinfo=timezone.utc)
        return dt, "DATE", False
    if val.endswith("Z"):
        dt = datetime.strptime(val, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
        return dt, "UTC", False
    naive = datetime.strptime(val, "%Y%m%dT%H%M%S")
    if tzid:
        try:
            zi = ZoneInfo(tzid)
            return naive.replace(tzinfo=zi), tzid, False
        except ZoneInfoNotFoundError:
            return naive.replace(tzinfo=timezone.utc), f"UNKNOWN:{tzid}", False
    return naive.replace(tzinfo=timezone.utc), "FLOATING", True


def check_dst_wall_clock(naive: datetime, tzid: str) -> Optional[str]:
    """Detect non-existent (spring-forward gap) or ambiguous (fall-back fold) local wall-clock times."""
    try:
        zi = ZoneInfo(tzid)
    except ZoneInfoNotFoundError:
        return None
    dt0 = naive.replace(tzinfo=zi, fold=0)
    dt1 = naive.replace(tzinfo=zi, fold=1)
    # Roundtrip check for spring-forward gap
    rt = dt0.astimezone(timezone.utc).astimezone(zi)
    if rt.replace(tzinfo=None) != naive:
        return "nonexistent_dst_gap"
    if dt0.utcoffset() != dt1.utcoffset():
        return "ambiguous_dst_fold"
    return None


WEEKDAY_MAP = {"MO": 0, "TU": 1, "WE": 2, "TH": 3, "FR": 4, "SA": 5, "SU": 6}


def expand_rrule_local(
    start_local: datetime,
    tzid: str,
    rrule_str: str,
    window_end: datetime,
    max_instances: int = 200,
) -> List[datetime]:
    """Expand DAILY/WEEKLY/MONTHLY RRULE in local wall-clock time so meetings stay at local hour across DST."""
    kv = dict(part.split("=", 1) for part in rrule_str.split(";") if "=" in part)
    freq = kv.get("FREQ", "DAILY").upper()
    interval = max(1, int(kv.get("INTERVAL", "1")))
    count = int(kv["COUNT"]) if "COUNT" in kv else None
    until: Optional[datetime] = None
    if "UNTIL" in kv:
        until, _, _ = parse_ics_dt(kv["UNTIL"], None if kv["UNTIL"].endswith("Z") else tzid)
    byday = [WEEKDAY_MAP[d] for d in kv.get("BYDAY", "").split(",") if d in WEEKDAY_MAP]

    zi = ZoneInfo(tzid) if tzid not in ("UTC", "FLOATING", "DATE") and not tzid.startswith("UNKNOWN:") else timezone.utc
    naive_start = start_local.replace(tzinfo=None)
    results: List[datetime] = []

    def emit(naive_dt: datetime) -> bool:
        aware = naive_dt.replace(tzinfo=zi)
        if until and aware.astimezone(timezone.utc) > until.astimezone(timezone.utc):
            return False
        if aware.astimezone(timezone.utc) > window_end:
            return False
        results.append(aware)
        if count is not None and len(results) >= count:
            return False
        return len(results) < max_instances

    cur = naive_start
    if freq == "DAILY":
        while emit(cur):
            cur = cur + timedelta(days=interval)
    elif freq == "WEEKLY":
        days = sorted(byday) if byday else [naive_start.weekday()]
        week_start = naive_start - timedelta(days=naive_start.weekday())
        while len(results) < max_instances:
            progressed = False
            for d in days:
                cand = week_start + timedelta(days=d)
                if cand < naive_start:
                    continue
                if not emit(cand):
                    return results
                progressed = True
            week_start += timedelta(weeks=interval)
            if week_start.replace(tzinfo=zi).astimezone(timezone.utc) > window_end and not progressed:
                break
    elif freq == "MONTHLY":
        y, m, d = naive_start.year, naive_start.month, naive_start.day
        while len(results) < max_instances:
            try:
                cand = naive_start.replace(year=y, month=m, day=d)
                if not emit(cand):
                    break
            except ValueError:
                pass  # e.g., Feb 30 skipped
            m += interval
            while m > 12:
                m -= 12
                y += 1
            if datetime(y, m, 1, tzinfo=timezone.utc) > window_end:
                break
    elif freq == "YEARLY":
        y, m, d = naive_start.year, naive_start.month, naive_start.day
        while len(results) < max_instances:
            try:
                cand = naive_start.replace(year=y, month=m, day=d)
                if not emit(cand):
                    break
            except ValueError:
                pass  # e.g., Feb 29 on non-leap years
            y += interval
            if datetime(y, 1, 1, tzinfo=timezone.utc) > window_end:
                break
    else:
        emit(cur)
    return results


def audit_ics(text: str, window_days: int = 120) -> Dict:
    lines = unfold_ics(text)
    warnings: List[AuditWarning] = []
    vtimezones_defined: Set[str] = set()
    vevents_raw: List[Dict] = []

    stack: List[str] = []
    cur_event: Optional[Dict] = None
    cur_tzid: Optional[str] = None
    seen_vevent = False

    for line in lines:
        name, params, val = parse_prop(line)
        if name == "BEGIN":
            stack.append(val.upper())
            if val.upper() == "VEVENT":
                seen_vevent = True
                cur_event = {"exdates": [], "sequence": 0}
            elif val.upper() == "VTIMEZONE":
                cur_tzid = None
                if seen_vevent:
                    warnings.append(AuditWarning(
                        "ICS_VTIMEZONE_ORDER", "CALENDAR",
                        "VTIMEZONE appears after VEVENT (icalendar#844 interoperability issue)."
                    ))
        elif name == "END":
            if val.upper() == "VEVENT" and cur_event is not None:
                vevents_raw.append(cur_event)
                cur_event = None
            elif val.upper() == "VTIMEZONE" and cur_tzid:
                vtimezones_defined.add(cur_tzid)
                cur_tzid = None
            if stack:
                stack.pop()
        elif stack and stack[-1] == "VTIMEZONE" and name == "TZID":
            cur_tzid = val
        elif cur_event is not None:
            if name == "UID":
                cur_event["uid"] = val
            elif name == "SUMMARY":
                cur_event["summary"] = val
            elif name == "DTSTART":
                cur_event["dtstart"] = (val, params.get("TZID"))
            elif name == "DTEND":
                cur_event["dtend"] = (val, params.get("TZID"))
            elif name == "RRULE":
                cur_event["rrule"] = val
            elif name == "SEQUENCE":
                cur_event["sequence"] = int(val) if val.isdigit() else 0
            elif name == "STATUS":
                cur_event["status"] = val.upper()
            elif name == "DURATION":
                cur_event["duration"] = val.upper()
            elif name == "RECURRENCE-ID":
                cur_event["recurrence_id"] = (val, params.get("TZID"))
            elif name == "EXDATE":
                for item in val.split(","):
                    cur_event["exdates"].append((item.strip(), params.get("TZID")))

    # Separate master events and RECURRENCE-ID overrides
    overrides: Dict[Tuple[str, datetime], Dict] = {}
    masters: List[Dict] = []
    for ev in vevents_raw:
        uid = ev.get("uid", "NO_UID")
        if "recurrence_id" in ev:
            rid_dt, _, _ = parse_ics_dt(*ev["recurrence_id"])
            key = (uid, rid_dt.astimezone(timezone.utc))
            prev = overrides.get(key)
            if prev is None or ev["sequence"] >= prev["sequence"]:
                overrides[key] = ev
        else:
            masters.append(ev)

    instances: List[Instance] = []
    for ev in masters:
        uid = ev.get("uid", "NO_UID")
        summary = ev.get("summary", "(untitled)")
        if "dtstart" not in ev:
            continue
        start_val, start_tz = ev["dtstart"]
        start_dt, tz_label, is_floating = parse_ics_dt(start_val, start_tz)
        if is_floating:
            warnings.append(AuditWarning("ICS_FLOATING_TIME", uid, f"Event '{summary}' uses floating local time without TZID or Z."))
        if start_tz and start_tz not in vtimezones_defined:
            warnings.append(AuditWarning("ICS_MISSING_VTIMEZONE", uid, f"TZID '{start_tz}' referenced by '{summary}' has no VTIMEZONE block."))
        if tz_label.startswith("UNKNOWN:"):
            warnings.append(AuditWarning("ICS_UNKNOWN_TZID", uid, f"Unknown IANA TZID '{start_tz}' in '{summary}'."))

        if "dtend" in ev:
            end_dt, _, _ = parse_ics_dt(*ev["dtend"])
            dur = max(timedelta(minutes=1), end_dt.astimezone(timezone.utc) - start_dt.astimezone(timezone.utc))
        elif "duration" in ev:
            m_d = re.match(r"^P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?$", ev["duration"])
            if m_d:
                dur = timedelta(days=int(m_d.group(1) or 0), hours=int(m_d.group(2) or 0), minutes=int(m_d.group(3) or 0), seconds=int(m_d.group(4) or 0))
            else:
                dur = timedelta(hours=1)
        else:
            dur = timedelta(hours=1)

        exdate_utcs: Set[datetime] = set()
        for ex_val, ex_tz in ev["exdates"]:
            ex_dt, _, _ = parse_ics_dt(ex_val, ex_tz or start_tz)
            exdate_utcs.add(ex_dt.astimezone(timezone.utc))

        window_end = start_dt.astimezone(timezone.utc) + timedelta(days=window_days)
        if "rrule" in ev:
            occ_dts = expand_rrule_local(start_dt, tz_label, ev["rrule"], window_end)
        else:
            occ_dts = [start_dt]

        for occ in occ_dts:
            occ_utc = occ.astimezone(timezone.utc)
            if occ_utc in exdate_utcs:
                if (uid, occ_utc) in overrides:
                    warnings.append(AuditWarning(
                        "ICS_EXDATE_OVERRIDE_CLASH", uid,
                        f"Occurrence {occ_utc.isoformat()} has both EXDATE and RECURRENCE-ID override (SEQUENCE={overrides[(uid, occ_utc)]['sequence']})."
                    ))
                continue

            if start_tz and not tz_label.startswith("UNKNOWN:"):
                dst_issue = check_dst_wall_clock(occ.replace(tzinfo=None), start_tz)
                if dst_issue:
                    warnings.append(AuditWarning(
                        f"ICS_{dst_issue.upper()}", uid,
                        f"Occurrence {occ.isoformat()} of '{summary}' falls on DST transition ({dst_issue}) in {start_tz}."
                    ))

            if (uid, occ_utc) in overrides:
                ov = overrides[(uid, occ_utc)]
                if ov.get("status") == "CANCELLED":
                    continue
                if "dtstart" in ov:
                    ov_s, ov_tz, _ = parse_ics_dt(*ov["dtstart"])
                else:
                    ov_s, ov_tz = occ, tz_label
                ov_e = parse_ics_dt(*ov["dtend"])[0] if "dtend" in ov else (ov_s + dur)
                instances.append(Instance(uid, ov.get("summary", summary), ov_s.astimezone(timezone.utc), ov_e.astimezone(timezone.utc), ov_tz))
            else:
                instances.append(Instance(uid, summary, occ_utc, occ_utc + dur, tz_label))

    # Pairwise conflict detection (sweep-line on sorted UTC intervals)
    instances.sort(key=lambda x: (x.start_utc, x.end_utc))
    clashes = []
    for i in range(len(instances)):
        a = instances[i]
        for j in range(i + 1, len(instances)):
            b = instances[j]
            if b.start_utc >= a.end_utc:
                break
            overlap_min = int((min(a.end_utc, b.end_utc) - b.start_utc).total_seconds() // 60)
            if overlap_min > 0:
                clashes.append({
                    "event_a": a.summary,
                    "event_b": b.summary,
                    "overlap_start_utc": b.start_utc.isoformat(),
                    "overlap_minutes": overlap_min,
                })

    return {
        "events_expanded": len(instances),
        "clash_count": len(clashes),
        "warning_count": len(warnings),
        "clashes": clashes,
        "warnings": [asdict(w) for w in warnings],
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="RFC 5545 .ics RRULE, DST & scheduling clash auditor")
    parser.add_argument("ics_file", type=Path)
    parser.add_argument("--window-days", type=int, default=120)
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args(argv)

    rep = audit_ics(args.ics_file.read_text(encoding="utf-8"), window_days=args.window_days)
    if args.format == "json":
        print(json.dumps(rep, indent=2))
    else:
        print(f"Expanded {rep['events_expanded']} instances | Clashes: {rep['clash_count']} | Warnings: {rep['warning_count']}")
        for c in rep["clashes"]:
            print(f"  [CLASH] '{c['event_a']}' vs '{c['event_b']}' at {c['overlap_start_utc']} ({c['overlap_minutes']} min)")
        for w in rep["warnings"]:
            print(f"  [{w['code']}] ({w['uid']}) {w['message']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
