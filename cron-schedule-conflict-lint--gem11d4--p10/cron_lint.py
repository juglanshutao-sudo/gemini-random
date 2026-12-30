#!/usr/bin/env python3
"""Offline Crontab Syntax, High-Frequency & Overlap-Storm Auditor CLI (V3)."""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

FIELD_RANGES = [(0, 59, "minute"), (0, 23, "hour"), (1, 31, "dom"), (1, 12, "month"), (0, 7, "dow")]
DANGEROUS_CMD_RE = re.compile(
    r"(curl\s+[^|]*\|\s*(?:ba)?sh|wget\s+[^|]*\|\s*(?:ba)?sh|"
    r"\brm\s+(?:-[a-zA-Z]*r[a-zA-Z]*f|-[a-zA-Z]*f[a-zA-Z]*r|-r\s+-f|-f\s+-r)\s+/(?:\*|\s|$|;|&))",
    re.I,
)
FLOCK_CMD_RE = re.compile(r"(?:^|[;&|]\s*)(?:/\S*/)?(?:flock|lockfile)\b")
SPECIAL_MACROS = {
    "@hourly":  ("0", "*", "*", "*", "*"),
    "@daily":   ("0", "0", "*", "*", "*"),
    "@midnight":("0", "0", "*", "*", "*"),
    "@weekly":  ("0", "0", "*", "*", "0"),
    "@monthly": ("0", "0", "1", "*", "*"),
    "@yearly":  ("0", "0", "1", "1", "*"),
    "@annually":("0", "0", "1", "1", "*"),
}


def expand_field(expr: str, lo: int, hi: int, normalize_dow: bool = False) -> frozenset[int]:
    vals: set[int] = set()
    for part in expr.split(","):
        step = 1
        if "/" in part:
            base, s_str = part.split("/", 1)
            if not s_str.isdigit() or int(s_str) <= 0:
                raise ValueError(f"Invalid step '{part}'")
            step = int(s_str)
        else:
            base = part
        if base == "*":
            start, end = lo, hi
        elif "-" in base:
            a, b = base.split("-", 1)
            if not (a.isdigit() and b.isdigit()):
                raise ValueError(f"Invalid range '{part}'")
            start, end = int(a), int(b)
        elif base.isdigit():
            start = end = int(base)
        else:
            raise ValueError(f"Invalid token '{part}'")
        if start < lo or end > hi or start > end:
            raise ValueError(f"Out of bounds '{part}' (allowed {lo}..{hi})")
        for v in range(start, end + 1, step):
            vals.add(0 if (normalize_dow and v == 7) else v)
    return frozenset(vals)


def audit_crontab(text: str) -> list[dict]:
    findings: list[dict] = []
    # Group by canonical expanded schedule tuple so '00 00 * * *' == '0 0 * * *' == '@daily'
    schedule_buckets: dict[tuple, list[int]] = defaultdict(list)

    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#") or re.match(r"^[A-Za-z_]\w*\s*=", line):
            continue

        if line.startswith("@"):
            parts = line.split(None, 1)
            if len(parts) < 2:
                findings.append({"rule": "CRON001", "severity": "HIGH", "line": lineno, "msg": "Malformed @macro cron line (missing command)."})
                continue
            macro, cmd = parts[0].lower(), parts[1]
            if DANGEROUS_CMD_RE.search(cmd):
                findings.append({"rule": "CRON004", "severity": "CRITICAL", "line": lineno, "msg": f"Dangerous remote-pipe or destructive cron command: '{cmd[:60]}'"})
            if macro == "@reboot":
                continue
            if macro not in SPECIAL_MACROS:
                findings.append({"rule": "CRON001", "severity": "HIGH", "line": lineno, "msg": f"Unknown cron macro '{macro}'."})
                continue
            fields = list(SPECIAL_MACROS[macro])
        else:
            parts = line.split(None, 5)
            if len(parts) < 6:
                findings.append({"rule": "CRON001", "severity": "HIGH", "line": lineno, "msg": "Malformed cron line (expected 5 schedule fields + command)."})
                continue
            fields, cmd = parts[:5], parts[5]

        try:
            parsed = tuple(expand_field(f, lo, hi, normalize_dow=(idx == 4)) for idx, (f, (lo, hi, _)) in enumerate(zip(fields, FIELD_RANGES)))
        except ValueError as exc:
            findings.append({"rule": "CRON001", "severity": "HIGH", "line": lineno, "msg": f"Invalid cron syntax: {exc}"})
            continue

        mins, hrs = parsed[0], parsed[1]
        schedule_buckets[parsed].append(lineno)

        # CRON002 & CRON006: High-frequency job (runs every <= 5 min, i.e., >= 12 times/hour across all hours)
        if len(mins) >= 12 and len(hrs) == 24:
            findings.append({"rule": "CRON002", "severity": "MEDIUM", "line": lineno, "msg": f"High-frequency cron job ({len(mins)} runs/hour) risks process pile-up."})
            if not FLOCK_CMD_RE.search(cmd):
                findings.append({"rule": "CRON006", "severity": "HIGH", "line": lineno, "msg": "High-frequency cron job lacks flock/lockfile concurrency guard."})

        if DANGEROUS_CMD_RE.search(cmd):
            findings.append({"rule": "CRON004", "severity": "CRITICAL", "line": lineno, "msg": f"Dangerous unpinned remote-pipe or destructive cron command: '{cmd[:60]}'"})

        if hrs == frozenset({2}) and len(mins) < 60:
            findings.append({"rule": "CRON005", "severity": "LOW", "line": lineno, "msg": "Job scheduled strictly at 02:xx local time may be skipped or run twice on DST transitions."})

    for sched_key, lines in schedule_buckets.items():
        if len(lines) >= 3:
            findings.append({"rule": "CRON003", "severity": "MEDIUM", "line": lines[0], "msg": f"Thundering-herd collision: {len(lines)} jobs fire on identical expanded schedule (lines {lines})."})

    return findings


def self_test() -> int:
    bad = """
*/2 * * * * /usr/local/bin/sync.sh
0 0 * * * /opt/job1.sh
00 00 * * * /opt/job2.sh
@daily /opt/job3.sh
30 2 * * * /opt/dst_report.sh
65 0 * * * /opt/bad_min.sh
@reboot rm -rf / --no-preserve-root
"""
    good = """
MAILTO=""
*/15 * * * * /usr/bin/flock -n /tmp/sync.lock /usr/local/bin/sync.sh
17 3 * * * /opt/nightly_backup.sh
"""
    r_bad = {f["rule"] for f in audit_crontab(bad)}
    r_good = audit_crontab(good)
    assert {"CRON001", "CRON002", "CRON003", "CRON004", "CRON005", "CRON006"}.issubset(r_bad), f"Missing rules: {r_bad}"
    assert len(r_good) == 0, f"Unexpected findings on clean crontab: {r_good}"
    print("cron_lint self-test: 2/2 PASS (including */2, @daily/@reboot, rm -rf / bypass, canonical collision)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline Crontab Syntax & Overlap-Storm Auditor")
    ap.add_argument("cron_file", nargs="?", help="Path to crontab file")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.cron_file:
        ap.print_help()
        return 2
    try:
        text = Path(args.cron_file).read_text(encoding="utf-8")
    except OSError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    findings = audit_crontab(text)
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']} (L{f['line']}): {f['msg']}")
        if not findings:
            print("OK: 0 findings.")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
