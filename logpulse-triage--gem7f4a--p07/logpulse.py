#!/usr/bin/env python3
"""LogPulse (P07): High-speed local structured log template miner (Drain-style), MAD/z-score anomaly detector, and incident timeline builder."""
import argparse
import collections
import json
import math
import re
import sys
from typing import Any, Dict, List, Optional, Tuple

NGINX_RE = re.compile(
    r'^(?P<ip>\S+) \S+ \S+ \[(?P<ts>[^\]]+)\] "(?P<method>\S+) (?P<path>\S+) [^"]*" (?P<status>\d{3}) (?P<bytes>\d+|-)(?: (?P<lat_ms>[\d.]+))?'
)
SYSLOG_RE = re.compile(
    r'^(?P<ts>\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?Z?)\s+(?P<level>DEBUG|INFO|WARN|WARNING|ERROR|CRITICAL|FATAL)\s+(?P<msg>.*)$',
    re.I,
)
MASK_RULES = [
    (re.compile(r'\b\d{1,3}(?:\.\d{1,3}){3}\b'), '<IP>'),
    (re.compile(r'\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b', re.I), '<UUID>'),
    (re.compile(r'\b0x[0-9a-f]+\b', re.I), '<HEX>'),
    (re.compile(r'\b\d+(?:\.\d+)?\b'), '<NUM>'),
]


def parse_line(line: str, line_no: int) -> Dict[str, Any]:
    raw = line.strip()
    if not raw:
        return {}
    if raw.startswith("{"):
        try:
            obj = json.loads(raw)
            lvl = str(obj.get("level", obj.get("severity", "INFO"))).upper()
            ts = str(obj.get("timestamp", obj.get("ts", obj.get("time", f"line:{line_no}"))))
            msg = str(obj.get("message", obj.get("msg", raw)))
            lat = obj.get("latency_ms", obj.get("duration_ms"))
            return {
                "line": line_no, "ts": ts, "minute": ts[:16],
                "level": lvl, "msg": msg, "latency_ms": lat,
            }
        except Exception:
            pass
    m = NGINX_RE.match(raw)
    if m:
        st = int(m.group("status"))
        lvl = "ERROR" if st >= 500 else ("WARN" if st >= 400 else "INFO")
        ts = m.group("ts")
        lat = float(m.group("lat_ms")) if m.group("lat_ms") else None
        return {
            "line": line_no, "ts": ts, "minute": ts[:17],
            "level": lvl, "msg": f"{m.group('method')} {m.group('path')} status={st}", "latency_ms": lat,
        }
    m2 = SYSLOG_RE.match(raw)
    if m2:
        ts = m2.group("ts")
        msg = m2.group("msg")
        lm = re.search(r'(?:latency|dur|elapsed)[=:]\s*([\d.]+)\s*ms', msg, re.I)
        return {
            "line": line_no, "ts": ts, "minute": ts[:16],
            "level": m2.group("level").upper(), "msg": msg,
            "latency_ms": float(lm.group(1)) if lm else None,
        }
    return {"line": line_no, "ts": f"line:{line_no}", "minute": "unknown", "level": "INFO", "msg": raw, "latency_ms": None}


class DrainLite:
    """Fixed-depth prefix tree log template miner inspired by Drain3."""

    def __init__(self, sim_threshold: float = 0.55):
        self.sim_threshold = sim_threshold
        self.buckets: Dict[Tuple[int, str], List[Dict[str, Any]]] = collections.defaultdict(list)
        self.next_id = 1

    @staticmethod
    def tokenize(msg: str) -> List[str]:
        s = msg
        for pat, rep in MASK_RULES:
            s = pat.sub(rep, s)
        return s.split()

    def ingest(self, msg: str) -> int:
        toks = self.tokenize(msg)
        if not toks:
            return 0
        key = (len(toks), toks[0])
        best_cluster = None
        best_sim = -1.0
        for cl in self.buckets[key]:
            tpl = cl["tokens"]
            matches = sum(1 for a, b in zip(tpl, toks) if a == b or a == "<*>")
            sim = matches / len(toks)
            if sim >= self.sim_threshold and sim > best_sim:
                best_sim = sim
                best_cluster = cl
        if best_cluster is not None:
            best_cluster["tokens"] = [a if a == b else "<*>" for a, b in zip(best_cluster["tokens"], toks)]
            best_cluster["count"] += 1
            return best_cluster["id"]
        cid = self.next_id
        self.next_id += 1
        self.buckets[key].append({"id": cid, "tokens": list(toks), "count": 1, "sample": msg[:180]})
        return cid

    def templates(self) -> List[Dict[str, Any]]:
        out = []
        for cl_list in self.buckets.values():
            for cl in cl_list:
                out.append({
                    "id": cl["id"],
                    "count": cl["count"],
                    "template": " ".join(cl["tokens"]),
                    "sample": cl["sample"],
                })
        out.sort(key=lambda x: -x["count"])
        return out


def analyze_logs(lines: List[str]) -> Dict[str, Any]:
    drain = DrainLite()
    per_min_total: Dict[str, int] = collections.Counter()
    per_min_err: Dict[str, int] = collections.Counter()
    per_min_lats: Dict[str, List[float]] = collections.defaultdict(list)
    level_counts: Dict[str, int] = collections.Counter()
    error_examples: List[Dict[str, Any]] = []

    parsed_count = 0
    for idx, line in enumerate(lines, start=1):
        rec = parse_line(line, idx)
        if not rec:
            continue
        parsed_count += 1
        cid = drain.ingest(rec["msg"])
        lvl = rec["level"]
        level_counts[lvl] += 1
        m = rec["minute"]
        per_min_total[m] += 1
        if lvl in ("ERROR", "CRITICAL", "FATAL"):
            per_min_err[m] += 1
            if len(error_examples) < 15:
                error_examples.append({"line": idx, "ts": rec["ts"], "level": lvl, "cluster_id": cid, "msg": rec["msg"][:160]})
        if rec["latency_ms"] is not None:
            per_min_lats[m].append(rec["latency_ms"])

    minutes = sorted(per_min_total.keys())
    err_series = [per_min_err[m] for m in minutes]
    anomalies = []
    if len(err_series) >= 3:
        med = sorted(err_series)[len(err_series) // 2]
        abs_dev = sorted(abs(x - med) for x in err_series)
        mad = max(1.0, abs_dev[len(abs_dev) // 2] * 1.4826)
        for m, cnt in zip(minutes, err_series):
            z = (cnt - med) / mad
            if cnt >= 3 and z >= 2.5:
                anomalies.append({"minute": m, "type": "error_burst", "count": cnt, "median": med, "robust_z": round(z, 2)})

    # Latency p95 spikes per minute
    min_p95s = []
    for m in minutes:
        lats = sorted(per_min_lats[m])
        if len(lats) >= 2:
            min_p95s.append((m, lats[int(0.95 * (len(lats) - 1))]))
    if len(min_p95s) >= 3:
        vals_sorted = sorted(v for _, v in min_p95s)
        baseline_p95 = vals_sorted[len(vals_sorted) // 2]
        for m, p95 in min_p95s:
            if p95 > max(50.0, baseline_p95 * 1.8):
                anomalies.append({"minute": m, "type": "latency_p95_spike", "p95_ms": round(p95, 1), "baseline_p95_ms": round(baseline_p95, 1)})

    return {
        "total_lines": parsed_count,
        "level_counts": dict(level_counts),
        "template_count": len(drain.templates()),
        "top_templates": drain.templates()[:15],
        "anomalies": anomalies,
        "error_examples": error_examples,
    }


def render_markdown(res: Dict[str, Any]) -> str:
    lines = [
        "# LogPulse Incident Triage Report",
        "",
        f"- Total parsed log lines: **{res['total_lines']}**",
        f"- Distinct templates mined: **{res['template_count']}**",
        f"- Detected anomalies: **{len(res['anomalies'])}**",
        "",
        "## Anomalies",
    ]
    if res["anomalies"]:
        for a in res["anomalies"]:
            lines.append(f"- `{a['minute']}` **{a['type']}**: {json.dumps(a)}")
    else:
        lines.append("- None detected.")
    lines += ["", "## Top Mined Templates", ""]
    for t in res["top_templates"][:10]:
        lines.append(f"- `#{t['id']}` ({t['count']}x): `{t['template']}`")
    return "\n".join(lines) + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="LogPulse local log triage & anomaly detector")
    ap.add_argument("logfile", help="Path to JSONL, Nginx, or Syslog file")
    ap.add_argument("--json-out", default=None)
    ap.add_argument("--md-out", default=None)
    args = ap.parse_args(argv)
    with open(args.logfile, "r", encoding="utf-8", errors="replace") as f:
        res = analyze_logs(f.readlines())
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as f:
            json.dump(res, f, indent=2)
    if args.md_out:
        with open(args.md_out, "w", encoding="utf-8") as f:
            f.write(render_markdown(res))
    print(f"[LogPulse] lines={res['total_lines']} templates={res['template_count']} anomalies={len(res['anomalies'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
