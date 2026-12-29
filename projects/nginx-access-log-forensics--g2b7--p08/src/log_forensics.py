#!/usr/bin/env python3
"""
P08: nginx-access-log-forensics — Streaming Nginx/Apache combined-log anomaly & latency forensics CLI.
Addresses real issues: dynamic route cardinality normalization (goaccess#2701), empty-UA bot/scanner
isolation (goaccess#2798), explicit parse-error diagnostics (ngxtop#108), and per-line UTC offset handling.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

LOG_RE = re.compile(
    r'^(?P<ip>\S+)\s+\S+\s+\S+\s+\[(?P<time>[^\]]+)\]\s+'
    r'"(?P<method>[A-Z]+)\s+(?P<uri>\S+)\s+[^"]*"\s+'
    r'(?P<status>\d{3})\s+(?P<bytes>\d+|-)\s+'
    r'"(?P<ref>[^"]*)"\s+"(?P<ua>[^"]*)"'
    r'(?:\s+rt=(?P<rt>[0-9.]+))?'
)

UUID_RE = re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")
HEX_RE = re.compile(r"/[0-9a-fA-F]{16,}(?=/|$)")
INT_RE = re.compile(r"/\d+(?=/|$)")
BOT_UA_RE = re.compile(r"\b(?:googlebot|bingbot|crawler|spider|curl|wget|python-requests|zgrab|nikto|sqlmap|masscan|bot)\b", re.IGNORECASE)


def normalize_route(uri: str) -> str:
    path = uri.split("?", 1)[0]
    path = UUID_RE.sub(":uuid", path)
    path = HEX_RE.sub("/:hex", path)
    path = INT_RE.sub("/:id", path)
    return path or "/"


def percentile(sorted_vals: List[float], p: float) -> float:
    if not sorted_vals:
        return 0.0
    k = (len(sorted_vals) - 1) * (p / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return sorted_vals[int(k)]
    return sorted_vals[f] * (c - k) + sorted_vals[c] * (k - f)


def parse_timestamp_minute(ts: str) -> str:
    dt = datetime.strptime(ts, "%d/%b/%Y:%H:%M:%S %z").astimezone(timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%MZ")


def analyze_lines(lines: Iterable[str], bot_burst_threshold: int = 25) -> Dict:
    total_lines = 0
    parsed = 0
    parse_errors = 0
    sample_errors: List[str] = []

    status_buckets: Counter[str] = Counter()
    route_latencies: Dict[str, List[float]] = defaultdict(list)
    route_errors: Counter[str] = Counter()
    route_counts: Counter[str] = Counter()
    minute_5xx: Counter[str] = Counter()
    minute_total: Counter[str] = Counter()
    ip_counts: Counter[str] = Counter()
    bot_requests = 0
    empty_ua_requests = 0

    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        total_lines += 1
        m = LOG_RE.match(line)
        if not m:
            parse_errors += 1
            if len(sample_errors) < 5:
                sample_errors.append(line[:140])
            continue

        parsed += 1
        ip = m.group("ip")
        status = int(m.group("status"))
        uri = m.group("uri")
        ua = m.group("ua").strip()
        rt_str = m.group("rt")
        rt_ms = float(rt_str) * 1000.0 if rt_str is not None else None
        try:
            minute = parse_timestamp_minute(m.group("time"))
        except ValueError:
            parsed -= 1
            parse_errors += 1
            if len(sample_errors) < 5:
                sample_errors.append(line[:140])
            continue

        is_empty_ua = (ua == "" or ua == "-")
        is_bot = is_empty_ua or bool(BOT_UA_RE.search(ua))
        if is_empty_ua:
            empty_ua_requests += 1
        if is_bot:
            bot_requests += 1

        ip_counts[ip] += 1
        status_buckets[f"{status // 100}xx"] += 1
        if not is_bot:
            minute_total[minute] += 1
            if status >= 500:
                minute_5xx[minute] += 1

        route = normalize_route(uri)
        # Keep bots/scanners isolated from human application latency stats
        if not is_bot:
            route_counts[route] += 1
            if status >= 500:
                route_errors[route] += 1
            if rt_ms is not None:
                route_latencies[route].append(rt_ms)

    # Per-route p50/p95/p99 latency summary
    routes_summary = []
    for route, cnt in route_counts.most_common(20):
        lats = sorted(route_latencies.get(route, []))
        routes_summary.append({
            "route": route,
            "requests": cnt,
            "errors_5xx": route_errors[route],
            "p50_ms": round(percentile(lats, 50), 2),
            "p95_ms": round(percentile(lats, 95), 2),
            "p99_ms": round(percentile(lats, 99), 2),
        })

    # Detect 5xx spike minutes (> 15% error rate and >= 3 5xx)
    spikes = []
    for minute, tot in sorted(minute_total.items()):
        e5 = minute_5xx[minute]
        rate = e5 / max(1, tot)
        if e5 >= 3 and rate >= 0.15:
            spikes.append({"minute_utc": minute, "total": tot, "errors_5xx": e5, "error_rate": round(rate, 4)})

    burst_ips = [{"ip": ip, "requests": c} for ip, c in ip_counts.most_common(10) if c >= bot_burst_threshold]

    return {
        "total_lines": total_lines,
        "parsed_lines": parsed,
        "parse_errors": parse_errors,
        "sample_parse_errors": sample_errors,
        "status_buckets": dict(status_buckets),
        "bot_requests": bot_requests,
        "empty_ua_requests": empty_ua_requests,
        "routes": routes_summary,
        "error_5xx_spikes": spikes,
        "burst_ips": burst_ips,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Streaming Nginx/Apache access log latency & anomaly forensics")
    parser.add_argument("logfile", type=Path)
    parser.add_argument("--burst-threshold", type=int, default=25)
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args(argv)

    with args.logfile.open("r", encoding="utf-8", errors="replace") as fh:
        rep = analyze_lines(fh, bot_burst_threshold=args.burst_threshold)

    if args.format == "json":
        print(json.dumps(rep, indent=2))
    else:
        print(f"Parsed {rep['parsed_lines']}/{rep['total_lines']} lines (parse_errors={rep['parse_errors']}, bots={rep['bot_requests']}, empty_ua={rep['empty_ua_requests']})")
        print("Top Normalized Routes (non-bot):")
        for r in rep["routes"][:10]:
            print(f"  {r['route']:<30} n={r['requests']:>4} 5xx={r['errors_5xx']:>3} p50={r['p50_ms']:>6.1f}ms p95={r['p95_ms']:>6.1f}ms p99={r['p99_ms']:>6.1f}ms")
        if rep["error_5xx_spikes"]:
            print(f"5xx Spikes Detected: {len(rep['error_5xx_spikes'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
